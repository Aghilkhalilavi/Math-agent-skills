#!/usr/bin/env python3
"""Exact independent checks of the two linear algebra examples in the current brief.
This is a fixed example verifier, not a general theorem prover or LLM benchmark.
"""
import json
import sympy as sp

def verify():
    A = sp.Matrix([[1, 1], [0, 1]])
    l = sp.Symbol("lambda")
    expected = (l - 1)**2
    assert sp.expand(A.charpoly(l).as_expr() - expected) == 0
    null = (A - sp.eye(2)).nullspace()
    assert len(null) == 1 and null == [sp.Matrix([1, 0])]
    assert not A.is_diagonalizable()
    eps = sp.Rational(1, 10**6)
    B = sp.diag(1, eps)
    b = sp.Matrix([1, eps])
    x = B.inv()*b
    x_tilde = sp.Matrix([1, 0])
    residual = (B*x_tilde - b).norm(2)
    error = (x_tilde-x).norm(2)
    sigma = B.singular_values()
    condition = max(sigma)/min(sigma)
    assert x == sp.Matrix([1, 1])
    assert (residual, error, condition) == (eps, 1, 10**6)
    return {
        "scope": "Two fixed examples; exact symbolic checks only.",
        "sympy": sp.__version__,
        "jordan": {"status": "VERIFIED", "characteristic_polynomial": str(expected),
                   "eigenspace_dimension": len(null), "diagonalizable": False},
        "ill_conditioned": {"status": "VERIFIED", "residual_2": str(residual),
                            "forward_error_2": str(error), "condition_2": str(condition)}
    }

if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
