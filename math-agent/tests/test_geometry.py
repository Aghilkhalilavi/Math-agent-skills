import copy
import random
import unittest
from math_agent import solve, InputError, ROUTES, exact_certificate


def job(c,p=(0,0),kind='implicit_curve'):
    return {'kind':kind,'coefficients':c,'point':list(p)}

class GeometryTests(unittest.TestCase):
    def test_eleven_routes(self): self.assertEqual(len(ROUTES),11)
    def test_circle_tangent(self):
        r=solve(job([0,0,0,0,1,0,1,0,0,-1],(0,1)))
        self.assertEqual(r['answer'],{'classification':'REGULAR_ON_LEVEL','gradient':['0','2'],'value':'0','tangent':['-2','0']})
        self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_off_level(self):
        r=solve(job([0,0,0,0,1,0,1,0,0,-1]))
        self.assertEqual((r['status'],r['answer']['classification'],r['answer']['tangent']),('VERIFIED','OFF_LEVEL',None))
    def test_critical_smooth_and_cusp(self):
        for c in ([0,0,0,0,0,0,1,0,0,0],[1,0,0,0,0,0,-1,0,0,0],[0]*10):
            r=solve(job(c));self.assertEqual(r['status'],'UNRESOLVED');self.assertEqual(r['answer']['classification'],'CRITICAL_ON_LEVEL');self.assertIsNone(r['answer']['tangent']);self.assertEqual(r['route_policy']['stop'],'NEEDS_MATH_REVIEW');self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_graph_plane(self):
        r=solve(job([0,0,0,0,0,0,0,2,3,7],(2,-1),'graph_geometry'))['answer']
        self.assertEqual(r['height'],'8');self.assertEqual(r['metric'],[['5','6'],['6','10']]);self.assertEqual(r['gaussian_curvature'],'0')
    def test_graph_paraboloid(self):
        r=solve(job([0,0,0,0,1,0,1,0,0,0],kind='graph_geometry'))['answer'];self.assertEqual(r['gaussian_curvature'],'4')
    def test_graph_saddle_nonorigin(self):
        r=solve(job([0,0,0,0,1,0,-1,0,0,0],(1,1),'graph_geometry'))['answer'];self.assertEqual(r['gaussian_curvature'],'-4/81');self.assertEqual(r['metric'],[['5','-4'],['-4','5']])
    def test_graph_mixed_cubic(self):
        # f=x^2 y, at (2,3): grad=(12,4), Hess=((6,4),(4,0)); K=-16/161^2
        r=solve(job([0,1,0,0,0,0,0,0,0,0],(2,3),'graph_geometry'))['answer']
        self.assertEqual(r['height'],'12');self.assertEqual(r['hessian'],[['6','4'],['4','0']]);self.assertEqual(r['gaussian_curvature'],'-16/25921')
    def test_random_cubic_crosschecks(self):
        rng=random.Random(270)
        for _ in range(20):
            c=[rng.randint(-5,5) for i in range(10)];p=(rng.randint(-4,4),rng.randint(-4,4))
            for k in ('graph_geometry','implicit_curve'):
                r=solve(job(c,p,k));self.assertEqual(r['independent_certificate']['status'],'CERTIFICATE_VALID')
    def test_bad_input(self):
        valid=job([0]*10)
        for bad in [dict(valid,coefficients=[0]*9),dict(valid,point=[1]),dict(valid,point=[False,0]),dict(valid,coefficients=[1001]+[0]*9),dict(valid,point=['0',0]),dict(valid,evil='exec')]:
            with self.subTest(bad=bad), self.assertRaises(InputError):solve(bad)
    def test_tampered_answer_rejected(self):
        j=job([0,0,0,0,1,0,-1,0,0,0],kind='graph_geometry');a=copy.deepcopy(solve(j)['answer']);a['gaussian_curvature']='4'
        with self.assertRaises(ArithmeticError):exact_certificate(dict(j,answer=a))
