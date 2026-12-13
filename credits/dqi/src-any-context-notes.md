# src-any-context-notes — another team's running log of solver work on the public DQI files

- **File**: `data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md` (240 lines; runs 1 to 51, Nov 17 to Dec 2)
- **SHA-256**: git commit `9c1c1d5` (2026-12-02) of the clone
- **Author**: the authors of `any-context/kaggle-google-quantum-ai` (GitHub), a competing team
- **Source**: https://github.com/any-context/kaggle-google-quantum-ai, cloned by the research pass, Dec 2 2026
- **License**: Apache-2.0, `LICENSE` and `NOTICE` at the repository root
- **Use**: read as evidence, never run. `docs/dqi/headroom.md` quotes its results, each marked "any-context": the kernel census of Matt Liston's 889-qubit file (run 51), the kernel questions it closed (runs 1 to 40), its count of the key equation (run 32), its failure diagnosis and rate (run 20, line 207), its closure of the scan (run 20). Nothing of it is in a circuit of ours
- **Measured**: nothing by us. Our SAT probe (`docs/dqi/tools/quad_rank.py`) agrees with its small cases: GF(4) and GF(8) multiplication, one GF(4) element times two
- **What it is**: a dated log of what a team with solvers and agents tried on the 890- and 900-qubit DQI lineages and on the other two tasks, with what each attempt found. Its DQI conclusion on Dec 2: kernel-level items are worth about 1.7k Toffolis at most; the rest needs a structural change for which no public source exists.
- **Use (lane dqi2, Dec 3)**: `docs/dqi/lane-dqi2.md` takes its list of closed and open kernel questions (runs 35 to 40) as the starting point and cites it where a question was already closed there
