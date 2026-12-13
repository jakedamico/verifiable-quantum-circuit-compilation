#!/usr/bin/env python3
"""The candidate tables of docs/dqi/public.md, as markdown.

Usage: .venv/bin/python -I docs/dqi/tools/table.py <manifest.csv> <runs/dqi/public> [--rest]

Default: one row per file we downloaded and measured (runs/dqi/public/<sha12>/verify.json from
`vqk verify dqi`, 102,400 shots of our draw, default salt), next to the catalogue's numbers.
--rest: the catalogue's DQI rows we did not download, from the manifest alone.
"""
import csv, json, math, os, sys

REF = 24439463583672.93
SHOTS = 102400

def rep(k, n=SHOTS, log2_delta=-128.0):
    """The verifier's repetition factor for k failed shots (Clopper-Pearson upper bound, bisection)."""
    if k == 0:
        eps = -math.expm1(log2_delta * math.log(2.0) / n)
    else:
        # upper bound p with P(Binomial(n, p) <= k) = delta
        target = log2_delta * math.log(2.0)
        lo, hi = k / n, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            # log of the binomial CDF at k
            terms = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(mid) + (n - i) * math.log1p(-mid) for i in range(k + 1)]
            m = max(terms)
            logcdf = m + math.log(sum(math.exp(t - m) for t in terms))
            if logcdf > target:
                lo = mid
            else:
                hi = mid
        eps = hi
    return math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps))

R0 = rep(0)

def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None

def main():
    manifest, runs = sys.argv[1], sys.argv[2]
    rest = '--rest' in sys.argv
    csv.field_size_limit(10**9)
    rows = [r for r in csv.DictReader(open(manifest, newline='', encoding='utf-8')) if r['task'] == 'dqi']
    extra = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extra_files.json')
    if os.path.exists(extra) and not rest:  # files we hold that the catalogue does not list
        rows += list(json.load(open(extra, encoding='utf-8')).values())
    have = {d for d in os.listdir(runs) if os.path.exists(os.path.join(runs, d, 'verify.json'))}
    if rest:
        out = []
        for r in rows:
            if r['sha12'] in have:
                continue
            zf = num(r['dqi_zero_failure_cost']) or num(r['local_task_score'])
            q = int(r['qubits'])
            out.append((zf, '| `%s` | %d | %s | %s | %.2f | %s | %s | %s |' % (
                r['sha12'], q, format(zf / (R0 * q * q), ',.0f'), format(zf / 1e9, ',.2f'), REF / zf,
                format(num(r['dqi_expected_cost']) / 1e9, ',.2f') if num(r['dqi_expected_cost']) else '',
                r['author'], (r['public_since'] or r['release_date'] or r['first_seen'])[:10])))
        print('| sha12 | Q | T (cost / R(0) Q^2) | cost e9 at 0 failures | ratio | expected cost e9 | author | first seen |')
        print('|---|---:|---:|---:|---:|---:|---|---|')
        for _, line in sorted(out):
            print(line)
        return
    by = {r['sha12']: r for r in rows}
    out = []
    for s in sorted(have):
        v = json.load(open(os.path.join(runs, s, 'verify.json')))
        r = by.get(s, {})
        q, t = v['num_qubits'], v['toffoli_count']
        fails = v['value_errors'] + v['phase_errors']
        zero = R0 * q * q * t
        claimed = num(r.get('dqi_zero_failure_cost')) or num(r.get('local_task_score'))
        exp = num(r.get('dqi_expected_cost'))
        e9 = lambda x: format(x / 1e9, ',.3f')
        out.append((zero, '| `%s` | %d | %s | %s | %d+%d | %s | %.3f | %s | %.3f | %s | %s | %s | %s |' % (
            s, q, format(t, ',.1f'), format(v['max_toffoli_count'], ','), v['value_errors'], v['phase_errors'], e9(v['score']), REF / v['score'],
            e9(zero), REF / zero, e9(claimed) if claimed else '', e9(exp) if exp else '',
            r.get('author', '?'), (r.get('public_since') or r.get('release_date') or r.get('first_seen') or '?')[:10])))
    print('| sha12 | Q | T mean/shot | T static | failed shots (value+phase) | cost e9, this draw | ratio | cost e9 at 0 failures | ratio | catalogue: cost e9 at 0 failures | catalogue: expected cost e9 | author (catalogue) | first seen |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|')
    for _, line in sorted(out):
        print(line)
    print()
    print('R(0) = %.10f, R(1) = %.10f, R(2) = %.10f' % (R0, rep(1), rep(2)))

main()
