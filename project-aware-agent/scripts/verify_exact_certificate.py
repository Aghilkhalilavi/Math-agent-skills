#!/usr/bin/env python3
"""Bounded exact certificates. Only typed assertions; no code or natural-language proof execution."""
import argparse
import json
from fractions import Fraction
from pathlib import Path
import sys

MAX_BYTES = 16384

def fraction(v):
    if type(v) is int and abs(v) <= 10**12:
        return Fraction(v)
    if isinstance(v, str) and 1 <= len(v) <= 100:
        import re
        if re.fullmatch(r'-?[0-9]{1,48}(?:/[1-9][0-9]{0,47})?', v):
            return Fraction(v)
    raise ValueError('expected bounded integer or rational string (positive denominator)')

def seq(v, n=None, limit=13):
    if not isinstance(v, list) or not 1 <= len(v) <= limit or (n is not None and len(v) != n):
        raise ValueError('invalid vector size')
    return [fraction(x) for x in v]

def nonsingular(rows):
    a = [r[:] for r in rows]
    for i in range(len(a)):
        pivot = next((j for j in range(i,len(a)) if a[j][i]), None)
        if pivot is None: return False
        a[i],a[pivot] = a[pivot],a[i]
        for j in range(i+1,len(a)):
            q = a[j][i]/a[i][i]
            for k in range(i,len(a)): a[j][k] -= q*a[i][k]
    return True

# Independent evaluator; no SymPy import and no arbitrary expression strings.
POWERS=((3,0),(2,1),(1,2),(0,3),(2,0),(1,1),(0,2),(1,0),(0,1),(0,0))

def geometry_certificate(data):
    coefficients=seq(data['coefficients'],10,10)
    x,y=seq(data['point'],2,2)
    def d(dx,dy):
        result=Fraction()
        for c,(i,j) in zip(coefficients,POWERS):
            if i<dx or j<dy: continue
            for u in range(dx): c*=i-u
            for v in range(dy): c*=j-v
            result+=c*x**(i-dx)*y**(j-dy)
        return result
    z,gx,gy=d(0,0),d(1,0),d(0,1)
    ans=data['answer']
    if not isinstance(ans,dict): raise ValueError('geometry answer must be object')
    if data['kind']=='implicit_curve':
        if set(ans)!={'value','gradient','classification','tangent'}: raise ValueError('unexpected implicit answer fields')
        classification='OFF_LEVEL' if z else ('REGULAR_ON_LEVEL' if gx or gy else 'CRITICAL_ON_LEVEL')
        tangent_ok=(seq(ans['tangent'],2,2)==[-gy,gx] if classification=='REGULAR_ON_LEVEL' else ans['tangent'] is None)
        return fraction(ans['value'])==z and seq(ans['gradient'],2,2)==[gx,gy] and ans['classification']==classification and tangent_ok
    if set(ans)!={'height','gradient','hessian','metric','gaussian_curvature'}: raise ValueError('unexpected graph answer fields')
    def matrix(v):
        if not isinstance(v,list) or len(v)!=2: raise ValueError('expected 2 by 2 matrix')
        return [seq(row,2,2) for row in v]
    a,b,c=d(2,0),d(1,1),d(0,2)
    return (fraction(ans['height'])==z and seq(ans['gradient'],2,2)==[gx,gy]
        and matrix(ans['hessian'])==[[a,b],[b,c]] and matrix(ans['metric'])==[[1+gx*gx,gx*gy],[gx*gy,1+gy*gy]]
        and fraction(ans['gaussian_curvature'])==(a*c-b*b)/(1+gx*gx+gy*gy)**2)


def verify(data):
    if not isinstance(data, dict): raise ValueError('expected JSON object')
    kind = data.get('kind')
    if kind == 'rational_equality' and set(data) == {'kind','left','right'}:
        ok = fraction(data['left']) == fraction(data['right'])
        method = 'exact Fraction equality of the supplied two rational values'
    elif kind == 'linear_system' and set(data) == {'kind','matrix','rhs','solution'}:
        b=seq(data['rhs'],limit=6); n=len(b)
        if not isinstance(data['matrix'],list) or len(data['matrix'])!=n: raise ValueError('square matrix required')
        A=[seq(r,n,6) for r in data['matrix']]; x=seq(data['solution'],n,6)
        ok = nonsingular(A) and all(sum((u*v for u,v in zip(row,x)),Fraction())==v for row,v in zip(A,b))
        method = 'Fraction elimination proves invertibility; exact row products verify unique solution'
    elif kind == 'polynomial_integral' and set(data) == {'kind','polynomial','antiderivative'}:
        p=seq(data['polynomial'],limit=12); q=seq(data['antiderivative'],len(p)+1,13)
        ok = [q[i]*(len(q)-i-1) for i in range(len(q)-1)]==p
        method = 'coefficient-wise derivative; all coefficients in descending degree order'
    elif kind in ('implicit_curve','graph_geometry') and set(data)=={'kind','coefficients','point','answer'}:
        ok=geometry_certificate(data)
        method='independent Fraction monomial differentiation, level classification or graph metric and Gaussian curvature; critical gradient is inconclusive'
    else: raise ValueError('unsupported certificate or unexpected fields')
    return {'status':'CERTIFICATE_VALID' if ok else 'CERTIFICATE_INVALID','method':method,
            'scope':'Only the exact typed assertion supplied; no correspondence to an informal proof or source is established.'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input',type=Path); args=p.parse_args()
    try:
        with args.input.open('rb') as f: raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES: raise ValueError('oversized certificate')
        def unique(pairs):
            out={}
            for k,v in pairs:
                if k in out: raise ValueError('duplicate key')
                out[k]=v
            return out
        r=verify(json.loads(raw,object_pairs_hook=unique)); print(json.dumps(r)); return 0 if r['status']=='CERTIFICATE_VALID' else 2
    except (OSError,ValueError,TypeError,RecursionError) as e:
        print(json.dumps({'status':'INVALID_INPUT','error':str(e)})); return 1
if __name__=='__main__': sys.exit(main())
