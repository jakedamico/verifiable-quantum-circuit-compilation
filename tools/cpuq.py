"""q: the shared CPU queue (PLAN.md section 5). Heavy runs from every worktree wait here for
a slot, so the sessions never fight for the machine.

    ./q [-n THREADS] [-m GB] [--name LABEL] [--long] [--gpu] -- <command> [args...]
    ./q status
    ./q lab on|off
    ./q gpu off|on        hold every GPU job in the queue (Jake is using the card); on releases them

`./q -- cmd` waits for its turn, runs `cmd` pinned to its CPUs, and exits with cmd's exit
code. Without -n a job takes half the budget (8 of 16 threads), so two jobs run side by
side and no session ever holds the whole machine by default; `-n 4` asks for less, `-n 16`
for everything. The job is pinned with the scheduler's affinity mask, so it cannot use
more than it asked for: our verifier and the official ones size their thread pools from
that mask. `-m` is the job's peak memory in GB (default 2); jobs are admitted only while
their sum fits in RAM.

Turns are shared between sessions, not handed out in arrival order: the next job is the
oldest one of the session (role, or worktree) that was served longest ago. A session that
queues ten long jobs gets one turn, then everyone else waiting gets theirs. When the job
whose turn it is does not fit (a 6 GB job while a 16 GB one runs), the next job in turn
that does fit starts instead, so a small job never waits behind one that cannot run yet;
once a job has waited 10 minutes nothing passes it any more (and no long job starts while it waits for memory), so a large job is not
starved by small ones either.

Memory is counted as it is used, not only as it was claimed: a running job counts for the
larger of its claim and what its cage holds now, its peak goes into the history, and `q`
says so when a job ends far above its claim.

Every job runs in a memory cage of its own (a systemd scope, no swap): if it grows past
its claim by more than 6 GB, or by more than half, the kernel kills that job alone, and `q`
says so (a job with the default claim of 2 GB dies at 8).
Without the cage a runaway job takes the whole machine's memory, and the kernel's choice
of what to kill then stops a session's whole window (Dec 3: an 18 GB search started
outside the queue did exactly that). So say `-m` honestly.

`--long` is for a job of many minutes or hours (a fit, a solver search): it runs at low
priority (nice 15) on 2 threads unless -n says otherwise, on the upper half of the CPUs,
which short jobs may hold at the same time: the scheduler gives them the cores and the
long job the time they leave. Long jobs take turns among themselves and never keep a
short job waiting, except through memory. Up to 8 long threads run at once.

`--gpu` asks for the graphics card too: one GPU job runs at a time, whatever its class. A
job waiting for the card does not hold up jobs that do not need it, and GPU jobs take their
turns in a round of their own, so the card alternates between the sessions that use it.

`./q lab on` is Lab-day mode: the budget drops from every thread to all but 4 (12 of 16
here), on the CPUs above the first two cores, at nice 10. `./q lab off` ends it. Jobs
already running keep what they have.

Inside a slot, `./q -- cmd` runs cmd at once (no nested wait), so a queued script may call
queued tools. The state is in runs/queue/ of the main checkout: one ticket per job, the
`lab` flag, `served.json` (when each session last got a turn) and `history.jsonl` (what
ran, who asked, how long it waited and ran). Every worktree's `./q` runs this one file
from the main checkout, so all sessions follow the same rule.
"""

from __future__ import annotations

import ctypes
import datetime
import fcntl
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parents[1]
LAB_RESERVED = 4      # threads left to the Lab day (the first two cores)
LAB_NICE = 10
MEM_RESERVE_GB = 4.0  # left for the sessions themselves and the system
DEFAULT_MEM_GB = 2.0
DEFAULT_SHARE = 0.5   # of the budget, for a job that does not say -n
POLICY = 3            # 1: strict arrival order. 2: turns shared between owners. 3: long and GPU jobs.
LONG_POOL = 8         # CPUs (the last ones) that long jobs may run on, at LONG_NICE
LONG_DEFAULT = 2      # threads of a long job that does not say -n
LONG_NICE = 15
CAGE_SLACK_GB = 6.0   # a job is killed when it passes max(claim + this, claim * CAGE_FACTOR)
CAGE_FACTOR = 1.5
STARVE_SECONDS = 600  # a job that has waited this long is not passed by jobs behind it
CGROUP_ROOT = pathlib.Path('/sys/fs/cgroup')
POLL_SECONDS = 0.5


def main_checkout() -> pathlib.Path:
    try:
        common = subprocess.run(['git', '-C', str(HERE), 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                                capture_output=True, text=True, check=True).stdout.strip()
        return pathlib.Path(common).parent
    except (subprocess.CalledProcessError, FileNotFoundError):
        return HERE


STATE = pathlib.Path(os.environ.get('VQ_QUEUE_DIR') or main_checkout() / 'runs' / 'queue')
JOBS = STATE / 'jobs'


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class Locked:
    """The queue's state, held under one file lock."""

    def __enter__(self) -> 'Locked':
        JOBS.mkdir(parents=True, exist_ok=True)
        self.f = open(STATE / 'lock', 'a+')
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc: object) -> None:
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()

    def jobs(self) -> list[dict]:
        """Live tickets in arrival order; tickets whose owner is gone are removed."""
        out = []
        for p in sorted(JOBS.glob('*.json')):
            try:
                job = json.loads(p.read_text())
            except (json.JSONDecodeError, OSError):
                continue
            if proc_start(job['pid']) != job['pid_start']:
                p.unlink(missing_ok=True)
                continue
            out.append(job)
        return sorted(out, key=lambda j: j['seq'])

    def next_seq(self) -> int:
        p = STATE / 'seq'
        seq = int(p.read_text()) + 1 if p.exists() else 1
        p.write_text(str(seq))
        return seq

    def write(self, job: dict) -> None:
        tmp = JOBS / f"{job['seq']:08d}.tmp"
        tmp.write_text(json.dumps(job))
        tmp.replace(JOBS / f"{job['seq']:08d}.json")

    def remove(self, job: dict) -> None:
        (JOBS / f"{job['seq']:08d}.json").unlink(missing_ok=True)


def cage_gb(mem_gb: float) -> float:
    return max(mem_gb + CAGE_SLACK_GB, mem_gb * CAGE_FACTOR)


_CAGE_OK: bool | None = None


def cage(command: list[str], mem_gb: float) -> list[str]:
    """The command inside a systemd scope of its own with a memory limit, where this
    machine's user manager can make one; the bare command elsewhere."""
    global _CAGE_OK
    if os.environ.get('VQ_QUEUE_NO_CAGE'):
        return command
    wrap = ['systemd-run', '--user', '--scope', '--quiet', '--collect']
    if _CAGE_OK is None:
        try:
            _CAGE_OK = subprocess.run([*wrap, '--', 'true'], capture_output=True, timeout=20).returncode == 0
        except (OSError, subprocess.SubprocessError):
            _CAGE_OK = False
    if not _CAGE_OK:
        return command
    return [*wrap, '-p', f'MemoryMax={int(cage_gb(mem_gb) * 1024)}M', '-p', 'MemorySwapMax=0', '-p', 'OOMPolicy=continue',
            '--', *command]


def cgroup_of(pid: int) -> str:
    """The cgroup directory of a process when it is a scope of its own (a cage), else ''."""
    try:
        for line in pathlib.Path(f'/proc/{pid}/cgroup').read_text().splitlines():
            if line.startswith('0::') and line.rstrip().endswith('.scope') and '/run-' in line:
                return str(CGROUP_ROOT / line[3:].strip().lstrip('/'))
    except OSError:
        pass
    return ''


def cgroup_gb(path: str, what: str) -> float:
    """memory.current or memory.peak of a cage in GB; 0 when it cannot be read."""
    if not path:
        return 0.0
    try:
        return int(pathlib.Path(path, what).read_text()) / 2**30
    except (OSError, ValueError):
        return 0.0


def proc_start(pid: int) -> str | None:
    """A process's start time (clock ticks since boot): with the pid, its identity."""
    try:
        stat = pathlib.Path(f'/proc/{pid}/stat').read_text()
        return stat[stat.rindex(')') + 2:].split()[19]
    except (OSError, ValueError, IndexError):
        return None


def gpu_held() -> bool:
    """`./q gpu off`: no GPU job starts until `./q gpu on` (Jake is using the card)."""
    return (STATE / 'gpu_off').exists()


def lab_mode() -> bool:
    return (STATE / 'lab').exists()


def machine_cpus() -> list[int]:
    return list(range(os.cpu_count() or 1))


def allowed_cpus() -> list[int]:
    cpus = machine_cpus()
    return cpus[LAB_RESERVED:] if lab_mode() and len(cpus) > LAB_RESERVED else cpus


def mem_budget_gb() -> float:
    for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemTotal:'):
            return max(1.0, int(line.split()[1]) / 2**20 - MEM_RESERVE_GB)
    return 16.0


def owner_of(role: str, cwd: str) -> str:
    """Who a job belongs to: its role, else the worktree it was started in."""
    if role:
        return role
    main = main_checkout()
    try:
        top = pathlib.Path(cwd).resolve().relative_to(main.parent).parts[0]
    except (ValueError, IndexError):
        return cwd
    if top == main.name:
        return 'main'
    return top[len(main.name) + 1:] if top.startswith(main.name + '-') else top


def read_served() -> dict:
    try:
        return json.loads((STATE / 'served.json').read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def is_long(job: dict) -> bool:
    return bool(job.get('long'))


def round_key(job: dict) -> str:
    """Which round a job takes its turns in: long jobs and GPU jobs each keep a round of their
    own, so a session's short CPU jobs never push its GPU jobs to the back."""
    return ('long:' if is_long(job) else 'gpu:' if job.get('gpu') else '') + job.get('owner', '')


def turn_order(waiting: list[dict]) -> list[dict]:
    """The waiting jobs in the order of their turns. Turns go round the owners: the owner
    served longest ago in the job's round, and its oldest job."""
    served = read_served()
    return sorted(waiting, key=lambda j: (served.get(round_key(j), 0.0), j['seq']))


def waited_seconds(job: dict) -> float:
    try:
        t = datetime.datetime.strptime(job['enqueued'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)
        return (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds()
    except (KeyError, ValueError):
        return 0.0


def slot_size(job: dict, budget: int) -> int:
    if is_long(job):
        return max(1, min(job['threads'] or LONG_DEFAULT, min(LONG_POOL, budget)))
    return max(1, min(job['threads'] or int(budget * DEFAULT_SHARE), budget))


def admit(q: Locked, me: dict) -> list[int] | None:
    """The CPUs for this job if it may start now: it fits, and no job ahead of it in turn
    could start instead or has waited too long to be passed."""
    jobs = q.jobs()
    if not any(j['seq'] == me['seq'] for j in jobs):  # our ticket was lost (state wiped): rejoin
        q.write(me)
        jobs = q.jobs()
    running = [j for j in jobs if j['state'] == 'running']
    gpu_busy = any(j.get('gpu') for j in running) or gpu_held()
    # Our own class only, and nobody waits behind a job that is waiting for the card.
    waiting = [j for j in jobs if j['state'] == 'waiting' and is_long(j) == is_long(me)
               and not (j.get('gpu') and gpu_busy)]
    if not any(j['seq'] == me['seq'] for j in waiting):
        return None
    allowed = allowed_cpus()
    if is_long(me):
        pool = allowed[-min(LONG_POOL, len(allowed)):]
        busy = {c for j in running if is_long(j) for c in j['cpus']}
        free = [c for c in reversed(pool) if c not in busy]
    else:
        busy = {c for j in running if not is_long(j) for c in j['cpus']}
        free = [c for c in allowed if c not in busy]
    # A running job counts for what it holds now when that is more than it claimed.
    mem_used = sum(max(j['mem_gb'], cgroup_gb(j.get('cgroup', ''), 'memory.current')) for j in running)
    budget = mem_budget_gb()

    def fits(job: dict) -> bool:
        fits_mem = mem_used + job['mem_gb'] <= budget or not running  # a job larger than RAM still runs, alone
        return len(free) >= slot_size(job, len(allowed)) and fits_mem

    # Memory only long jobs can give back: what they hold now. A job that would not fit even
    # with every short job gone waits for a long one to end, and holding short jobs back
    # behind it would not bring that moment closer (Dec 3: a starved 6 GB job behind a long
    # 9 GB claim stopped every short and GPU job, and left the card idle).
    long_mem = sum(max(j['mem_gb'], cgroup_gb(j.get('cgroup', ''), 'memory.current')) for j in running if is_long(j))

    for job in turn_order(waiting):
        if job['seq'] == me['seq']:
            break
        if fits(job):
            return None   # its turn comes first, and it can start now
        if waited_seconds(job) >= STARVE_SECONDS and (is_long(me) or long_mem + job['mem_gb'] <= budget):
            return None   # it has waited too long to be passed, and what it waits for is short jobs ending
    if is_long(me):
        # Long jobs use CPUs of their own but the same memory: a short job that has waited too
        # long for memory is not kept waiting by long jobs starting beside it.
        for job in jobs:
            if (job['state'] == 'waiting' and not is_long(job) and not (job.get('gpu') and gpu_busy)
                    and waited_seconds(job) >= STARVE_SECONDS and mem_used + job['mem_gb'] > budget):
                return None
    if not fits(me):
        return None
    return sorted(free[:slot_size(me, len(allowed))])


def describe(job: dict) -> str:
    if job['state'] == 'running':
        n = len(job['cpus'])
    elif job.get('v', 1) < 2:
        n = job['threads'] or 'all'
    else:
        n = slot_size(job, len(allowed_cpus()))
    who = job.get('owner') or job['role'] or '?'
    kind = (', long' if is_long(job) else '') + (', GPU' if job.get('gpu') else '')
    held = cgroup_gb(job.get('cgroup', ''), 'memory.current') if job['state'] == 'running' else 0.0
    mem = f"{job['mem_gb']:g} GB" + (f", holds {held:.1f}" if held > job['mem_gb'] else '')
    return f"#{job['seq']} {who}: {job['name']} ({n} threads, {mem}{kind})"


def cmd_run(threads: int | None, mem_gb: float, name: str | None, command: list[str], long: bool = False,
            gpu: bool = False) -> int:
    if os.environ.get('VQ_QUEUE_SLOT'):  # already in a slot
        return subprocess.run(command).returncode
    role = os.environ.get('VQ_ROLE', '')
    me = {'v': POLICY, 'pid': os.getpid(), 'pid_start': proc_start(os.getpid()), 'role': role,
          'owner': owner_of(role, os.getcwd()), 'cwd': os.getcwd(), 'cmd': command,
          'name': name or ' '.join(command)[:80], 'threads': threads, 'mem_gb': mem_gb, 'state': 'waiting',
          'cpus': [], 'enqueued': now(), 'long': long, 'gpu': gpu}
    with Locked() as q:
        me['seq'] = q.next_seq()
        q.write(me)
    child: subprocess.Popen | None = None

    def leave() -> None:
        with Locked() as q:
            q.remove(me)

    def on_signal(signum: int, frame: object) -> None:
        if child is not None and child.poll() is None:
            child.send_signal(signum)  # the job decides how to stop; we wait for it below
        else:
            leave()
            sys.exit(128 + signum)

    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, on_signal)

    t0 = time.time()
    said = 0.0
    while True:
        with Locked() as q:
            cpus = admit(q, me)
            if cpus is not None:
                me.update(state='running', cpus=cpus, started=now(), lab=lab_mode())
                q.write(me)
                served = read_served()
                served[round_key(me)] = time.time()
                (STATE / 'served.json').write_text(json.dumps(served))
                break
            others = [j for j in q.jobs() if j['seq'] != me['seq']]
            holding = [describe(j) for j in others if j['state'] == 'running']
            waiting = sum(1 for j in others if j['state'] == 'waiting')
        if time.time() - said >= 30:
            said = time.time()
            print(f"q: #{me['seq']} waiting {said - t0:.0f} s; running: " + ('; '.join(holding[:4]) or 'nothing') +
                  f"; {waiting} other job(s) waiting", file=sys.stderr, flush=True)
        time.sleep(POLL_SECONDS)
    waited = time.time() - t0

    env = dict(os.environ, VQ_QUEUE_SLOT=str(me['seq']), VQ_THREADS=str(len(cpus)))
    for var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS',
                'CMAKE_BUILD_PARALLEL_LEVEL'):
        env[var] = str(len(cpus))
    nice = LONG_NICE if long else (LAB_NICE if me['lab'] else 0)

    def pin() -> None:
        os.sched_setaffinity(0, cpus)
        if nice:
            os.nice(nice)
        try:  # if this wrapper is killed outright, the job is told to stop too
            ctypes.CDLL(None).prctl(1, int(signal.SIGTERM))  # PR_SET_PDEATHSIG
        except (OSError, AttributeError):
            pass

    t1 = time.time()
    caged = cage(command, mem_gb)
    peak = 0.0
    try:
        child = subprocess.Popen(caged, env=env, preexec_fn=pin)
        group = ''
        while True:
            try:
                code = child.wait(timeout=1.0)
                break
            except subprocess.TimeoutExpired:
                pass
            if caged is not command and not group:
                group = cgroup_of(child.pid)
                if group:  # other jobs' admission reads what this cage holds
                    me['cgroup'] = group
                    with Locked() as q:
                        q.write(me)
            peak = max(peak, cgroup_gb(group, 'memory.peak'))
    except FileNotFoundError:
        print(f'q: no such command: {command[0]}', file=sys.stderr)
        code = 127
    ran = time.time() - t1
    if peak > mem_gb * 1.25 + 0.5:
        print(f"q: #{me['seq']} peaked at {peak:.1f} GB against a claim of {mem_gb:g} GB: say -m {int(peak) + 1} next time, "
              f"so the queue can keep the machine's memory.", file=sys.stderr, flush=True)
    if code == -signal.SIGKILL and caged is not command:
        print(f"q: #{me['seq']} was killed. If nobody killed it, it passed its memory limit: {cage_gb(mem_gb):g} GB "
              f"for a claim of {mem_gb:g} GB (-m). Say its real peak with -m, or bound what it builds.",
              file=sys.stderr, flush=True)
    with Locked() as q:
        q.remove(me)
        with open(STATE / 'history.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps({'seq': me['seq'], 'role': me['role'], 'owner': me['owner'], 'name': me['name'], 'cwd': me['cwd'],
                                'threads': len(cpus), 'mem_gb': mem_gb, 'lab': me['lab'], 'long': long, 'gpu': gpu,
                                'enqueued': me['enqueued'],
                                'waited_s': round(waited, 1), 'ran_s': round(ran, 1), 'peak_gb': round(peak, 2),
                                'exit': code}) + '\n')
    return code if code >= 0 else 128 - code


def cmd_status() -> int:
    with Locked() as q:
        jobs = q.jobs()
    allowed = allowed_cpus()
    running = [j for j in jobs if j['state'] == 'running']
    busy = sum(len(j['cpus']) for j in running if not is_long(j))
    print(f"budget {len(allowed)} threads{' (Lab day: low priority)' if lab_mode() else ''}"
          f"{' (GPU held: ./q gpu on releases it)' if gpu_held() else ''}, {mem_budget_gb():.0f} GB; "
          f"{busy} threads and {sum(max(j['mem_gb'], cgroup_gb(j.get('cgroup', ''), 'memory.current')) for j in running):.1f} GB in use"
          + (f"; {sum(len(j['cpus']) for j in running if is_long(j))} long threads at low priority"
             if any(is_long(j) for j in running) else ''))
    for j in jobs:
        since = j.get('started') if j['state'] == 'running' else j['enqueued']
        print(f"  {j['state']:8s} {describe(j)}  since {since}  in {j['cwd']}")
    if not jobs:
        print('  idle')
    return 0


def cmd_gpu(arg: str) -> int:
    STATE.mkdir(parents=True, exist_ok=True)
    flag = STATE / 'gpu_off'
    if arg == 'off':
        flag.write_text(now() + '\n')
    elif arg == 'on':
        flag.unlink(missing_ok=True)
    else:
        raise SystemExit('q gpu off|on')
    return cmd_status()


def cmd_lab(arg: str) -> int:
    STATE.mkdir(parents=True, exist_ok=True)
    flag = STATE / 'lab'
    if arg == 'on':
        flag.write_text(now() + '\n')
    elif arg == 'off':
        flag.unlink(missing_ok=True)
    else:
        raise SystemExit('q lab on|off')
    return cmd_status()


def main() -> int:
    argv = sys.argv[1:]
    if not argv or argv[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return 0
    if argv[0] == 'status':
        return cmd_status()
    if argv[0] == 'lab':
        return cmd_lab(argv[1] if len(argv) > 1 else '')
    if argv[0] == 'gpu':
        return cmd_gpu(argv[1] if len(argv) > 1 else '')
    threads: int | None = None
    mem_gb = DEFAULT_MEM_GB
    name: str | None = None
    long = gpu = False
    i = 0
    while i < len(argv) and argv[i] != '--':
        if argv[i] in ('--long', '--gpu'):
            long, gpu = long or argv[i] == '--long', gpu or argv[i] == '--gpu'
            i += 1
            continue
        if argv[i] == '-n' and i + 1 < len(argv):
            threads = max(1, int(argv[i + 1]))
        elif argv[i] == '-m' and i + 1 < len(argv):
            mem_gb = float(argv[i + 1])
        elif argv[i] == '--name' and i + 1 < len(argv):
            name = argv[i + 1]
        else:
            raise SystemExit(f'q: unexpected argument {argv[i]!r} (the command goes after --; see ./q --help)')
        i += 2
    command = argv[i + 1:]
    if not command:
        raise SystemExit('q: no command (usage: ./q [-n THREADS] [-m GB] [--name LABEL] [--long] [--gpu] -- <command> [args...])')
    return cmd_run(threads, mem_gb, name, command, long, gpu)


if __name__ == '__main__':
    sys.exit(main())
