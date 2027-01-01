import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from verify_exact_certificate import verify
class ExactCertificateTests(unittest.TestCase):
    def test_false_closed_equality(self):
        self.assertEqual(verify({'kind':'rational_equality','left':4,'right':5})['status'],'CERTIFICATE_INVALID')
    def test_rational(self):
        self.assertEqual(verify({'kind':'rational_equality','left':'2/4','right':'1/2'})['status'],'CERTIFICATE_VALID')
    def test_linear(self):
        v={'kind':'linear_system','matrix':[[2,1],[1,-1]],'rhs':[4,1],'solution':['5/3','2/3']}
        self.assertEqual(verify(v)['status'],'CERTIFICATE_VALID'); v['solution']=['1','2']; self.assertEqual(verify(v)['status'],'CERTIFICATE_INVALID')
    def test_singular(self):
        self.assertEqual(verify({'kind':'linear_system','matrix':[[1,1],[2,2]],'rhs':[2,4],'solution':[1,1]})['status'],'CERTIFICATE_INVALID')
    def test_integral(self):
        v={'kind':'polynomial_integral','polynomial':[3,0,2],'antiderivative':[1,0,2,7]}
        self.assertEqual(verify(v)['status'],'CERTIFICATE_VALID'); v['antiderivative'][0]=2; self.assertEqual(verify(v)['status'],'CERTIFICATE_INVALID')
    def test_untyped_rejected(self):
        with self.assertRaises(ValueError): verify({'kind':'rational_equality','left':'2+2','right':4})
