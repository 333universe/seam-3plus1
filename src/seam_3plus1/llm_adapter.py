"""
seam_3plus1/llm_adapter.py
Zero-dependency OpenAI-compatible & Ollama worker adapter for AgentSwarmRouter.
Supports local Ollama (http://localhost:11434/v1), vLLM, LM Studio, and OpenAI endpoints.
"""
from __future__ import annotations
from dataclasses import dataclass
import json
import os
from typing import Any, Callable, Dict, Optional, Sequence
import urllib.error
import urllib.request

DEFAULT_SYSTEM_PROMPTS: Dict[str, str] = {
    "E": (
        "You are an Efficiency (E) Execution Agent inside a 3+1 conserved orchestrator. "
        "Synthesize the provided context chunks into a direct, actionable, high-signal answer. "
        "Prioritize speed, clarity, and concrete steps."
    ),
    "B": (
        "You are a Balance (B) Verification & Grounding Agent inside a 3+1 conserved orchestrator. "
        "Audit the provided context chunks for logical gaps, unsupported claims, or echo-chamber bias. "
        "Identify missing constraints and ground the reasoning."
    ),
    "C": (
        "You are a Change (C) Exploration & Novelty Agent inside a 3+1 conserved orchestrator. "
        "Generate alternative hypotheses, edge cases, and non-obvious connections across the provided context chunks."
    ),
}


@dataclass
class OpenAICompatibleAdapter:
    """
    Callable LLM worker adapter compatible with AgentSwarmRouter.bind_worker().
    Defaults to local Ollama (http://localhost:11434/v1) if no base_url is supplied.
    """
    model: str = "llama3.2"
    base_url: str = "http://localhost:11434/v1"
    api_key: Optional[str] = None
    temperature: float = 0.3
    max_tokens: int = 512
    timeout_s: float = 60.0
    system_prompts: Optional[Dict[str, str]] = None

    def __post_init__(self) -> None:
        self.base_url = self.base_url.rstrip("/")
        if self.api_key is None:
            self.api_key = os.environ.get("OPENAI_API_KEY", "ollama")
        self._prompts = {**DEFAULT_SYSTEM_PROMPTS, **(self.system_prompts or {})}

    def _call_chat_completions(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM endpoint HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ConnectionError(
                f"Could not reach LLM endpoint at {url}. Is Ollama or your API server running?"
            ) from exc

    def __call__(
        self, pillar: str, items: Sequence[Any], weights: Dict[str, float]
    ) -> Dict[str, Any]:
        """Worker hook signature matching AgentSwarmRouter.bind_worker(pillar, fn)."""
        if not items:
            return {
                "pillar": pillar,
                "model": self.model,
                "processed_items": 0,
                "allocated_weight": weights.get(pillar, 0.0),
                "response": "",
                "coupling_score": 0.0,
            }

        sys_prompt = self._prompts.get(pillar, DEFAULT_SYSTEM_PROMPTS["E"])
        formatted_chunks = "\n".join(f"- [{i + 1}] {chunk}" for i, chunk in enumerate(items))
        user_prompt = (
            f"Live 3+1 Simplex Weights -> E:{weights['E']:.4f} | B:{weights['B']:.4f} | "
            f"C:{weights['C']:.4f} | O:{weights['O']:.4f}\n"
            f"Allocated Slice ({len(items)} items):\n{formatted_chunks}"
        )

        # Slightly raise temperature on Change (C) pillar to encourage exploration
        orig_temp = self.temperature
        if pillar == "C":
            self.temperature = min(1.0, orig_temp + 0.35)
        try:
            reply = self._call_chat_completions(sys_prompt, user_prompt)
        finally:
            self.temperature = orig_temp

        # Heuristic coupling weight in [0.40, 0.98] for TopologicalHolonEngine edges
        coupling = round(min(0.98, max(0.40, 0.55 + len(reply) / 1200.0)), 4)

        return {
            "pillar": pillar,
            "model": self.model,
            "processed_items": len(items),
            "allocated_weight": weights.get(pillar, 0.0),
            "response": reply,
            "coupling_score": coupling,
        }

    def bind_all(self, router: Any) -> None:
        """Convenience helper to bind this adapter across E, B, and C pillars at once."""
        for pillar in ("E", "B", "C"):
            router.bind_worker(pillar, self)
