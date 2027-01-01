import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from verify_exact_certificate import verify

class GeometryCertificateTests(unittest.TestCase):
    def test_exact_rational_plane(self):
        j={'kind':'graph_geometry','coefficients':[0,0,0,0,0,0,0,'1/2',0,0],'point':[2,0],'answer':{'height':'1','gradient':['1/2','0'],'hessian':[['0','0'],['0','0']],'metric':[['5/4','0'],['0','1']],'gaussian_curvature':'0'}}
        self.assertEqual(verify(j)['status'],'CERTIFICATE_VALID'); j['answer']['metric'][0][0]='1';self.assertEqual(verify(j)['status'],'CERTIFICATE_INVALID')
    def test_false_regular_claim(self):
        j={'kind':'implicit_curve','coefficients':[0,0,0,0,0,0,1,0,0,0],'point':[0,0],'answer':{'value':'0','gradient':['0','0'],'classification':'REGULAR_ON_LEVEL','tangent':None}}
        self.assertEqual(verify(j)['status'],'CERTIFICATE_INVALID');j['answer']['classification']='CRITICAL_ON_LEVEL';self.assertEqual(verify(j)['status'],'CERTIFICATE_VALID')
    def test_false_tangent(self):
        j={'kind':'implicit_curve','coefficients':[0,0,0,0,0,0,0,1,0,0],'point':[0,0],'answer':{'value':'0','gradient':['1','0'],'classification':'REGULAR_ON_LEVEL','tangent':['1','0']}}
        self.assertEqual(verify(j)['status'],'CERTIFICATE_INVALID')
    def test_incomplete_bad_input(self):
        for c,p in [([0]*9,[0,0]),([0]*10,[True,0]),([0]*10,[0,0,0])]:
            with self.assertRaises(ValueError):verify({'kind':'implicit_curve','coefficients':c,'point':p,'answer':{}})
