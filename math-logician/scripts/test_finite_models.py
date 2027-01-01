"""Finite witness regressions; independent finite-set checks; no LLM benchmark."""
import copy
import itertools
import unittest
import judge as j
import finite_models as fm

v=lambda n:["var",n]
c=lambda n:["const",n]
p=lambda n,*ts:["pred",n,*ts]
q=lambda op,n,f:[op,n,f]
EQ=lambda a,b:["eq",a,b]
A=q("forall","x",q("exists","y",p("R",v("x"),v("y"))))
B=q("exists","y",q("forall","x",p("R",v("x"),v("y"))))
TASK={"premises":[A],"goal":B}

def model(task,n,table,assignment=None):
    return {"task_sha256":j.task_parse(task)[-1],"domain_size":n,
            "interpretation":table,"assignment":assignment or {}}

class FiniteModels(unittest.TestCase):
    def check_model(self,task,m):
        return j.assess(task,countermodel=m)["finite_model"]

    def test_quantifier_swap_identity(self):
        m=model(TASK,2,{"R":[True,False,False,True]})
        r=j.assess(TASK,countermodel=m)
        self.assertEqual(r["semantic"]["status"],"COUNTERMODEL")
        self.assertEqual(r["finite_model"]["premise_values"],[True])
        self.assertFalse(r["finite_model"]["goal_value"])

    def test_search_finds_quantifier_swap(self):
        r=j.assess(TASK,search_domain=2)["finite_model"]
        self.assertEqual(r["status"],"COUNTERMODEL")
        self.assertEqual(self.check_model(TASK,r["model"])["status"],"COUNTERMODEL")

    def test_no_countermodel_is_not_proof(self):
        task={"premises":[A],"goal":A}
        r=j.assess(task,search_domain=2)
        self.assertEqual(r["proof_status"],"NO_CERTIFICATE")
        self.assertEqual(r["semantic"]["status"],"NOT_DECIDED")
        self.assertEqual(r["finite_model"]["status"],"NOT_DECIDED")

    def test_failed_premise_not_countermodel(self):
        r=self.check_model(TASK,model(TASK,2,{"R":[False]*4}))
        self.assertEqual(r["status"],"NOT_A_COUNTERMODEL")
        self.assertEqual(r["premise_values"],[False])

    def test_true_goal_not_countermodel(self):
        r=self.check_model(TASK,model(TASK,2,{"R":[True]*4}))
        self.assertEqual(r["status"],"NOT_A_COUNTERMODEL")
        self.assertTrue(r["goal_value"])

    def test_bad_witness_digest(self):
        m=model(TASK,2,{"R":[True,False,False,True]})
        m["task_sha256"]="0"*64
        self.assertEqual(self.check_model(TASK,m)["status"],"MODEL_REJECTED")

    def test_domain_rejects_empty_bool_and_large(self):
        for n in (0,True,9):
            m=model(TASK,n,{"R":[]})
            self.assertEqual(self.check_model(TASK,m)["status"],"MODEL_REJECTED")

    def test_table_totality_and_type(self):
        for table in ({"R":[True]}, {"R":[0,1,1,0]}, {}, {"R":[True]*4,"S":[True]}):
            self.assertEqual(self.check_model(TASK,model(TASK,2,table))["status"],"MODEL_REJECTED")

    def test_free_var_assignment(self):
        t={"premises":[p("P",v("x"))],"goal":p("P",v("y"))}
        r=self.check_model(t,model(t,2,{"P":[True,False]},{"x":0,"y":1}))
        self.assertEqual(r["status"],"COUNTERMODEL")
        for a in ({},{"x":0,"y":2},{"x":True,"y":1},{"x":0,"y":1,"z":0}):
            self.assertEqual(self.check_model(t,model(t,2,{"P":[True,False]},a))["status"],"MODEL_REJECTED")

    def test_functions_constants_and_equality(self):
        t={"premises":[EQ(["fn","f",c("a")],c("b"))],
           "goal":EQ(c("a"),c("b"))}
        r=self.check_model(t,model(t,2,{"a":0,"b":1,"f":[1,0]}))
        self.assertEqual(r["status"],"COUNTERMODEL")
        self.assertEqual(self.check_model(t,model(t,2,{"a":0,"b":1,"f":[1,2]}))["status"],"MODEL_REJECTED")

    def test_distinct_constants_may_denote_same_element(self):
        t={"premises":[],"goal":EQ(c("a"),c("b"))}
        r=self.check_model(t,model(t,1,{"a":0,"b":0}))
        self.assertTrue(r["goal_value"])

    def test_nested_binder_shadowing(self):
        t={"premises":[p("P",v("x"))],"goal":q("forall","x",p("P",v("x")))}
        r=self.check_model(t,model(t,2,{"P":[True,False]},{"x":0}))
        self.assertEqual(r["status"],"COUNTERMODEL")

    def test_noncommuting_argument_order(self):
        t={"premises":[p("R",c("a"),c("b"))],"goal":p("R",c("b"),c("a"))}
        self.assertEqual(self.check_model(t,model(t,2,{"a":0,"b":1,"R":[False,True,False,False]}))["status"],"COUNTERMODEL")

    def test_exhaustive_independent_two_element_relations(self):
        for bits in itertools.product((False,True),repeat=4):
            rel={(x,y) for x in range(2) for y in range(2) if bits[2*x+y]}
            expected=(all(any((x,y) in rel for y in range(2)) for x in range(2)),
                      any(all((x,y) in rel for x in range(2)) for y in range(2)))
            r=self.check_model(TASK,model(TASK,2,{"R":list(bits)}))
            self.assertEqual((r["premise_values"][0],r["goal_value"]),expected)

    def test_search_count_cap(self):
        # 13 zero-ary atoms give a search with no refutation.
        fs=[p(f"P{i}") for i in range(13)]
        t={"premises":fs,"goal":fs[0]}
        r=j.assess(t,search_domain=3)["finite_model"]
        self.assertEqual(r["status"],"NOT_DECIDED")
        self.assertEqual(r["models_tested"],fm.MAX_MODELS)

    def test_search_table_cap(self):
        t={"premises":[],"goal":q("forall","x",p("R",*[v("x")]*8))}
        # A supplied oversized table is rejected before use.
        self.assertEqual(self.check_model(t,model(t,8,{"R":[]}))["status"],"MODEL_REJECTED")

    def test_proof_and_witness_independent(self):
        r=j.assess(TASK,{"task_sha256":j.task_parse(TASK)[-1],"proof":{"rule":"premise","formula":B,"children":[]}},
                   countermodel=model(TASK,2,{"R":[True,False,False,True]}))
        self.assertEqual(r["proof_status"],"PROOF_REJECTED")
        self.assertEqual(r["semantic"]["status"],"COUNTERMODEL")

    def test_step_budget(self):
        old=fm.MAX_EVAL_STEPS
        try:
            fm.MAX_EVAL_STEPS=1
            r=self.check_model(TASK,model(TASK,2,{"R":[True,False,False,True]}))
            self.assertEqual(r["status"],"NOT_DECIDED")
        finally: fm.MAX_EVAL_STEPS=old

if __name__=="__main__": unittest.main()
