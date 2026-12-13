#!/usr/bin/env python3
"""stagea_cover_check.py: a stage-A cover checked against its tensor and packaged (lane dqi2).

    stagea_cover_check.py <tensor_kills.txt> <cover.json> <out.json> --table T --loader K --points 6,11

<tensor_kills.txt>: stagea_dump.py's --kills file (header, each bank's and low address's coordinates,
each basis output's written bits, the tensor rows); <cover.json>: gen_dfthcsos_sat_kills --save-cover.
Recomputes every output's mixed part off the points from the products that reach it (a1 (x) y1 + a2 (x) y2)
and the free cells set ((output, address): the rank-1 alpha(bank) (x) beta(low)), and requires it to
equal the tensor. Then writes <out.json>: the table, the loader, the special points, the 14 low points
and the coordinate conventions, each basis output's written bits, the products, the cells set (with
their banks and low points), and the check's result.
"""
import json
import sys


def main():
    a = sys.argv
    get = lambda f: a[a.index(f) + 1]
    f = open(a[1])
    n, r, H, banks, L, A, J, k, brot, sel = map(int, f.readline().split())
    alpha = [f.readline().strip() for _ in range(banks)]
    beta = [f.readline().strip() for _ in range(L)]
    reach = [list(map(int, f.readline().split()))[1:] for _ in range(r)]
    rows = [f.readline().strip() for _ in range(H)]
    cover = json.load(open(a[2]))
    # the tensor: T[o][i] = n-bit low mask of high row i
    T = [[0] * H for _ in range(r)]
    for i in range(H):
        for o in range(r):
            for t in range(n):
                if rows[i][t + n * o] == '1':
                    T[o][i] |= 1 << t
    acc = [[0] * H for _ in range(r)]
    for p in cover['products']:
        for o in p['outputs']:
            for i in range(H):
                if p['a1'][i] == '1':
                    acc[o][i] ^= p['y1']
                if p['a2'][i] == '1':
                    acc[o][i] ^= p['y2']
    cells = []
    for o, addr in cover['cells_set']:
        h, l = addr // 16, addr % 16
        bm = sum(1 << t for t in range(n) if beta[l][t + 1] == '1')
        for i in range(H):
            if alpha[h][i + 1] == '1':
                acc[o][i] ^= bm
        cells.append({'output': o, 'address': addr, 'bank': h, 'low': l, 'written_bits': reach[o]})
    # a product plus the cells must give the tensor exactly (the cells move the target: the tensor the
    # products cover is the original plus the cells' terms)
    ok = all(acc[o][i] == T[o][i] for o in range(r) for i in range(H))
    P = [int(x) for x in get('--points').split(',')]
    Q = [l for l in range(16) if l not in P]
    out = {
        'about': 'dqi2 stage-A cover (lane-dqi2.md, STAGE A): the off-point products of one loader, checked against '
                 'its tensor by docs/dfthcsos/tools/stagea_cover_check.py',
        'table': get('--table'), 'loader': int(get('--loader')), 'special_points': P, 'low_points': Q,
        'reference_low_point': Q[0], 'n_low_coordinates': n, 'high_coordinates': H, 'full_banks': banks,
        'J': J, 'brot': brot, 'sel': sel,
        'conventions': cover['conventions'] + '; written bit q = word qubit sel + slot * brot + bit',
        'basis_output_written_bits': reach,
        'products': cover['products'], 'products_count': len(cover['products']),
        'cells_set': cells,
        'check': {'products_and_cells_give_the_tensor': ok, 'replay_cleared': cover['cleared']},
    }
    json.dump(out, open(a[3], 'w'), indent=1)
    print(json.dumps({'products': len(cover['products']), 'cells_set': len(cells), 'check': ok}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
