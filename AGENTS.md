# Project instructions

Study sustained overload and burst recovery in multi-turn LLM serving with shared KV prefixes. Start with [RESEARCH.md](RESEARCH.md), [LITERATURE.md](LITERATURE.md), and [EXPERIMENTS.md](EXPERIMENTS.md).

- Use Python, NumPy, SimPy, pytest, and Matplotlib. Keep workload generation, event scheduling, cache accounting, policies, and reporting independently testable.
- Use the calibrated `upstream-fork/` checkout for new serving experiments. Keep `kvsim/` as a small reference model for deterministic checks and reproduction of early prototype runs.
- Budget for CPU simulation. GPU validation is optional and limited to one consumer GPU with a small open-weight model. No large-model training.
- Reproduce published reference cases before extending the model. Record source versions, artifact revisions, exact configurations, dependency versions, seeds, and run commands. Save raw data and regenerate figures from it.
- Maintain paired controls, document excluded runs and deviations, and report uncertainty, null results, and unresolved conditions. Label published figures, simulated results, and GPU measurements explicitly.
- Check the closest literature and engine behavior before claiming originality. Keep the literature search log and scope assessment current.
- Update these documents as decisions and evidence accumulate. Record hypothesis changes before inspecting confirmatory runs. Put observed outcomes and artifact paths in the experiment ledger.
