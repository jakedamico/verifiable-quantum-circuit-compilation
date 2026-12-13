# src-any-context — any-context/kaggle-google-quantum-ai: chemistry tooling, a 4|7 compiler and a 3|8 window engine

- **File**: `data/public/_src/github/any-context/kaggle-google-quantum-ai/` (a git clone; chemistry is `src/gen_chem/`, `tools/chem/`, `notes/`)
- **SHA-256**: git commit `9c1c1d50cc926d66a239c33cfe6355934f9c90cb` (a repository, so the commit names it)
- **Author**: "the authors" (`NOTICE`: "Copyright 2026 the authors"); GitHub organisation `any-context`
- **Source**: https://github.com/any-context/kaggle-google-quantum-ai, retrieved 2026-12-02/03
- **License**: Apache-2.0: `LICENSE`, and `README.md` lines 7-8 ("License: **Apache 2.0** (see LICENSE) — applies to the submission
  artifacts and to all code in this repository.")
- **Use**: read as text, never executed. Built on by `gen/dfthcsos/engine38.h` (the `dfthcsos2` lane, 2026-12-03): the 3|8 loader
  engine's design is theirs (`src/gen_chem/engine38.py`, `retime38.py`): the greedy cover of the mixed tensor by planes with exact
  waste-0 pieces over all 2,667 low planes and a potential for waste pieces; the bank functions read off column by column; the
  sliding window with one-AND coset creation (u v = c mod window, u random, v solved) and a subspace-Belady release whose fix-up is
  a quadratic form; the early block whose bank functions span Z, built as a first window of quadratic monomials and single-AND
  cuts; the release "tower" at the end. Written again in C++ on our plan grammar; no line of theirs is in our code. Their
  `.claude/skills` are downloaded text and are not ours to run
- **Measured**: not a circuit. Its own ledger: 3,709 a pass for its 4|7 compiler, 226 to 227 and 249 a loader for its 3|8 engine
- **What it is**: a public team's working repository: closed-form metrics at fixed words, refits, gauge and dead-cell tools,
  loaders that never read a word bit with a static proof of it, and decompilers for other teams' loaders.
