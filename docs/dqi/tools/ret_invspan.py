#!/usr/bin/env python3
"""Which element each inversion or division unit inverts: the span of the controls of the norm product
that opens it, on our draw (sig0 of the dqi lane), compared unit against unit, forward (convert) against
return (unconvert) and within the return. Lane dqi3, family C; paths are the dqi worktree's dumps."""
import sys, numpy as np, csv
import os; sys.path.insert(0, os.path.dirname(__file__))
from sigio import load_tof, vec, Span
T=load_tof('/home/jake/code/vqcc-dqi/runs/dqi/map/sig0')
K=np.array(T['k'],dtype=np.int64)
ONE=(1<<2048)-1
def span_of(k0,k1,which=('a','b')):
    i0=np.searchsorted(K,k0); i1=np.searchsorted(K,k1)
    sp=Span([ONE])
    for i in range(i0,i1):
        for f in which:
            v=vec(T[f][i])
            if v not in (0,ONE): sp.add(v)
    return sp
def same(s1,s2):
    return all(s2.has(v) for v in s1.rows.values()) and all(s1.has(v) for v in s2.rows.values())
rows=list(csv.DictReader(open('/home/jake/code/vqcc-dqi/runs/dqi/map/bursts_g3.tsv'),delimiter='\t'))
def burst_at(k):
    for r in rows:
        if int(r['k0'])==k: return int(r['k0']), int(r['k1'])+1
# inversion openers: the 42-burst at the start of each unit
units={'F asc1 INV168':96795808,'R pair1 J#1':108622945,'R pair1 J#2':108652306,
       'F asc2 INV168':96852637,'R pair2 J#1':108249791,'R pair2 J#2':108283967}
S={}
for name,k in units.items():
    a,b=burst_at(k); S[name]=span_of(a,b); print(name, a, b, 'operand rank', S[name].rank-1)
names=list(S)
for i in range(len(names)):
    for j in range(i+1,len(names)):
        if same(S[names[i]],S[names[j]]): print('SAME operand space:', names[i], '|', names[j])
print('---- all inversion openers')
from ret_align import units
from ret_cost import Tof
t=Tof('/home/jake/code/vqcc-dqi/runs/dqi/map/sig0')
def openers(a,b):
    out=[]
    for u in units(rows,t,a,b):
        if u[0] in ('J','INV168','D126','D140','N172','D98','RJ','N184'):
            a0,b0=burst_at(u[2]); out.append((u[0],u[2],span_of(a0,b0)))
    return out
F=openers(92999384,98470000); R=openers(104700000,113272474)
print(len(F),'forward openers;',len(R),'return openers')
for rn,rk,rs in R:
    m=[f'{fn}@{fk}' for fn,fk,fs in F if same(fs,rs)]
    print(f'R {rn:7s} {rk:>11d} rank {rs.rank-1:3d}  same as forward: {m}')
print('---- return Toeplitz-region openers among themselves')
Rt=[x for x in R if x[1]<105128909]
for i in range(len(Rt)):
    for j in range(i+1,len(Rt)):
        if same(Rt[i][2],Rt[j][2]): print('same:',Rt[i][0],Rt[i][1],'|',Rt[j][0],Rt[j][1])
        else:
            # partial overlap: dimension of intersection
            inter=sum(1 for v in Rt[i][2].rows.values() if Rt[j][2].has(v))
            if inter>1: print('overlap', inter-1, 'dims:',Rt[i][0],Rt[i][1],'|',Rt[j][0],Rt[j][1])
print('---- repeats within each direction (recursion ranges of dqi3)')
for label,X in (('forward',[x for x in F if 93718687<=x[1]<97521856]),('return',[x for x in R if 105128909<=x[1]<112857938])):
    for i in range(len(X)):
        for j in range(i+1,len(X)):
            if same(X[i][2],X[j][2]): print(label,'same:',X[i][0],X[i][1],'|',X[j][0],X[j][1])
