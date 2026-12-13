# Simulator benchmarks (Dec 1-2 2026)

The measurements behind PLAN.md section 3: Qualtran `kickmix/` at commit
f559b12 on the Ryzen 7 9800X3D, simulating kickmix's own
`testdata/big_circuit.kmb` (263,405 ops, 152 qubits, 1,406 classical bits).
Rates are gate-shots per second (G = billion).

## 3. The verifier, and what counting costs (Dec 2 2026, clang 21.1)

Our verifier (`vqk verify`, `kit/`) is kickmix's `Sim<TWord, true>` on the 4 x 512 word,
one thread per core. `true` turns on kickmix's per-shot operation counters, which the
score needs (a gate counts only in the shots where its condition holds). Full
official-size runs on the organizers' reference circuits, 16 threads:

| Task | Shots | Instructions | Ours | Gate-shots per second | Official verifier |
|---|---|---|---|---|---|
| invsqrt | 200,540,928 | 62,160 | 11.1-11.4 s | 1,110-1,120 G | 78 s |
| dqi | 102,400 | 86,051,014 | 7.3-7.7 s, 1.2 GB | 1,150-1,200 G | 59 s, 9.3 GB |
| dfthcsos (forward and reverse) | 254,464 | 2,060,743 | 0.85-0.94 s | 1,120-1,230 G | 25 s with its numerics |

Results are identical to the official verifiers' (`tests/kit_test.py`).

`spincount` (`bench/count.cc`) runs one circuit through the same word with and without
the counters:

| Circuit | Threads | Without counting | With | Ratio |
|---|---|---|---|---|
| invsqrt reference | 1 | 121-181 G | 113-114 G | 1.1-1.6x |
| invsqrt reference | 16 | 1,661-1,757 G | 856-950 G | 1.75-2.05x |
| kickmix `big_circuit` | 1 | 291 G | 141 G | 2.07x |
| kickmix `big_circuit` | 16 | 2,210-2,264 G | 983-1,061 G | 2.1-2.25x |

Ranges are two runs each, taken minutes after other jobs ended. What it says:
- Counting halves the simulator's rate. The 2,178 G of section 2 is the rate without
  it; a verifier that must report the score runs at about half of that.
- A counting simulator object is 3.70 MB (0.10 MB without): 256 + 129 counters of 38
  words each, inline. It belongs on the heap.
- The single-instruction stepping the dev tools use costs about 29 ns an instruction at
  2,048 shots: a profile of the 86-million-instruction DQI reference takes 2.8 s, a
  trace of one of its inputs 3.7 s.

## 2. Native in WSL, GCC 15.2 against clang 21.1 (the build we use)

`scripts/bench_compilers.sh` runs `spinwide` (`bench/wide.cc`): kickmix's own
`Sim<TWord>` at its 256 and 512 widths, then with a word of K x 512 bits; one
core, then 16 processes at once.

One core, 4,194,304 shots:

| Simulator | Shots per step | GCC | clang |
|---|---|---|---|
| `Sim<b256>` (what Python's `km.Simulator` uses) | 256 | 61-101 G | 58-109 G |
| `Sim<b512>` | 512 | 159-198 G | 112-193 G |
| 2 x 512 | 1,024 | 107-125 G | 266 G |
| 4 x 512 | 2,048 | 98-176 G | **277-278 G** |
| 8 x 512 | 4,096 | 130-188 G | 233-250 G |
| 16 x 512 | 8,192 | 64-98 G | 169 G |
| 32 x 512 | 16,384 | 67-73 G | 174 G |
| 64 x 512 | 32,768 | 57-71 G | 96 G |

16 processes at once, 4 x 512 each: **GCC 1,108 G in total, clang 2,178 G**.

Ranges are the spread over two or three runs; the PC was doing other work
(installs, another project's containers), and one-core numbers moved by up to
40% between runs. The two clang results that matter repeated closely: 277 and
278 G on one core at 4 x 512.

What it says:
- clang is the compiler for our own verifier: on the wide word it is about
  1.6x GCC on one core and 2x on the whole machine.
- 2,048 shots a step is the best width. Wider, the state (one word per qubit
  and per classical bit) leaves the core's 1 MB L2 cache.
- The two compilers give different random streams from the same seed (the
  check values differ): kickmix fills a word with
  `_mm512_set_epi64(rng(), rng(), ...)`, and C++ leaves the order of those
  calls to the compiler. Reproducing another build's draw bit for bit needs
  the same compiler; our own verifier does not depend on it.

## 1. First pass, in Docker (`gcc:15`, GCC 15.3)

`bench.sh` builds the kickmix CLI twice (pip's `-mno-avx`, and
`-march=native` = znver5) and runs `kickmix spin` at each width; `bench2.sh`
runs `wide.cc`. Both mount the kickmix source at `/src` and this folder at
`/bench`. This pass is where the pip-flags numbers come from.

One core:

| Simulator | Shots per step | Rate |
|---|---|---|
| pip flags (`-mno-avx`), width 64 | 64 | 6.5 G |
| pip flags, width 128 (SSE) | 128 | 18 G |
| pip flags, width 256 (what Python's `km.Simulator` uses) | 256 | 7.9 G |
| pip flags, width 512 | 512 | 7.0 G |
| znver5, width 64 | 64 | 6.3 G |
| znver5, width 128 | 128 | 17 G |
| znver5, width 256 | 256 | 47-68 G |
| znver5, width 512 (`Sim<b512>`) | 512 | 120-129 G |
| znver5, 2 x 512 | 1,024 | 106 G |
| znver5, 4 x 512 | 2,048 | 167 G |
| znver5, 8 x 512 | 4,096 | 152 G |
| znver5, 16 x 512 | 8,192 | 88 G |
| znver5, 32 x 512 | 16,384 | 73 G |
| znver5, 64 x 512 | 32,768 | 56 G |

16 processes at once, 8 x 512 each: 64-87 G per process, about 1,250 G in total.

The two GCC builds print the same output hash at the same width.
