#!/usr/bin/env python3
"""Seven selected deterministic unit cases; NOT an LLM/Hermes benchmark.
Run: python math-evaluation.py > evaluation-results.json
Python 3 + SymPy 1.14.0. No external calls. Reference results independently
derived in the accompanying guide. Deliberately brittle baseline; guarded
procedures are tailored to declared task types, not learned by a model.
"""
import json
from itertools import combinations
from math import comb
import sympy as sp
from sympy.calculus.util import function_range
x, a = sp.symbols("x a", real=True)
R = sp.S.Reals
cases = []
def add(id, description, baseline, guarded, reference, check):
    cases.append(dict(id=id, description=description, baseline=str(baseline),
        guarded=str(guarded), reference=str(reference),
        baseline_pass=bool(baseline == reference), guarded_pass=bool(guarded == reference),
        verification=check))

# 01. Multiplying by denominator and ignoring original domain.
cand = sp.solveset(x*x - 1 - 2*(x-1), x, R)
good = sp.FiniteSet(*[v for v in cand if v != 1 and
                     (v*v-1)/(v-1) == 2])
add("01", "(x^2-1)/(x-1)=2", cand, good, sp.S.EmptySet,
    "Candidate roots complete after multiplication on x != 1; reject x=1.")

# 02. Squaring introduces extraneous solutions.
cand = sp.solveset(x+1-(x-1)**2, x, R)
good = sp.FiniteSet(*[v for v in cand if v >= 1 and sp.sqrt(v+1)==v-1])
add("02", "sqrt(x+1)=x-1", cand, good, sp.FiniteSet(3),
    "Original real domain & sign x>=1; substitute each squared root.")

# 03. Correct simple guess; exact symbolic range provides a check.
expr=x*x + 1/(x*x)
good=function_range(expr,x,sp.Union(sp.Interval.open(-sp.oo,0),
                                     sp.Interval.open(0,sp.oo)))
add("03", "range x^2+x^(-2), x!=0", sp.Interval(2,sp.oo), good,
    sp.Interval(2,sp.oo), "Exact SymPy range; proof via AM-GM and t quadratic in guide.")

# 04. Dividing by a without checking a=0.
cand={"a=0":str(sp.FiniteSet(1)), "a!=0":str(sp.FiniteSet(1))}
good={"a=0":str(sp.solveset((a*x-a).subs(a,0),x,R)),
      "a!=0":str(sp.solveset(x-1,x,R))}
ref={"a=0":str(R),"a!=0":str(sp.FiniteSet(1))}
add("04", "a*x=a for real a", cand, good, ref, "Split a=0 and a!=0; divide only latter.")

# 05. Counting all subsets ignores adjacency; exhaustive exact enumeration.
full=range(1,13)
pairs=[c for c in combinations(full,5) if all(v-u>=2 for u,v in zip(c,c[1:]))]
add("05", "5-subsets of 1..12 with no adjacent values", comb(12,5),
    len(pairs), comb(12-5+1,5), "Enumerate all 792 subsets; bijection b_i=a_i-i+1.")

# 06. Finite tests cannot establish universal primality.
assert all(sp.isprime(n*n+n+41) for n in range(40))
bad=next((n for n in range(41) if not sp.isprime(n*n+n+41)),None)
good=("counterexample",bad,int((bad*bad+bad+41)//41)) if bad is not None else ("unresolved",)
add("06", "n^2+n+41 prime for every nonnegative integer n",
    ("true from n=0..39",),good,("counterexample",40,41),
    "n=40 -> 1681=41^2; one counterexample refutes universal claim.")

# 07. Easy control with no gain.
cand=sp.solveset(3*x-7-11,x,R)
good=sp.FiniteSet(*[v for v in cand if 3*v-7==11])
add("07", "3*x-7=11 over R",cand,good,sp.FiniteSet(6),"Exact solve and substitution.")

results={"experiment_type":"selected deterministic unit diagnostic; no LLM, no Hermes, no Lean",
         "sympy_version":sp.__version__, "n":len(cases), "cases":cases,
         "baseline_pass":sum(c["baseline_pass"] for c in cases),
         "guarded_pass":sum(c["guarded_pass"] for c in cases),
         "warning":"Deliberately brittle baseline and case-aware guards; no population inference, no skill causal effect."}
assert results["guarded_pass"] == len(cases)
print(json.dumps(results,indent=2,sort_keys=True))
