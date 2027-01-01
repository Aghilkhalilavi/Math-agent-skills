"""Finite exact cross-checks, run from project root:
python -m tests.extended_check (or PYTHONPATH=. python tests/extended_check.py)
"""
from math_agent import solve
from itertools import product,combinations
import sympy as sp

def main():
    ct=0
    for n in range(13):
        for k in range(n+1):
            r=solve({"kind":"nonadjacent_subsets","n":n,"k":k})
            oracle=sum(not any(i+1 in c for i in c) for c in combinations(range(n),k))
            assert r["answer"]==oracle,(n,k,r,oracle)
            ct+=1
    print(f"Counting cross-check: {ct}/{ct} small cases matched independent predicate.")
    ct=0
    u=sp.Symbol('u',real=True)
    for b,c,d in product(range(-2,3),repeat=3):
        r=solve({"kind":"radical_equation","b":b,"c":c,"d":d})
        # u=sqrt(x+b), u>=0; c*u^2-u+d-c*b=0.
        roots=sp.solveset(c*u*u-u+d-c*b,u,domain=sp.Interval(0,sp.oo))
        oracle=sp.FiniteSet(*[sp.simplify(v*v-b) for v in roots])
        assert r["status"]=="VERIFIED" and r["answer"]==str(oracle),(b,c,d,r,oracle)
        ct+=1
    print(f"Radical substitution cross-check: {ct}/{ct} coefficient triples match exact oracle.")

if __name__=="__main__":
    main()
