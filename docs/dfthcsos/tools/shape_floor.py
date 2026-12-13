"""Shape scans for headroom.md: the official cost model over shapes, with a loader model.

    .venv/bin/python -I docs/dfthcsos/tools/shape_floor.py

Formula terms: the verifier's own SpinFreeData_V1 (through shape_cost.terms).  Loaders are not
formula; two models are printed, both built on the counting floor t(A, n, m) of floors.py:
    floor  : every loader at the counting floor for A rows and m = J*(brot-1) free output bits
             (one bit per word is gauge, headroom.md section 2)
    engine : the public engine's distance from that floor, 215/168 = 1.28 (measured on 7961b0d6d9ae)
"""
import functools, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from shape_cost import terms  # noqa: E402

LAMBDA_FLOOR, PUBLIC = 46.78618, 244302831.70
ENGINE = 215.0 / 168.0


@functools.lru_cache(maxsize=None)
def tfloor(A, m):
    """Least t with t^2 + (2n - 1 - log2 6 + m) t + m (n + 1) >= A m (floors.py's count, summed)."""
    n = max(1, (A - 1).bit_length())
    b = 2 * n - 1 - math.log2(6) + m
    t = max(0, int((-b + math.sqrt(b * b + 4 * (A * m - m * (n + 1)))) / 2) - 1)
    while t * t + b * t + m * (n + 1) < A * m:
        t += 1
    return t


def price(R, B, C, brot, J, model=ENGINE, lam=46.8627):
    K = math.ceil(75 / J)
    A = 76 + R * B
    per = tfloor(A, J * (brot - 1)) * model
    r = terms(R, B, C, brot, J, 0)
    T = r['T'] + 2 * K * per
    return dict(shape=f'({R},{B},{C})', brot=brot, J=J, K=K, A=A, RC=R * C, weights=R * B * C, per_loader=per, loaders2=2 * K * per,
                inner=r['inner'], outer=r['outer'], givens=r['givens'], T=T, Q=r['Q'], inner_t=r['inner_t'],
                cost=lam * T * r['Q'], vs_public=lam * T * r['Q'] / PUBLIC)


def row(d):
    return (f"{d['shape']:>12} brot {d['brot']} J {d['J']:>2} K {d['K']:>2} A {d['A']:>4} RC {d['RC']:>3} weights {d['weights']:>6} | "
            f"loaders {d['loaders2']:>6.0f} ({d['per_loader']:.0f} each) inner {d['inner']:>4} givens {d['givens']} outer {d['outer']} | "
            f"T {d['T']:>6.0f} Q {d['Q']} (inner_t {d['inner_t']}) | cost {d['cost'] / 1e6:7.2f}M = {d['vs_public']:.3f} x public")


if __name__ == '__main__':
    print('== calibration: the public best, engine model (measured: loaders 6,450, T 12,872, Q 405)')
    print(row(price(9, 127, 45, 7, 5)))
    print('== the public shape, loaders at the counting floor, lambda at its floor (a floor for this shape, brot and J)')
    print(row(price(9, 127, 45, 7, 5, model=1.0, lam=LAMBDA_FLOOR)))
    print('== J at the public shape (engine model)')
    for J in (4, 5, 6, 7, 8, 10):
        print(row(price(9, 127, 45, 7, J)))
    print('== brot 6 at the public shape')
    for J in (5, 6, 7):
        print(row(price(9, 127, 45, 6, J)))
    print('== smaller groups, same capacity (about 1,140 vectors, about 405 squares), engine model')
    for s in [(9, 127, 45, 7, 5), (10, 111, 41, 7, 5), (12, 95, 34, 7, 5), (14, 79, 29, 7, 5), (18, 63, 23, 7, 5), (24, 47, 17, 7, 5),
              (18, 63, 23, 6, 6), (24, 47, 17, 6, 6), (36, 31, 11, 6, 6), (72, 15, 6, 6, 6)]:
        print(row(price(*s)))
    print('== smaller groups that need more vectors (what a shortfall in capacity costs)')
    for s in [(20, 63, 21, 7, 5), (22, 63, 19, 7, 5), (24, 63, 17, 7, 5), (28, 63, 15, 7, 5), (31, 63, 14, 7, 5),
              (30, 47, 14, 7, 5), (36, 47, 12, 7, 5), (41, 47, 10, 7, 5)]:
        print(row(price(*s)))
    print('== more squares at (18,63,C) and (24,47,C)')
    for s in [(18, 63, 23, 7, 5), (18, 63, 26, 7, 5), (18, 63, 30, 7, 5), (18, 63, 36, 7, 5), (24, 47, 17, 7, 5), (24, 47, 22, 7, 5), (24, 47, 28, 7, 5)]:
        print(row(price(*s)))
    print('== floor over all shapes with R*C >= 290 and R*B >= 290 (the proved accuracy floor), loaders at the counting floor, lambda at its floor')
    for brot in (5, 6, 7):
        best = None
        for R in range(1, 291):
            C = math.ceil(290 / R)
            for B in range(max(1, math.ceil(290 / R)), 200):
                if 76 + R * B > 4096:
                    break
                for J in (5, 6, 7, 8, 10):
                    if 12 + J * brot > 128:
                        continue
                    try:
                        d = price(R, B, C, brot, J, model=1.0, lam=LAMBDA_FLOOR)
                    except Exception:
                        continue
                    if best is None or d['cost'] < best['cost']:
                        best = d
        print(row(best))
