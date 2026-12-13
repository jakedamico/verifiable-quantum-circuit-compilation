"""How T_tot and Q_tot follow from the shape, term by term, with the official cost model
(data/verifiers/dfthcsos/scoreinfra/costs_prepare.py, imported unchanged; KEEP_BITS chi = 10, N = 76).
The loader Toffolis per pass and the loaders' scratch are inputs (they are simulated, not formula).

Run: .venv/bin/python -I docs/dfthcsos/tools/shape_cost.py R,B,C,brot,J,loaders_per_pass[,angles_temp] ...
With no arguments: the public best and one-at-a-time changes around it."""
import math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'data' / 'verifiers'))
from dfthcsos.scoreinfra.costs_prepare import QI, QR, SpinFreeData_V1  # noqa: E402

N, CHI = 76, 10
clog = lambda x: math.ceil(math.log2(x))


def terms(R, B, C, brot, J, loaders, angles_temp=82):
    m = SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=CHI, beta=brot)
    RC, b2 = R * C, clog(B) + CHI + 1
    kq = m.find_qroam_size_to_minimize_global_temp_ancilla(b2)   # the k of the qubit count
    kt = kq
    while B < 2 ** kt:
        kt -= 1                                                   # the k of the Toffoli count
    k_free = QR(RC * B, b2)[0]                                    # what QROAM would pick without the cap
    inner_qroam = RC * math.ceil((B + 1) / 2 ** kt) + 2 ** kt * b2
    inner_dag = QR(RC, B + 1)[1] + (B + 1) + N + b2
    inner_uniform = 8 * clog(B + 1)
    inner, outer, givens = m.inner_state_prep(), m.outer_state_prep(), m.givens_rotations()
    assert inner == inner_qroam + inner_dag + inner_uniform
    oq, iq = m.outer_state_prep_qubit_cost(), m.inner_state_prep_qubit_cost()
    temp = max(oq['temporary'], iq['temporary'], angles_temp)
    who = 'inner' if temp == iq['temporary'] else 'outer' if temp == oq['temporary'] else 'loaders'
    T = 2 * loaders + inner + outer + givens
    Q = oq['persistent'] + iq['persistent'] + J * brot + temp
    return dict(shape=f'({R},{B},{C})', brot=brot, J=J, A=N + R * B, RC=RC, b2=b2, k=kq, k_free=k_free,
                loaders2=2 * loaders, inner=inner, inner_qroam=inner_qroam, inner_dag=inner_dag, inner_unif=inner_uniform,
                outer=outer, givens=givens, T=T, outer_p=oq['persistent'], inner_p=iq['persistent'], words=J * brot,
                outer_t=oq['temporary'], inner_t=iq['temporary'], inner_t_qroam=iq['temporary_for_qroam'], temp=temp, who=who, Q=Q, TQ=T * Q)


def show(rows, base=None):
    cols = list(rows[0].keys())
    print('\t'.join(cols + (['TQ_vs_base'] if base else [])))
    for r in rows:
        print('\t'.join(str(r[c]) for c in cols) + (f"\t{r['TQ'] / base['TQ']:.4f}" if base else ''))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        show([terms(*map(int, a.split(','))) for a in sys.argv[1:]])
    else:
        base = terms(9, 127, 45, 7, 5, 3225)
        var = [base]
        for R, B, C, brot, J in [(8, 127, 45, 7, 5), (10, 127, 45, 7, 5), (9, 126, 45, 7, 5), (9, 128, 45, 7, 5), (9, 129, 45, 7, 5),
                                 (9, 111, 45, 7, 5), (9, 95, 45, 7, 5), (9, 64, 45, 7, 5), (9, 63, 45, 7, 5), (9, 127, 44, 7, 5),
                                 (9, 127, 46, 7, 5), (9, 127, 33, 7, 5), (9, 127, 45, 6, 5), (9, 127, 45, 8, 5), (9, 127, 45, 7, 4),
                                 (9, 127, 45, 7, 6), (9, 127, 45, 7, 3), (18, 63, 23, 7, 5), (24, 47, 17, 7, 5), (36, 31, 11, 6, 5)]:
            var.append(terms(R, B, C, brot, J, 3225))
        show(var, base)
