#!/usr/bin/env python3
"""stagea_pass.py <words.npy> <dead.npy> <plan.json> <compile_dir> <out_dir>: stage A at 14 points on every
relation loader of a dealt table (dqi2). For each loader of the plan: point-stage columns = the two
columns other than the dealt one with the fewest dead words of the loader's batch; the tensor in the
kills format; the order (block 2 = the single-slot outputs of the two dealt slots, block 1 = the
fewest free cells in the dealt column, block 3 = the rest); writes the commands to out_dir/cmds.txt
(gen_dfthcsos_sat_kills: the group law and the kills with dead cells, each loader; run them in parallel).
The plan.json is dfthcsos's per-loader dealing plan (loader, column, slots); compile_dir holds each
loader's 4|7 plan (gen_dfthcsos_compile <words> <dir> --engine 47 --k ...), read for its wires only.
Lane dqi2 (docs/dfthcsos/lane-dqi2.md, "STAGE A"); used on flouro_dealt_pass.npy, Dec 4."""
import json
import subprocess
import sys

import numpy as np

words, dead_npy, plan_json, cdir, out = sys.argv[1:6]
plan = json.load(open(plan_json))['loaders']
dead = np.load(dead_npy)
A, NW = dead.shape
J, brot = 5, 7
with open(f'{out}/dead.txt', 'w') as f:
    f.write(''.join(''.join('1' if x else '0' for x in row) + '\n' for row in dead))
ks = [e['loader'] for e in plan]
P_of = {}
for e in plan:
    k, c = e['loader'], e['column']
    sub = dead[:, J * k:J * k + J]
    per = [(int(sub[[a for a in range(A) if a % 16 == l]].sum()), l) for l in range(16) if l != c]
    per.sort()
    P_of[k] = sorted([per[0][1], per[1][1]])
for e in plan:
    k = e['loader']
    P = P_of[k]
    subprocess.run([sys.executable, 'docs/dfthcsos/tools/stagea_dump.py', f'{cdir}/angle_k_{k}.plan', words, str(k),
                    f'{P[0]},{P[1]}', f'{out}/t_k{k}.txt', '--tensor-only', '--kills', f'{out}/x_k{k}.txt'],
                   check=True, stdout=subprocess.DEVNULL)
cmds = []
table = []
B = 'build/clang-release/gen_dfthcsos_sat_kills'
for e in plan:
    k, c, slots = e['loader'], e['column'], e['slots']
    f = open(f'{out}/x_k{k}.txt')
    n, r, H, banks, L, A2, J2, k2, brot2, sel = map(int, f.readline().split())
    for _ in range(banks + L):
        f.readline()
    reach = [list(map(int, f.readline().split()))[1:] for _ in range(r)]
    D = [l.strip() for l in open(f'{out}/dead.txt')]
    free = []
    for o in range(r):
        free.append(len({h for h in range(banks) if 16 * h + c < A
                         and all(((q - sel) % brot) + 1 < brot and D[16 * h + c][J * k + (q - sel) // brot] == '1'
                                 for q in reach[o])}))
    oslots = [sorted({(q - sel) // brot for q in reach[o]}) for o in range(r)]
    b2 = [o for o in range(r) if len(oslots[o]) == 1 and oslots[o][0] in slots]
    rest = sorted([o for o in range(r) if o not in b2], key=lambda o: free[o])
    order = rest[:8] + b2 + rest[8:]
    sizes = [8, len(b2), r - 8 - len(b2)]
    planstr = ','.join(str(x) for x in sizes if x)
    nxt = f'{out}/x_k{k + 1}.txt' if (k + 1) in ks else ''
    R = f"--plan {planstr} --kmax 2 --dmax 4 --zprice 2 --anneal 2000 --order {','.join(map(str, order))}"
    cmds.append(f"{B} {out}/x_k{k}.txt --plan {planstr} --kmax 0 --dmax 0 --order {','.join(map(str, order))} > {out}/base_k{k}.json")
    cmds.append(f"{B} {out}/x_k{k}.txt {R} --free dead --dead {out}/dead.txt" + (f" --next {nxt}" if nxt else '') + f" > {out}/kd_k{k}.json")
    table.append(dict(loader=k, outputs=r, point_columns=P_of[k], dealt_column=c, slots=slots,
                      block2_banks=[free[o] for o in b2], plan=planstr))
open(f'{out}/cmds.txt', 'w').write('\n'.join(cmds) + '\n')
json.dump(table, open(f'{out}/prep.json', 'w'))
for t in table:
    print(json.dumps(t))
