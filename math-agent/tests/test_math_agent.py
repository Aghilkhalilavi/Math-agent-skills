import json
import tempfile
import unittest
from pathlib import Path
import sympy as sp
from math_agent import solve, InputError, load_json

class MathAgentTests(unittest.TestCase):
    def assertResult(self,job,status,answer):
        r=solve(job)
        self.assertEqual((r["status"],r["answer"]),(status,answer))
        self.assertEqual(r["source_status"],"NOT_SEARCHED")

    def test_rational_hole(self):
        self.assertResult({"kind":"rational_equation","numerator":[1,0,-1],"denominator":[1,-1],"rhs":2},"VERIFIED","EmptySet")
    def test_rational_identity(self):
        self.assertResult({"kind":"rational_equation","numerator":[1,-1],"denominator":[1,-1],"rhs":1},"VERIFIED",str(sp.S.Reals-sp.FiniteSet(1)))
    def test_rational_linear(self):
        self.assertResult({"kind":"rational_equation","numerator":[3,-7],"denominator":[1],"rhs":11},"VERIFIED","{6}")
    def test_rational_no_roots(self):
        self.assertResult({"kind":"rational_equation","numerator":[1,0,1],"denominator":[1],"rhs":0},"VERIFIED","EmptySet")
    def test_rational_zero_denominator(self):
        with self.assertRaises(InputError):solve({"kind":"rational_equation","numerator":[1],"denominator":[0],"rhs":2})
    def test_radical_extra(self):
        self.assertResult({"kind":"radical_equation","b":1,"c":1,"d":-1},"VERIFIED","{3}")
    def test_radical_negative_rhs(self):
        self.assertResult({"kind":"radical_equation","b":0,"c":0,"d":-1},"VERIFIED","EmptySet")
    def test_radical_constant(self):
        self.assertResult({"kind":"radical_equation","b":1,"c":0,"d":2},"VERIFIED","{3}")
    def test_radical_empty(self):
        self.assertResult({"kind":"radical_equation","b":-2,"c":1,"d":0},"VERIFIED","EmptySet")
    def test_range(self):
        self.assertResult({"kind":"range_reciprocal","k":1},"VERIFIED","Interval(2, oo)")
    def test_range_non_square(self):
        self.assertResult({"kind":"range_reciprocal","k":2},"VERIFIED","Interval(2*sqrt(2), oo)")
    def test_parameter(self):
        self.assertResult({"kind":"parameter_multiple","k":1},"VERIFIED",{"a=0":"Reals","a!=0":"{1}"})
    def test_counting(self):
        self.assertResult({"kind":"nonadjacent_subsets","n":12,"k":5},"VERIFIED",56)
    def test_empty_subset(self):
        self.assertResult({"kind":"nonadjacent_subsets","n":0,"k":0},"VERIFIED",1)
    def test_impossible_count(self):
        self.assertResult({"kind":"nonadjacent_subsets","n":4,"k":3},"VERIFIED",0)
    def test_counting_large_bound(self):
        self.assertResult({"kind":"nonadjacent_subsets","n":1000,"k":500},"VERIFIED",501)
    def test_counterexample(self):
        self.assertResult({"kind":"prime_conjecture","coefficients":[1,1,41],"limit":40},"REFUTED",{"n":40,"value":1681,"factor":41})
    def test_no_counterexample_is_unresolved(self):
        self.assertResult({"kind":"prime_conjecture","coefficients":[1,1,41],"limit":39},"UNRESOLVED",None)
    def test_negative_not_prime(self):
        self.assertResult({"kind":"prime_conjecture","coefficients":[-3],"limit":3},"REFUTED",{"n":0,"value":-3,"factor":None})
    def test_unknown_not_guessed(self):
        self.assertResult({"kind":"riemann_hypothesis"},"UNSUPPORTED",None)
    def test_no_code_strings(self):
        with self.assertRaises(InputError):solve({"kind":"rational_equation","numerator":["__import__('os')"],"denominator":[1],"rhs":0})
    def test_bool_rejected(self):
        with self.assertRaises(InputError):solve({"kind":"parameter_multiple","k":True})
    def test_unknown_parameter_rejected(self):
        with self.assertRaises(InputError):solve({"kind":"range_reciprocal","k":1,"extra":42})
    def test_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"job.json";p.write_text('{"kind":"range_reciprocal","k":1,"k":2}')
            with self.assertRaises(InputError):load_json(p)
    def test_basis_teaching_example(self):
        r=solve({"kind":"change_basis","basis":[[1,1],[1,-1]],"vector":[4,2]})
        self.assertEqual(r["answer"]["coordinates"],["3","1"])
        self.assertEqual(r["status"],"VERIFIED")
        self.assertEqual(r["skill_runtime"],"NOT_LOADED_LOCAL_PROCEDURES")
        self.assertIsNone(r["llm_usage"]["input_tokens"])
    def test_nonsymmetric_basis_direction(self):
        r=solve({"kind":"change_basis","basis":[[1,0],[2,1]],"vector":[7,3]})
        self.assertEqual(r["answer"]["coordinates"],["1","3"])
    def test_rational_and_negative_coordinates(self):
        r=solve({"kind":"change_basis","basis":[[2,0],[0,2]],"vector":[1,-3]})
        self.assertEqual(r["answer"]["coordinates"],["1/2","-3/2"])
    def test_singular_basis_rejected(self):
        with self.assertRaises(InputError):
            solve({"kind":"change_basis","basis":[[1,1],[2,2]],"vector":[4,2]})
    def test_mismatched_basis_dimension(self):
        with self.assertRaises(InputError):
            solve({"kind":"change_basis","basis":[[1,0],[0]],"vector":[1,2]})
    def test_invalid_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"job.json"
            for value in ("NaN","Infinity","-Infinity","1e999"):
                p.write_text('{"kind":"unknown","x":'+value+'}')
                with self.subTest(value=value), self.assertRaises(InputError):
                    load_json(p)
    def test_unsupported_runtime_not_fabricated(self):
        r=solve({"kind":"open_conjecture"})
        self.assertEqual(r["status"],"UNSUPPORTED")
        self.assertEqual(r["llm_usage"]["calls"],0)
        self.assertEqual(r["skill_runtime"],"NOT_LOADED_LOCAL_PROCEDURES")
    def test_oversize(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"job.json";p.write_bytes(b" "*16385)
            with self.assertRaises(InputError):load_json(p)

if __name__=="__main__":
    unittest.main()

class IndependentCertificateTests(unittest.TestCase):
    def test_integral(self):
        r=solve({'kind':'polynomial_integral','coefficients':[3,0,2]}); self.assertEqual(r['answer']['antiderivative_coefficients'],['1','0','2','0']); self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_linear(self):
        r=solve({'kind':'linear_system','matrix':[[2,1],[1,-1]],'rhs':[4,1]}); self.assertEqual(r['answer']['solution'],['5/3','2/3']); self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_singular_linear(self):
        self.assertEqual(solve({'kind':'linear_system','matrix':[[2,1],[4,2]],'rhs':[4,8]})['status'],'UNRESOLVED')
    def test_basis_independent(self):
        r=solve({'kind':'change_basis','basis':[[1,1],[1,-1]],'vector':[4,2]}); self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_route_without_checker_is_explicit(self):
        r=solve({'kind':'range_reciprocal','k':1}); self.assertEqual(r['independent_certificate']['status'],'NOT_PERFORMED')
    def test_integral_limit(self):
        with self.assertRaises(InputError): solve({'kind':'polynomial_integral','coefficients':[1]*13})
