# seam-3plus1

**Conserved 3+1 Barycentric Simplex Kernel with Exact Fibonacci Sieve Routing and $\mathbb{Z}_2$ Topological Holon Discovery.**

`seam-3plus1` is a lightweight, zero-bloat governance and context-routing engine for multi-agent AI systems. It combines three mathematical primitives into a single closed-loop runtime:

1. **Conserved 3+1 Simplex (`core.py`):** Governs resource and attention budgets across **Efficiency (`E`)**, **Balance (`B`)**, and **Change (`C`)** summing to `0.9999`, anchored by an immutable `0.0001` **Observer Seam (`O`)** ($E + B + C + O = 1.0000$). Out-of-bounds trajectories trigger `0.65` damped recovery (`MODE_A_DAMPED_STABILIZE`) and `0.90x` bottom-up shock escalation across recursive sub-triads.
2. **Exact Fibonacci Golden-Ratio Sieve (`core.py`):** Partitions token streams and context chunks across `E`, `B`, and `C` workers using three-gap irrational rotation ($\text{frac}(n / \varphi)$), automatically upgrading to exact integer Fibonacci convergent arithmetic for stream indices $n > 10^{12}$.
3. **$\mathbb{Z}_2$ Simplicial Homology Scanner (`holon_engine.py` & `orchestrator.py`):** Computes exact Betti numbers ($\beta_0, \beta_1, \beta_2$) over $\text{GF}(2)$ on live agent interaction graphs—promoting statistically surprising feedback loops ($H_1$) into recursive child kernels while catching hollow echo-chamber voids ($H_2$, $\beta_2 > 0$).

---

## Installation

```bash
git clone https://github.com
cd seam-3plus1
pip install -e ".[dev]"
pytest
