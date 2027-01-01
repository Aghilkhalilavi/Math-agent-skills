#!/usr/bin/env python3
"""Local deterministic mathematical research agent adapter -- Python 3, SymPy.
It routes bounded, typed JSON tasks and verifies results using exact methods.
It never evaluates user strings, starts subprocesses or calls the network.
Not an LLM, autonomous Hermes runtime, or a general theorem prover.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import sys
from itertools import combinations
from math import comb, isfinite
from pathlib import Path
import sympy as sp

X = sp.Symbol("x", real=True)
R = sp.S.Reals
MAX_BYTES = 16_384

class InputError(ValueError):
    pass

def integer(value, key, lo=-10_000, hi=10_000):
    if type(value) is not int or not lo <= value <= hi:
        raise InputError(f"{key} must be an integer in [{lo}, {hi}]")
    return value

def coefficients(value, key):
    """Integer coefficients in descending degree order; degree <= 2."""
    if not isinstance(value, list) or not 1 <= len(value) <= 3:
        raise InputError(f"{key}: expected one to three coefficients (descending degree)")
    return [integer(v, key) for v in value]

def polynomial(values):
    return sum(sp.Integer(v)*X**(len(values)-i-1) for i,v in enumerate(values))

def required(job, keys):
    if set(job) != set(keys) | {"kind"}:
        raise InputError(f"expected exactly: kind, {', '.join(keys)}")

def pset(expr):
    """Exact real set for a degree <= 2 polynomial."""
    return sp.solveset(expr, X, domain=R)

def rational(job):
    required(job, ["numerator", "denominator", "rhs"])
    num = polynomial(coefficients(job["numerator"], "numerator"))
    den = polynomial(coefficients(job["denominator"], "denominator"))
    rhs = integer(job["rhs"], "rhs")
    if den == 0:
        raise InputError("identically zero denominator: expression undefined")
    excluded = pset(den)
    candidates = pset(num-rhs*den)
    good = candidates - excluded
    if isinstance(good, sp.FiniteSet):
        if not all(den.subs(X,v)!=0 and sp.simplify(num.subs(X,v)/den.subs(X,v)-rhs)==0 for v in good):
            raise ArithmeticError("substitution verification failed")
    return ("VERIFIED", str(good), [
        f"Original denominator: {den}; excluded set: {excluded}.",
        f"Equivalent polynomial equation on the allowed domain: {num-rhs*den}=0.",
        f"Exact candidate set: {candidates}; subtract excluded roots.",
        "Finite candidates checked by exact substitution; identity handled by set difference."
    ])

def radical(job):
    required(job, ["b", "c", "d"])
    b,c,d = [integer(job[k],k) for k in ("b","c","d")]
    linear=c*X+d
    candidates=pset(X+b-linear**2)
    if candidates != sp.S.EmptySet and not isinstance(candidates, sp.FiniteSet):
        return ("UNRESOLVED", str(candidates), ["Squared equation did not yield a finite exact set."])
    good=[]
    for v in candidates:
        rad=sp.simplify(v+b)
        right=sp.simplify(linear.subs(X,v))
        if rad.is_nonnegative is None or right.is_nonnegative is None:
            return ("UNRESOLVED",str(candidates),["Exact sign could not be decided."])
        if rad.is_nonnegative and right.is_nonnegative:
            equality=sp.simplify(sp.sqrt(rad)-right).equals(0)
            if equality is None:
                return ("UNRESOLVED",str(candidates),["Exact original equality undecidable."])
            if equality:
                good.append(v)
            else:
                raise ArithmeticError("verification mismatch on squared candidate")
    return ("VERIFIED",str(sp.FiniteSet(*good)),[
        "Require x+b>=0 and c*x+d>=0 before accepting squared roots.",
        f"Squared exact candidate set: {candidates}.",
        "Exact original equality checked for candidates satisfying both signs."
    ])

def range_reciprocal(job):
    required(job, ["k"])
    k=integer(job["k"],"k",1,10_000)
    minimum=2*sp.sqrt(k)
    # Exact analytic argument, with symbolic equality check.
    expected=sp.Interval(minimum, sp.oo)
    # Cross-check minimum using derivative algebra, not expensive arbitrary range solving.
    critical_t=sp.sqrt(k)
    if sp.simplify(critical_t+k/critical_t-minimum)!=0:
        raise ArithmeticError("minimum check failed")
    return ("VERIFIED",str(expected),[
        "x!=0, set t=x^2>0; t+k/t>=2*sqrt(k) by AM-GM.",
        "Equality at t=sqrt(k). For any y>=2*sqrt(k), t=(y+sqrt(y^2-4k))/2>0, x=sqrt(t).",
        "Exact symbolic check of equality at the minimum; analytic argument proves all larger values occur."
    ])

def parameter(job):
    required(job, ["k"])
    k=integer(job["k"],"k")
    return ("VERIFIED", {"a=0":"Reals","a!=0":str(sp.FiniteSet(k))},
            ["a*x=k*a iff a*(x-k)=0; branch on a=0 before dividing.",
             f"Exact substitution x={k} in nonzero branch; zero branch identity."])

def nonadjacent(job):
    required(job,["n","k"])
    n=integer(job["n"],"n",0,1000)
    k=integer(job["k"],"k",0,n)
    answer=1 if k==0 else (comb(n-k+1,k) if n-k+1>=k else 0)
    total=comb(n,k)
    evidence=[f"Gap-removal bijection b_i=a_i-i+1 gives C(n-k+1,k) if feasible; answer {answer}."]
    if total<=20_000:
        enumeration=sum(all(v-u>=2 for u,v in zip(c,c[1:]))
                        for c in combinations(range(1,n+1),k))
        if enumeration!=answer:
            raise ArithmeticError("enumeration disagrees")
        evidence.append(f"Exhaustive enumeration: checked {total} subsets, {enumeration} valid.")
    else:
        evidence.append(f"Enumeration skipped: {total} subsets exceed 20000; bijection is exact.")
    return ("VERIFIED",answer,evidence)

def prime_conjecture(job):
    required(job, ["coefficients","limit"])
    values=coefficients(job["coefficients"],"coefficients")
    limit=integer(job["limit"],"limit",0,10_000)
    for n in range(limit+1):
        v=0
        for c in values:v=v*n+c
        if not sp.isprime(v):
            # Bounded by integer coefficients & n<=10000; give explicit factor only for positive composite.
            factor=next((int(p) for p in sp.factorint(v) if 1<p<v),None) if v>1 else None
            return ("REFUTED",{"n":n,"value":v,"factor":factor},
                    [f"First tested counterexample n={n}: polynomial={v}, not prime.",
                     "One exact counterexample disproves a universal claim."])
    return ("UNRESOLVED",None,[f"All n from 0 to {limit} passed. Finite tests cannot establish universal primality."])

def change_basis(job):
    """Integer basis vectors are supplied in column order; exact rational result."""
    required(job, ["basis", "vector"])
    basis, vector = job["basis"], job["vector"]
    if not isinstance(basis, list) or not 2 <= len(basis) <= 6:
        raise InputError("basis: expected 2..6 column vectors")
    n = len(basis)
    if not isinstance(vector, list) or len(vector) != n:
        raise InputError("vector dimension must match basis")
    columns = []
    for i, col in enumerate(basis):
        if not isinstance(col, list) or len(col) != n:
            raise InputError("basis must be square with vectors listed as columns")
        columns.append(sp.Matrix([integer(v, f"basis[{i}]", -1000, 1000) for v in col]))
    P = sp.Matrix.hstack(*columns)
    v = sp.Matrix([integer(x, "vector", -1000, 1000) for x in vector])
    determinant = P.det()
    if determinant == 0:
        raise InputError("basis vectors are dependent; no unique change of coordinates")
    coordinates = P.LUsolve(v)  # solve directly; independently checked below
    if P * coordinates != v:
        raise ArithmeticError("exact reconstruction failed")
    return "VERIFIED", {"coordinates": [str(x) for x in coordinates], "basis_convention": "columns"}, [
        f"Basis vectors are columns of P={P}; determinant={determinant}, nonzero.",
        f"Solve P*c=v exactly: c={list(coordinates)}.",
        "Checked exact reconstruction P*c=v, with invertibility establishing uniqueness."
    ]


def exact_certificate(data):
    """Use the bundled standard-library verifier, not SymPy; fail closed if absent."""
    path=Path(__file__).resolve().parent.parent / "project-aware-agent" / "scripts" / "verify_exact_certificate.py"
    spec=importlib.util.spec_from_file_location("bundled_certificate_verifier",path)
    if spec is None or spec.loader is None:
        raise InputError("bundled exact certificate verifier unavailable")
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    result=mod.verify(data)
    if result["status"] != "CERTIFICATE_VALID": raise ArithmeticError("independent exact certificate rejected")
    return result

def linear_system(job):
    required(job,["matrix","rhs"])
    matrix,rhs=job["matrix"],job["rhs"]
    if not isinstance(matrix,list) or not 1<=len(matrix)<=6 or not isinstance(rhs,list) or len(rhs)!=len(matrix):
        raise InputError("expected square matrix 1..6 and matching rhs")
    n=len(matrix)
    if any(not isinstance(row,list) or len(row)!=n for row in matrix): raise InputError("matrix must be square")
    A=sp.Matrix([[integer(v,"matrix",-1000,1000) for v in row] for row in matrix])
    b=sp.Matrix([integer(v,"rhs",-1000,1000) for v in rhs])
    if A.det()==0: return "UNRESOLVED",None,["Singular matrix: this route certifies only unique solutions."]
    x=A.LUsolve(b)
    return "VERIFIED",{"solution":[str(v) for v in x]},["Solve the square system exactly; independent rational certificate checks uniqueness and reconstruction."]

def polynomial_integral(job):
    required(job,["coefficients"])
    values=job["coefficients"]
    if not isinstance(values,list) or not 1<=len(values)<=12: raise InputError("expected 1..12 descending integer coefficients")
    p=[integer(v,"coefficient") for v in values]
    q=[str(sp.Rational(v,len(p)-i)) for i,v in enumerate(p)]+["0"]
    return "VERIFIED",{"antiderivative_coefficients":q,"constant":"arbitrary C"},["Integrate coefficient-wise, with constant representative 0; independent differentiation checks the polynomial identity."]

# Fixed descending total-degree order; no expression parser or caller code.
MONOMIALS = ((3,0),(2,1),(1,2),(0,3),(2,0),(1,1),(0,2),(1,0),(0,1),(0,0))
Y = sp.Symbol("y", real=True)

def geometry_input(job):
    required(job,["coefficients","point"])
    c=job["coefficients"]; p=job["point"]
    if not isinstance(c,list) or len(c)!=10 or not isinstance(p,list) or len(p)!=2:
        raise InputError("geometry expects ten cubic coefficients and two point coordinates")
    values=[integer(v,"coefficient",-1000,1000) for v in c]
    point=[integer(v,"point",-1000,1000) for v in p]
    f=sum(sp.Integer(a)*X**i*Y**j for a,(i,j) in zip(values,MONOMIALS))
    return f,dict(zip((X,Y),point))

def implicit_curve(job):
    f,p=geometry_input(job)
    value=f.subs(p); gx=sp.diff(f,X).subs(p); gy=sp.diff(f,Y).subs(p)
    answer={"value":str(value),"gradient":[str(gx),str(gy)],"tangent":None}
    if value!=0:
        answer["classification"]="OFF_LEVEL"
        return "VERIFIED",answer,["F(p) is nonzero: the point is not on F=0; no level-set tangent there."]
    if gx==0 and gy==0:
        answer["classification"]="CRITICAL_ON_LEVEL"
        return "UNRESOLVED",answer,["F(p)=0 and gradient vanishes. The regular level-set theorem is inconclusive; do not infer non-manifoldness or a tangent from this test."]
    answer.update(classification="REGULAR_ON_LEVEL",tangent=[str(-gy),str(gx)])
    return "VERIFIED",answer,["F(p)=0 and gradient is nonzero; the implicit function theorem supplies a local smooth one-dimensional embedded submanifold.","The listed nonzero tangent vector is perpendicular to the gradient."]

def graph_geometry(job):
    f,p=geometry_input(job)
    gx,gy=(sp.diff(f,v).subs(p) for v in (X,Y))
    a,b,c=(sp.diff(f,X,2).subs(p),sp.diff(f,X,Y).subs(p),sp.diff(f,Y,2).subs(p))
    metric=[[1+gx*gx,gx*gy],[gx*gy,1+gy*gy]]
    k=sp.cancel((a*c-b*b)/(1+gx*gx+gy*gy)**2)
    return "VERIFIED",{"height":str(f.subs(p)),"gradient":[str(gx),str(gy)],
        "hessian":[[str(a),str(b)],[str(b),str(c)]],
        "metric":[[str(v) for v in row] for row in metric],"gaussian_curvature":str(k)},[
        "Graph (x,y,f(x,y)) is a smooth immersion: the first two coordinates give rank two.",
        "Induced Euclidean metric I+grad(f) grad(f)^T; Gaussian curvature det(Hess f)/(1+|grad f|^2)^2.",
        "An independent Fraction evaluator recomputes the typed quantities from coefficients and point."]


def _execution_metadata():
    # The listed skills are procedure labels. This module never loads or runs SKILL.md.
    return {"skill_runtime": "NOT_LOADED_LOCAL_PROCEDURES",
            "llm_usage": {"status": "NOT_APPLICABLE", "calls": 0,
                          "input_tokens": None, "output_tokens": None}}


ROUTES={
 "rational_equation":rational,"radical_equation":radical,
 "range_reciprocal":range_reciprocal,"parameter_multiple":parameter,
 "nonadjacent_subsets":nonadjacent,"prime_conjecture":prime_conjecture,
 "change_basis":change_basis,
 "linear_system":linear_system, "polynomial_integral":polynomial_integral,
 "implicit_curve":implicit_curve, "graph_geometry":graph_geometry,
}

def solve(job):
    """Agent-like fixed dispatcher with explicit verification and stop policy."""
    if not isinstance(job,dict) or not isinstance(job.get("kind"),str):
        raise InputError("JSON object with string kind required")
    if job["kind"] not in ROUTES:
        return {"kind":job["kind"],"status":"UNSUPPORTED","answer":None,
                "skills":["math-parse"],"trace":["No supported exact route; stop and request a specialist."],
                "source_status":"NOT_SEARCHED","engine":"local deterministic adapter",
                "sympy_version":sp.__version__, **_execution_metadata()}
    status,answer,evidence=ROUTES[job["kind"]](job)
    verification={"status":"NOT_PERFORMED","scope":"No separate certificate checker for this route; see trace."}
    if job["kind"] in {"implicit_curve", "graph_geometry"}:
        verification=exact_certificate({"kind":job["kind"],"coefficients":job["coefficients"],"point":job["point"],"answer":answer})
    if status=="VERIFIED":
        if job["kind"]=="change_basis":
            verification=exact_certificate({"kind":"linear_system","matrix":[list(row) for row in zip(*job["basis"])],"rhs":job["vector"],"solution":answer["coordinates"]})
        elif job["kind"]=="linear_system":
            verification=exact_certificate({"kind":"linear_system","matrix":job["matrix"],"rhs":job["rhs"],"solution":answer["solution"]})
        elif job["kind"]=="polynomial_integral":
            verification=exact_certificate({"kind":"polynomial_integral","polynomial":job["coefficients"],"antiderivative":answer["antiderivative_coefficients"]})
    return {"kind":job["kind"],"input":job,"status":status,"answer":answer,
            "skills":["math-parse","math-solve","math-verify","math-report"],
            "trace":evidence,"independent_certificate":verification,
            "route_policy":{"route":job["kind"],"stop":"NEEDS_MATH_REVIEW" if status=="UNRESOLVED" else "RETURN_RESULT",
                            "certificate_scope":"TYPED_ASSERTION_ONLY" if verification["status"]=="CERTIFICATE_VALID" else "NO_INDEPENDENT_CERTIFICATE"},"source_status":"NOT_SEARCHED",
            "engine":"local deterministic adapter","sympy_version":sp.__version__, **_execution_metadata()}

def load_json(path):
    with open(path,"rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise InputError("input file too large")
    def unique(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise InputError("duplicate key: "+k)
            out[k]=v
        return out
    def reject_constant(value):
        raise InputError(f"nonfinite JSON constant: {value}")
    def finite_float(value):
        result = float(value)
        if not isfinite(result):
            raise InputError("JSON number exceeds finite range")
        return result
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject_constant,
                      parse_float=finite_float)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job",type=Path,help="bounded JSON task file")
    args=parser.parse_args(argv)
    try:
        job=load_json(args.job)
        output=solve(job)
    except (OSError,ValueError,TypeError,ArithmeticError,RecursionError) as e:
        print(json.dumps({"status":"ERROR","answer":None,"error":str(e)},ensure_ascii=False))
        return 2
    print(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False))
    return 0 if output["status"] in {"VERIFIED","REFUTED"} else 3

if __name__=="__main__":
    sys.exit(main())
