"""ev: the evaluator. One command climbs the verification ladder (PLAN.md section 4) for one
task's circuit, writes the run to the ledger, and prints one JSON document: cost, margin,
failures, cost by subroutine.

    ev run <invsqrt|dqi|dfthcsos> <path> -H "hypothesis" -p <predicted cost> [--rung 2] [--public]
           [--rate SHOTS] [--official-on here|dell]
    ev log  [--task T] [--last 20]
    ev best [--task T] [--public]

Rungs (each runs only if the one below passed; --rung is the highest to climb, default 2):

            invsqrt                      dqi                           dfthcsos
  0 cost    counts on 2,048 inputs,      counts on 2,048 drawn shots,  every address once: words,
            Q, cost by subroutine        Q, cost by subroutine         T_total, Q_total
  1 exact   every x once: pass/fail,     102,400 shots of our draw     the official numerics on the
            exact margin and score                                     recovered words: lambda_eff
  2 full    64 shots per x, per salt     102,400 shots per salt        64 shots per address, per salt
  3 official  the official verifier, unchanged, on Kaggle's kickmix.so, per salt (default 3 salts)

Rungs 0-2 are our C++ verifier (build/clang-release/vqk). The ledger is experiments.jsonl in
the main checkout (shared by every worktree): an "open" line with the hypothesis and the
predicted cost is appended before anything runs, a "result" line after. `-H` and `-p` are
required: no run without a prediction. A run to rung 2 or 3 waits for a slot in the shared CPU
queue (./q) by itself. `--public` marks a public circuit measured as reference: it is recorded,
and `ev best` leaves it out (`ev best --public` shows the public best instead).

When a rung fails on invsqrt or dqi, the first failing input is traced and the first
instruction that departs is included (`trace`). `--model-cmd` gives the tracer expected
probe values, e.g. --model-cmd "build/clang-release/gen_invsqrt_reference model --x {x}".
"""

from __future__ import annotations

import argparse
import datetime
import fcntl
import hashlib
import json
import os
import pathlib
import secrets
import shlex
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parents[1]
REF_COST = {'invsqrt': 2076774.233715282, 'dqi': 24439463583672.93, 'dfthcsos': 3355599588.3155365}
TASKS = tuple(REF_COST)
DEFAULT_SALTS = 3


def main_checkout() -> pathlib.Path:
    """The main working copy (the ledger lives there, whichever worktree runs this)."""
    try:
        common = subprocess.run(['git', '-C', str(HERE), 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                                capture_output=True, text=True, check=True).stdout.strip()
        return pathlib.Path(common).parent
    except (subprocess.CalledProcessError, FileNotFoundError):
        return HERE


def ledger_path() -> pathlib.Path:
    return pathlib.Path(os.environ.get('VQ_LEDGER') or main_checkout() / 'experiments.jsonl')


def ledger_append(record: dict) -> None:
    line = json.dumps(record, separators=(',', ':'), sort_keys=False) + '\n'
    path = ledger_path()
    with open(path, 'a', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(line)
        f.flush()
        os.fsync(f.fileno())


def ledger_read() -> list[dict]:
    path = ledger_path()
    if not path.exists():
        return []
    runs: dict[str, dict] = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            run = runs.setdefault(rec['id'], {'id': rec['id']})
            run.update({k: v for k, v in rec.items() if k != 'event'})
            run.setdefault('events', []).append(rec['event'])
    return list(runs.values())


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def git_head() -> str:
    try:
        head = subprocess.run(['git', '-C', str(HERE), 'rev-parse', '--short', 'HEAD'],
                              capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(['git', '-C', str(HERE), 'status', '--porcelain', '--untracked-files=no'],
                               capture_output=True, text=True, check=True).stdout.strip()
        return head + ('+' if dirty else '')
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ''


def vqk(*args: str) -> dict:
    """Runs our C++ kit and returns its JSON (a FAIL is a result, not an exception)."""
    exe = os.environ.get('VQK') or str(HERE / 'build' / 'clang-release' / 'vqk')
    if not os.path.exists(exe):
        raise SystemExit(f'{exe} is missing: run scripts/build.sh clang')
    proc = subprocess.run([exe, *args, '--indent', '0'], capture_output=True, text=True)
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f'vqk {" ".join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}')


OFFICIAL_ON = ''   # 'dell': rung 3 runs on the Dell (tools/dell), one salt at a time


def official(task: str, path: str, salt: str) -> dict:
    """The official verifier script, unchanged, on Kaggle's own kickmix.so: here, or on the
    Dell with --official-on dell (the circuit is copied there first; rsync skips an unchanged
    copy, so later salts do not send it again)."""
    if OFFICIAL_ON == 'dell':
        src = pathlib.Path(path).resolve()
        tag = hashlib.sha256(str(src).encode()).hexdigest()[:12]
        dest = f'runs/remote/{task}-{tag}/{src.name}'
        cmd = [str(HERE / 'tools' / 'dell'), 'run', '--put', f'{src}:{dest}', '--',
               'scripts/verify_official.sh', 'kaggle', task, dest]
    else:
        cmd = [str(HERE / 'scripts' / 'verify_official.sh'), 'kaggle', task, path]
    if salt:
        cmd += ['--salt', salt]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        out = {'status': 'ERROR', 'error': (proc.stderr or proc.stdout).strip()[-2000:]}
    out['salt'] = salt
    out['seconds'] = round(time.time() - t0, 2)
    return out


def top_regions(profile: dict, min_share: float = 0.005) -> list[dict]:
    """Cost by subroutine: the mark regions at depth 1 and 2, in circuit order."""
    return [{'region': r['region'], 'depth': r['depth'], 'toffoli_per_shot': r['toffoli_per_shot'],
             'share': round(r['share'], 4), 'calls': r['calls'], 'peak_live_qubits': r['peak_live_qubits']}
            for r in profile.get('regions', []) if 1 <= r['depth'] <= 2 and r['share'] >= min_share]


def trace_failure(task: str, path: str, repro: pathlib.Path, model_cmd: str | None) -> dict | None:
    if not repro.exists():
        return None
    args = ['trace', path, '--input', str(repro)]
    if model_cmd:
        inputs = json.loads(repro.read_text())['set']
        try:
            expected = subprocess.run(shlex.split(model_cmd.format(**inputs)), capture_output=True, text=True,
                                      check=True, cwd=HERE).stdout
            expect_file = repro.with_suffix('.expect')
            expect_file.write_text(expected)
            args += ['--expect-file', str(expect_file)]
        except (subprocess.CalledProcessError, KeyError, FileNotFoundError) as ex:
            print(f'ev: --model-cmd failed ({ex}); tracing without expectations', file=sys.stderr)
    t = vqk(*args)
    return {'input': str(repro), 'status': t.get('status'), 'first_failure': t.get('first_failure'),
            'failures_by_kind': t.get('failures_by_kind')}


# ---------------------------------------------------------------------------------------
# The ladders. Each returns (summary, rungs): the fields of the final JSON and the raw
# per-rung results. A rung that fails ends the climb.
# ---------------------------------------------------------------------------------------


class Climb:
    def __init__(self, task: str, path: str, top: int, salts: list[str], out_dir: pathlib.Path,
                 model_cmd: str | None, threads: int | None):
        self.task, self.path, self.top, self.salts, self.out_dir = task, path, top, salts, out_dir
        self.model_cmd = model_cmd
        self.common = ['--threads', str(threads)] if threads else []
        self.rungs: dict[str, object] = {}
        self.summary: dict[str, object] = {'status': 'PASS', 'rung': -1}
        self.rate_shots = 0   # dqi: a failure-rate run of this many shots after rung 2 (--rate)

    def stop(self, rung: int, result: dict) -> bool:
        """Records a rung; returns True if the climb ends here."""
        ok = result.get('status') == 'PASS'
        if ok:
            self.summary['rung'] = rung
        else:
            self.summary['status'] = result.get('status', 'FAIL')
            self.summary['failed_at_rung'] = rung
            self.summary['error'] = result.get('error')
        return not ok or rung >= self.top

    def cost(self, value: float | None) -> None:
        if value is None:
            return
        self.summary['cost'] = value
        self.summary['ratio'] = REF_COST[self.task] / value  # this task's factor in the board score


def climb_invsqrt(c: Climb) -> None:
    static = vqk('cost', c.path)
    prof = vqk('profile', c.path, '--inputs', 'invsqrt', '--depth', '2')
    c.rungs['0'] = {'static': {k: static[k] for k in ('num_qubits', 'num_ops', 'max_toffoli_count', 't_like', 'rotations')},
                    'toffoli_per_shot': prof['toffoli_per_shot'], 't_per_shot': prof['t_per_shot'],
                    'rotations_per_shot': prof['rotations_per_shot'], 'live_qubits': prof['live_qubits']}
    c.summary.update(sha256=static['circuit_sha256'], num_qubits=static['num_qubits'],
                     toffoli_per_shot=prof['toffoli_per_shot'], rotations_per_shot=prof['rotations_per_shot'],
                     cost_floor=static['num_qubits'] * (prof['toffoli_per_shot'] + prof['t_per_shot'] / 4),
                     live_qubits_peak=prof['live_qubits']['peak'], by_region=top_regions(prof))
    c.summary['rung'] = 0
    if c.top < 1:
        return

    def run(shots_per_x: int, salt: str, tag: str) -> dict:
        repro = c.out_dir / f'repro_{tag}.json'
        r = vqk('verify', 'invsqrt', c.path, '--shots-per-x', str(shots_per_x), '--salt', salt,
                '--repro-out', str(repro), *c.common)
        if r.get('status') != 'PASS':
            c.summary['failures'] = r.get('failed_shots')
            c.summary['failure_examples'] = r.get('failures')
            c.summary['trace'] = trace_failure('invsqrt', c.path, repro, c.model_cmd)
        return r

    r1 = run(1, '', 'rung1')
    c.rungs['1'] = r1
    if r1.get('status') == 'PASS':
        c.cost(r1['score'])
        c.summary.update(failures=0, toffoli_per_shot=r1['toffoli_count'], rotations_per_shot=r1['rotation_count'],
                         toffoli_equivalent=r1['toffoli_equivalent'],
                         margin={'worst_error_over_tolerance': r1['worst_error_over_tolerance'], 'worst_x': r1['worst_x'],
                                 'min_margin_units': r1['min_margin_units'], 'rotation_eps': r1['rotation_eps'],
                                 't_per_rotation': r1['rotation_t_each']})
    if c.stop(1, r1):
        return
    full = [dict(run(64, s, f'rung2_{s}'), salt=s) for s in c.salts]
    c.rungs['2'] = full
    worst = max(full, key=lambda r: (r.get('status') != 'PASS', r.get('score') or 0))
    if worst.get('status') == 'PASS':
        c.cost(worst['score'])
    if c.stop(2, worst):
        return
    off = [official('invsqrt', c.path, s) for s in c.salts]
    c.rungs['3'] = off
    worst = max(off, key=lambda r: (r.get('status') != 'PASS', r.get('score') or 0))
    if worst.get('status') == 'PASS':
        c.cost(worst['score'])
        c.summary['official_scores'] = [r['score'] for r in off]
    c.stop(3, worst)


def climb_dqi(c: Climb) -> None:
    static = vqk('cost', c.path)
    prof = vqk('profile', c.path, '--inputs', 'dqi', '--depth', '2')
    floor = vqk_dqi_score(static['num_qubits'], prof['toffoli_per_shot'])
    c.rungs['0'] = {'static': {k: static[k] for k in ('num_qubits', 'num_bits', 'num_ops', 'max_toffoli_count')},
                    'toffoli_per_shot': prof['toffoli_per_shot'], 'live_qubits': prof['live_qubits'],
                    'modeled_cost_if_no_failures': floor}
    c.summary.update(sha256=static['circuit_sha256'], num_qubits=static['num_qubits'],
                     toffoli_per_shot=prof['toffoli_per_shot'], live_qubits_peak=prof['live_qubits']['peak'],
                     by_region=top_regions(prof))
    c.cost(floor)
    c.summary['rung'] = 0
    if c.top < 1:
        return

    def run(salt: str, tag: str) -> dict:
        repro = c.out_dir / f'repro_{tag}.json'
        r = vqk('verify', 'dqi', c.path, '--salt', salt, '--repro-out', str(repro), *c.common)
        errors = (r.get('value_errors') or 0) + (r.get('phase_errors') or 0)
        if errors:
            c.summary['failure_examples'] = r.get('first_failure')
            c.summary['failures_by_error_weight'] = r.get('failures_by_error_weight')
            c.summary['trace'] = trace_failure('dqi', c.path, repro, None)
        return r

    def adopt(r: dict) -> None:
        if r.get('status') == 'PASS':
            c.cost(r['score'])
            c.summary.update(failures=r['value_errors'] + r['phase_errors'], toffoli_per_shot=r['toffoli_count'],
                             margin={'effective_error_rate': r['effective_error_rate'],
                                     'repetition_factor': r['repetition_factor'], 'shots': r['verified_shots']})

    r1 = run('', 'rung1')
    c.rungs['1'] = r1
    adopt(r1)
    if c.stop(1, r1):
        return
    full = [dict(run(s, f'rung2_{s}'), salt=s) for s in c.salts]
    c.rungs['2'] = full
    worst = max(full, key=lambda r: (r.get('status') != 'PASS', r.get('score') or 0))
    adopt(worst)
    c.summary['failures_by_salt'] = {r['salt']: (r.get('value_errors') or 0) + (r.get('phase_errors') or 0) for r in full}
    stopped = c.stop(2, worst)
    if worst.get('status') != 'PASS':
        return
    if c.rate_shots:
        c.summary['rate'] = dqi_rate(c)
    if stopped:
        return
    off = [official('dqi', c.path, s) for s in c.salts]
    c.rungs['3'] = off
    worst = max(off, key=lambda r: (r.get('status') != 'PASS', r.get('score') or 0))
    adopt(worst)
    if worst.get('status') == 'PASS':
        c.summary['official_scores'] = [r['score'] for r in off]
        c.summary['failures_by_salt'] = {r['salt']: r['value_errors'] + r['phase_errors'] for r in off}
    c.stop(3, worst)


def dqi_R(eps: float) -> float:
    """The official repetition factor (verify_submission_dqi.py: repetition_overhead)."""
    import math
    return math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps))


def dqi_eps_plus(k: int, n: int = 102400, log2_delta: float = -128.0) -> float:
    """The official one-sided Clopper-Pearson bound on k failed shots of n (as the verifier
    computes it; the same arithmetic as docs/dqi/tools/floors.py, the dqi lane's)."""
    import math
    import numpy as np
    log_delta = log2_delta * math.log(2.0)
    if k == 0:
        return -math.expm1(log_delta / n)
    j = np.arange(k + 1, dtype=np.float64)
    log_comb = np.r_[0.0, np.cumsum(np.log(n - j[1:] + 1.0) - np.log(j[1:]))]

    def log_tail(p: float) -> float:
        terms = log_comb + j * math.log(p) + (n - j) * math.log1p(-p)
        m = terms.max()
        return m + math.log(float(np.exp(terms - m).sum()))

    lo, hi = k / n, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if log_tail(mid) > log_delta:
            lo = mid
        else:
            hi = mid
    return hi


def dqi_expected_R(lam: float) -> float:
    """R averaged over a Poisson(lam) number of failed shots in the board's 102,400."""
    import math
    if lam <= 0:
        return dqi_R(dqi_eps_plus(0))
    tot, p = 0.0, math.exp(-lam)
    for k in range(80):
        tot += p * dqi_R(dqi_eps_plus(k))
        p *= lam / (k + 1)
    return tot


def dqi_rate(c: 'Climb') -> dict:
    """The failure rate on c.rate_shots shots of our verifier (a salt of its own), and the
    expected cost at that rate: how a DQI variant is ranked (the vqcc-lane skill)."""
    from scipy.stats import chi2
    salt = 'rate-' + secrets.token_hex(4)
    r = run_dqi_shots(c, salt, c.rate_shots)
    k = (r.get('value_errors') or 0) + (r.get('phase_errors') or 0)
    shots = r.get('verified_shots') or c.rate_shots
    per = 102400 / shots
    lo = 0.0 if k == 0 else chi2.ppf(0.025, 2 * k) / 2
    hi = chi2.ppf(0.975, 2 * k + 2) / 2
    q, t = c.summary['num_qubits'], r.get('toffoli_count') or c.summary['toffoli_per_shot']
    lam = k * per
    zero = dqi_R(dqi_eps_plus(0)) * q * q * t
    exp_cost = dqi_expected_R(lam) * q * q * t
    out = {'salt': salt, 'shots': shots, 'failed_shots': k, 'value_errors': r.get('value_errors'),
           'phase_errors': r.get('phase_errors'), 'per_102400': lam, 'per_102400_95': [lo * per, hi * per],
           'cost_at_zero_failures': zero, 'expected_cost': exp_cost,
           'expected_cost_95': [dqi_expected_R(lo * per) * q * q * t, dqi_expected_R(hi * per) * q * q * t],
           'expected_ratio': REF_COST['dqi'] / exp_cost}
    c.summary['expected_cost'] = exp_cost
    return out


def run_dqi_shots(c: 'Climb', salt: str, shots: int) -> dict:
    return vqk('verify', 'dqi', c.path, '--salt', salt, '--shots', str(shots), *c.common)


def vqk_dqi_score(num_qubits: int, toffoli: float, failures: int = 0, shots: int = 102400) -> float:
    """R(eps+) Q^2 T as the official verifier computes it (zero failures by default)."""
    import math
    if failures:
        raise NotImplementedError
    eps = -math.expm1(-128.0 * math.log(2.0) / shots)
    rep = math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps))
    return rep * (num_qubits ** 2) * toffoli


def dfthc_numerics(directory: str, words_file: str, brot: int) -> tuple[dict, bool]:
    """lambda_eff and the accuracy metrics of the words our verifier recovered: the official
    numerics (data/verifiers/dfthcsos), called unchanged."""
    sys.path.insert(0, str(HERE / 'data' / 'verifiers'))
    sys.path.insert(0, str(HERE / 'data' / 'kickmix'))
    import numpy as np
    from dfthcsos import verify as official_verify
    inputs = official_verify.load_inputs(pathlib.Path(directory) / official_verify.SUBMISSION_FILE)
    edges = official_verify.load_tree_edges(None, directory)
    metrics = official_verify.evaluate_words(inputs, np.load(words_file), edges, brot)
    return {k: (bool(v) if isinstance(v, (bool, np.bool_)) else float(v)) for k, v in metrics.items()}, \
        official_verify.passes_accuracy(metrics)


def climb_dfthcsos(c: Climb) -> None:
    import numpy as np
    npz = pathlib.Path(c.path) / 'submission.npz'
    with np.load(npz) as z:
        rank_r, bases_b, ensemble_c = z['W'].shape
        orbitals = z['U'].shape[-1]
    shape = ['--N', str(orbitals), '--R', str(rank_r), '--B', str(bases_b), '--C', str(ensemble_c)]
    words = c.out_dir / 'words.npy'

    def run(shots_per_address: int, salt: str) -> dict:
        return vqk('verify', 'dfthcsos', c.path, *shape, '--shots-per-address', str(shots_per_address),
                   '--salt', salt, '--words-out', str(words), *c.common)

    def resources(r: dict) -> None:
        c.summary.update(num_qubits=r.get('num_qubits'), toffoli_per_shot=r.get('toffoli_count'),
                         cost_without_lambda=r.get('cost_without_lambda'), failures=r.get('failed_shots'),
                         by_region=[
                             {'region': 'angle loaders (simulated)', 'toffoli_per_shot': r['resources']['angles_toffoli']},
                             {'region': 'inner state preparation (formula)', 'toffoli_per_shot': r['resources']['inner_state_prep_toffoli']},
                             {'region': 'Givens rotations (formula)', 'toffoli_per_shot': r['resources']['givens_rotations_toffoli']},
                             {'region': 'outer state preparation (formula)', 'toffoli_per_shot': r['resources']['outer_state_prep_toffoli']},
                         ] if 'resources' in r else None,
                         qubits={k: r['resources'][k] for k in ('persistent_qubits', 'temporary_qubits', 'angles_qubits',
                                                                'angles_temporary_qubits', 'heuristic_temporary_qubits')}
                         if 'resources' in r else None)
        if r.get('failures'):
            c.summary['failure_examples'] = r['failures']

    r0 = run(1, '')
    c.rungs['0'] = r0
    # family_sha256 covers the loader circuits only (it seeds the measurement outcomes, as in
    # the official verifier). Two submissions can share loaders and differ in the
    # factorization, so the ledger names the exact submission by both hashes.
    c.summary['sha256'] = r0.get('family_sha256')
    c.summary['npz_sha256'] = hashlib.sha256(npz.read_bytes()).hexdigest()
    resources(r0)
    if c.stop(0, r0):
        return
    metrics, accurate = dfthc_numerics(c.path, str(words), r0['brot'])
    lam = metrics['lambda_eff']
    r1 = {'status': 'PASS' if accurate else 'FAIL', 'metrics': metrics,
          'error': None if accurate else 'the factorization fails an accuracy gate (error_1, error_2, gap or floors)'}
    c.rungs['1'] = r1
    c.summary['margin'] = {k: metrics[k] for k in ('error_1', 'error_2', 'Lambda', 'E_gap', 'lambda_eff')}
    if accurate:
        c.cost(lam * r0['toffoli_count'] * r0['num_qubits'])
    if c.stop(1, r1):
        return
    full = [dict(run(64, s), salt=s) for s in c.salts]
    c.rungs['2'] = full
    worst = max(full, key=lambda r: (r.get('status') != 'PASS', r.get('toffoli_count') or 0))
    resources(worst)
    if worst.get('status') == 'PASS':
        c.cost(lam * worst['toffoli_count'] * worst['num_qubits'])
    if c.stop(2, worst):
        return
    off = [official('dfthcsos', c.path, s) for s in c.salts]
    c.rungs['3'] = off
    worst = max(off, key=lambda r: (r.get('status') != 'PASS', r.get('score') or 0))
    if worst.get('status') == 'PASS':
        c.cost(worst['score'])
        c.summary['official_scores'] = [r['score'] for r in off]
    c.stop(3, worst)


CLIMBS = {'invsqrt': climb_invsqrt, 'dqi': climb_dqi, 'dfthcsos': climb_dfthcsos}


def cmd_run(args: argparse.Namespace) -> int:
    global OFFICIAL_ON
    OFFICIAL_ON = args.official_on if args.official_on == 'dell' else ''
    path = str(pathlib.Path(args.path).resolve())
    if not os.path.exists(path):
        raise SystemExit(f'no such circuit: {path}')
    if args.rung >= 2 and not os.environ.get('VQ_QUEUE_SLOT') and not args.no_queue:
        # Rungs 2 and 3 take every core: wait for a slot in the shared CPU queue (./q), then
        # start again inside it. The ledger's "open" line is written once the slot is ours.
        # The official verifier: 9.3 GB on 86M instructions, 16 GB on 132M; on the Dell it holds nothing here.
        mem_gb = {'dqi': 16 if args.rung >= 3 and args.official_on != 'dell' else 4}.get(args.task, 2)
        queue = str(HERE / 'q')
        os.execv(queue, [queue, '-m', str(mem_gb), '--name', f'ev {args.task} rung {args.rung}', '--',
                         sys.executable, str(pathlib.Path(__file__).resolve()), *sys.argv[1:]])
    run_id = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-') + secrets.token_hex(2)
    out_dir = pathlib.Path(args.out or (HERE / 'runs' / args.task / run_id))
    out_dir.mkdir(parents=True, exist_ok=True)
    salts = args.salts.split(',') if args.salts else [secrets.token_hex(4) for _ in range(DEFAULT_SALTS)]

    ledger_append({'id': run_id, 'event': 'open', 'time': now(), 'task': args.task, 'path': path,
                   'hypothesis': args.hypothesis, 'predicted_cost': args.predict, 'top_rung': args.rung,
                   'salts': salts if args.rung >= 2 else [], 'by': args.by, 'git': git_head(),
                   **({'origin': 'public'} if args.public else {})})
    t0 = time.time()
    climb = Climb(args.task, path, args.rung, salts, out_dir, args.model_cmd, args.threads)
    climb.rate_shots = args.rate if args.task == 'dqi' else 0
    try:
        CLIMBS[args.task](climb)
    except Exception as ex:  # the ledger must show that the run ended, and how
        climb.summary.update(status='ERROR', error=f'{type(ex).__name__}: {ex}')
    summary = climb.summary
    cost = summary.get('cost')
    result = {'id': run_id, 'task': args.task, 'path': path, 'hypothesis': args.hypothesis,
              'predicted_cost': args.predict, **summary}
    if cost and summary['status'] == 'PASS':
        result['predicted_over_measured'] = args.predict / cost
    result['seconds'] = round(time.time() - t0, 2)
    result['ledger'] = str(ledger_path())
    result['details'] = str(out_dir / 'result.json')
    (out_dir / 'result.json').write_text(json.dumps({**result, 'rungs': climb.rungs}, indent=1) + '\n')

    keep = ('status', 'rung', 'failed_at_rung', 'error', 'cost', 'ratio', 'sha256', 'npz_sha256', 'num_qubits', 'toffoli_per_shot',
            'rate', 'expected_cost',
            'rotations_per_shot', 'failures', 'margin', 'official_scores', 'failures_by_salt', 'predicted_over_measured')
    ledger_append({'id': run_id, 'event': 'result', 'time': now(), **{k: result[k] for k in keep if result.get(k) is not None},
                   'seconds': result['seconds'], 'details': result['details']})
    print(json.dumps(result, indent=2))
    return 0 if summary['status'] == 'PASS' else 1


def fmt_cost(v: object) -> str:
    return f'{v:,.3f}' if isinstance(v, (int, float)) else '-'


def cmd_log(args: argparse.Namespace) -> int:
    runs = [r for r in ledger_read() if not args.task or r.get('task') == args.task]
    for r in runs[-args.last:]:
        state = r.get('status', 'OPEN (no result: still running, or it died)')
        rung = f" rung {r['rung']}" if 'rung' in r else ''
        origin = ' [public]' if r.get('origin') == 'public' else ''
        print(f"{r['id']}  {r.get('task', '?'):9s} {state}{rung}  cost {fmt_cost(r.get('cost'))} "
              f"(predicted {fmt_cost(r.get('predicted_cost'))})  x{r.get('ratio', 0):.4f}{origin}")
        print(f"    {r.get('hypothesis', '')}")
        if isinstance(r.get('rate'), dict):
            rt = r['rate']
            print(f"    rate: {rt['failed_shots']} failed of {rt['shots']:,} shots = {rt['per_102400']:.2f} per 102,400 "
                  f"(95%: {rt['per_102400_95'][0]:.2f} to {rt['per_102400_95'][1]:.2f}); expected cost {rt['expected_cost']:,.0f} "
                  f"(x{rt['expected_ratio']:.4f})")
        if r.get('error'):
            print(f"    error: {r['error']}")
    print(f'{len(runs)} runs in {ledger_path()}')
    return 0


def cmd_best(args: argparse.Namespace) -> int:
    best: dict[str, dict] = {}
    for r in ledger_read():
        if r.get('status') != 'PASS' or r.get('cost') is None or r.get('rung', -1) < args.min_rung:
            continue
        if args.task and r.get('task') != args.task:
            continue
        if (r.get('origin') == 'public') != args.public:  # ours and the public reference never mix
            continue
        cur = best.get(r['task'])
        # Lowest cost; at equal cost the run that climbed higher.
        if cur is None or (r['cost'], -r.get('rung', 0)) < (cur['cost'], -cur.get('rung', 0)):
            best[r['task']] = r
    out = {t: {k: best[t].get(k) for k in ('id', 'cost', 'ratio', 'rung', 'path', 'sha256', 'hypothesis')} for t in best}
    if len(out) == len(TASKS):
        product = 1.0
        for t in TASKS:
            product *= out[t]['ratio']
        out['modeled_board_score'] = product ** (1 / 3)
    print(json.dumps(out, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog='ev', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    run = sub.add_parser('run', help='climb the ladder for one circuit and record it')
    run.add_argument('task', choices=TASKS)
    run.add_argument('path', help='a .kmb / .kmx file; for dfthcsos the directory with angle_k_*.kmb and submission.npz')
    run.add_argument('-H', '--hypothesis', required=True, help='what this run is expected to show, and why')
    run.add_argument('-p', '--predict', type=float, required=True, help="the predicted cost (the task's own cost number)")
    run.add_argument('--rung', type=int, default=2, choices=(0, 1, 2, 3), help='highest rung to climb (default 2)')
    run.add_argument('--salts', help=f'comma-separated salts for rungs 2 and 3 (default: {DEFAULT_SALTS} random ones)')
    run.add_argument('--by', default=os.environ.get('VQ_ROLE', ''), help='who runs this (role or session name)')
    run.add_argument('--model-cmd', help='command printing probe=value lines for a failing input; {x} etc. are filled in')
    run.add_argument('--threads', type=int, help='threads for our verifier (default: all)')
    run.add_argument('--out', help='directory for the run files (default runs/<task>/<id>/)')
    run.add_argument('--public', action='store_true',
                     help="a public circuit measured as reference, not ours: recorded as such, left out of `ev best`")
    run.add_argument('--rate', type=int, default=0, metavar='SHOTS',
                     help='dqi: after rung 2, the failure rate on SHOTS shots of our verifier (e.g. 2048000) and the '
                          'expected cost at that rate, recorded as rate and expected_cost')
    run.add_argument('--official-on', choices=('here', 'dell'), default='here',
                     help='where rung 3 runs the official verifier: this PC, or the Dell (tools/dell), one salt at a time')
    run.add_argument('--no-queue', action='store_true',
                     help='do not wait in the CPU queue at rung 2 and above (for the queue\'s own tests)')
    run.set_defaults(fn=cmd_run)
    log = sub.add_parser('log', help='show the ledger')
    log.add_argument('--task', choices=TASKS)
    log.add_argument('--last', type=int, default=20)
    log.set_defaults(fn=cmd_log)
    best = sub.add_parser('best', help='the best passing cost per task')
    best.add_argument('--task', choices=TASKS)
    best.add_argument('--min-rung', type=int, default=1)
    best.add_argument('--public', action='store_true', help='the best public circuit we measured, instead of ours')
    best.set_defaults(fn=cmd_best)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == '__main__':
    sys.exit(main())
