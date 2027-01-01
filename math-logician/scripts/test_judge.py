"""Reproducible tests: positive derivations, malicious/invalid inputs and semantics."""
import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path
import judge as j

P, Q, R = ["pred","P"], ["pred","Q"], ["pred","R"]
FALSE = ["false"]
v = lambda x: ["var", x]
c = lambda a: ["const", a]
pred = lambda name, *terms: ["pred", name, *terms]
imp = lambda p, q: ["imp", p, q]
conj = lambda p, q: ["and", p, q]
disj = lambda p, q: ["or", p, q]
all_ = lambda x, p: ["forall", x, p]
ex = lambda x, p: ["exists", x, p]
eq = lambda a, b: ["eq", a, b]
node = lambda rule, formula, *children, **extra: dict(rule=rule,formula=formula,children=list(children),**extra)
pre = lambda f: node("premise", f)
ass = lambda f: node("assumption", f)


class LogicTests(unittest.TestCase):
    def verify(self, premises, goal, proof, status="RULE_CHECKED"):
        task = {"premises":premises,"goal":goal}
        cert = {"task_sha256":j.task_parse(task)[-1],"proof":proof}
        result = j.assess(task,cert)
        self.assertEqual(result["proof_status"],status,result)
        return result

    def test_modus_ponens(self):
        self.verify([imp(P,Q), P], Q, node("imp_e", Q, pre(imp(P,Q)), pre(P)))

    def test_implication_discharge(self):
        self.verify([],imp(P,P),node("imp_i",imp(P,P),ass(P)))

    def test_conjunction_intro_elims(self):
        a = conj(P,Q)
        self.verify([P,Q], a, node("and_i",a,pre(P),pre(Q)))
        self.verify([a],P,node("and_l",P,pre(a)))
        self.verify([a],Q,node("and_r",Q,pre(a)))

    def test_disjunction_intro_elims(self):
        a = disj(P,Q); b = disj(Q,P)
        l = node("or_r",b,ass(P))
        r = node("or_l",b,ass(Q))
        self.verify([a],b,node("or_e",b,pre(a),l,r))
        self.verify([P],a,node("or_l",a,pre(P)))
        self.verify([Q],a,node("or_r",a,pre(Q)))

    def test_classical_double_negation(self):
        negp = imp(P,FALSE); double = imp(negp,FALSE)
        self.verify([double],P,node("raa",P,node("imp_e",FALSE,pre(double),ass(negp))))

    def test_false_elimination_and_vacuity(self):
        result=self.verify([FALSE],P,node("false_e",P,pre(FALSE)))
        self.assertFalse(result["semantic"]["premises_satisfiable"])

    def test_universal_elimination(self):
        g=all_("x",pred("P",v("x"))); a=pred("P",c("a"))
        self.verify([g],a,node("forall_e",a,pre(g),term=c("a")))

    def test_universal_intro(self):
        f=imp(pred("P",v("x")),pred("P",v("x"))); g=all_("x",f)
        self.verify([],g,node("forall_i",g,node("imp_i",f,ass(f[1]))))

    def test_existential_intro(self):
        a=pred("P",c("a")); g=ex("x",pred("P",v("x")))
        self.verify([a],g,node("exists_i",g,pre(a),term=c("a")))

    def test_existential_elim(self):
        g=ex("x",pred("P",v("x"))); h=all_("x",imp(pred("P",v("x")),Q))
        pe=pred("P",v("e")); implication=imp(pe,Q)
        branch=node("imp_e",Q,node("forall_e",implication,pre(h),term=v("e")),ass(pe))
        self.verify([g,h],Q,node("exists_e",Q,pre(g),branch,eigen="e"))

    def test_equality_reflexivity(self):
        a=c("a"); self.verify([],eq(a,a),node("eq_refl",eq(a,a)))

    def test_equality_substitution(self):
        a,b=c("a"),c("b"); e=eq(a,b); pa=pred("P",a); pb=pred("P",b)
        self.verify([e,pa],pb,node("eq_e",pb,pre(e),pre(pa),variable="x",template=pred("P",v("x"))))

    def test_true_statement_bad_proof(self):
        goal=imp(P,P)
        r=self.verify([],goal,pre(goal),"PROOF_REJECTED")
        self.assertEqual(r["semantic"]["status"],"VALID_BY_TRUTH_TABLE")
        self.assertIn("declared premise",r["finding"])

    def test_affirming_consequent(self):
        r=self.verify([imp(P,Q),Q],P,node("imp_e",P,pre(imp(P,Q)),pre(Q)),"PROOF_REJECTED")
        self.assertEqual(r["semantic"]["assignment"],{"P":False,"Q":True})

    def test_assumption_escape(self):
        r=self.verify([],P,ass(P),"PROOF_REJECTED")
        self.assertIn("open scope",r["finding"])

    def test_wrong_conclusion(self):
        self.verify([P],Q,pre(P),"PROOF_REJECTED")

    def test_wrong_task_hash(self):
        task={"premises":[P],"goal":P}
        other={"premises":[Q],"goal":Q}
        r=j.assess(task,{"task_sha256":j.task_parse(other)[-1],"proof":pre(P)})
        self.assertEqual(r["proof_status"],"PROOF_REJECTED")
        self.assertIn("different task",r["finding"])

    def test_hidden_axiom(self):
        self.verify([],P,node("axiom",P),"PROOF_REJECTED")
        self.verify([],P,dict(node("assumption",P),premises=[P]),"PROOF_REJECTED")

    def test_universal_generalization_illegal(self):
        px=pred("P",v("x")); g=all_("x",px)
        r=self.verify([px],g,node("forall_i",g,pre(px)),"PROOF_REJECTED")
        self.assertIn("occurs free",r["finding"])

    def test_capture_rejected(self):
        g=all_("x",ex("y",pred("R",v("x"),v("y"))))
        wrong=ex("y",pred("R",v("y"),v("y")))
        r=self.verify([g],wrong,node("forall_e",wrong,pre(g),term=v("y")),"PROOF_REJECTED")
        self.assertIn("capture",r["finding"])

    def test_shadowing_respected(self):
        g=all_("x",all_("x",pred("P",v("x"))))
        h=g[2]
        self.verify([g],h,node("forall_e",h,pre(g),term=c("a")))

    def test_exists_witness_cannot_escape(self):
        g=ex("x",pred("P",v("x"))); h=pred("P",v("e"))
        r=self.verify([g],h,node("exists_e",h,pre(g),ass(h),eigen="e"),"PROOF_REJECTED")
        self.assertIn("escapes",r["finding"])

    def test_exists_eigen_in_other_premise(self):
        g=ex("x",pred("P",v("x"))); h=pred("S",v("e"))
        r=self.verify([g,h],Q,node("exists_e",Q,pre(g),pre(Q),eigen="e"),"PROOF_REJECTED")
        self.assertIn("escapes",r["finding"])

    def test_invalid_equality_refl(self):
        f=eq(c("a"),c("b"))
        self.verify([],f,node("eq_refl",f),"PROOF_REJECTED")

    def test_equality_substitution_does_not_replace_other_term(self):
        a,b,d=c("a"),c("b"),c("d"); e=eq(a,b)
        self.verify([e,pred("P",d)],pred("P",b),node("eq_e",pred("P",b),pre(e),pre(pred("P",d)),variable="x",template=pred("P",v("x"))),"PROOF_REJECTED")

    def test_signature_conflict(self):
        with self.assertRaises(j.Rejected):
            j.assess({"premises":[P],"goal":pred("P",c("a"))})

    def test_malformed_formula_and_extra_task_field(self):
        for task in [{"premises":[],"goal":["eval","danger"]},
                     {"premises":[],"goal":P,"axioms":[P]},
                     {"premises":[],"goal":["pred",123]}]:
            with self.subTest(task=task),self.assertRaises(j.Rejected): j.assess(task)

    def test_missing_certificate_first_order_is_not_decided(self):
        f=all_("x",pred("P",v("x")))
        self.assertEqual(j.assess({"premises":[],"goal":f})["semantic"]["status"],"NOT_DECIDED")

    def test_depth_limit(self):
        f=P
        for _ in range(50): f=imp(P,f)
        with self.assertRaises(j.Rejected): j.assess({"premises":[],"goal":f})

    def test_untrusted_certificate_limited(self):
        f=FALSE
        n=pre(f)
        for _ in range(40): n=node("false_e",f,n)
        self.verify([FALSE],FALSE,n,"PROOF_REJECTED")

    def test_proof_node_count_limit(self):
        def tree(depth):
            if depth==0: return pre(P)
            child=tree(depth-1); f=child["formula"]; target=conj(f,f)
            return node("and_i",target,child,child)
        n=tree(8)
        self.verify([P],n["formula"],n,"PROOF_REJECTED")

    def test_strict_json(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"input.json"
            for data in [b'{"goal":1,"goal":2}', b'{"a":NaN}', b'['*2000, b'x'*(j.MAX_BYTES+1)]:
                f.write_bytes(data)
                with self.subTest(data=data[:20]),self.assertRaises(j.Rejected): j.strict_load(f)

    def test_atom_limit_abstains(self):
        # 13 distinct atoms across premises + goal.
        task={"premises":[pred(f"P{i}") for i in range(13)],"goal":P}
        self.assertEqual(j.assess(task)["semantic"]["status"],"NOT_DECIDED")

    def test_circular_claim_cannot_be_its_own_premise(self):
        r=self.verify([],P,pre(P),"PROOF_REJECTED")
        self.assertIn("not a declared premise",r["finding"])

    def test_quantifier_order_not_interchangeable(self):
        g=all_("x",ex("y",pred("R",v("x"),v("y"))))
        wrong=ex("y",all_("x",pred("R",v("x"),v("y"))))
        self.verify([g],wrong,pre(g),"PROOF_REJECTED")

    def test_equality_capture_rejected(self):
        a,b=v("y"),c("b"); e=eq(b,a)
        tmpl=all_("y",pred("R",v("x"),v("y")))
        left=all_("y",pred("R",b,v("y")))
        wrong=all_("y",pred("R",a,v("y")))
        r=self.verify([e,left],wrong,node("eq_e",wrong,pre(e),pre(left),variable="x",template=tmpl),"PROOF_REJECTED")
        self.assertIn("capture",r["finding"])

    def test_first_order_function_term(self):
        f=["fn","f",c("a")]
        g=all_("x",pred("P",v("x"))); h=pred("P",f)
        self.verify([g],h,node("forall_e",h,pre(g),term=f))

    def test_seeded_truth_tables_against_independent_evaluator(self):
        rng=random.Random(137)
        def gen(depth):
            if not depth or rng.randrange(3)==0: return rng.choice([P,Q,R,FALSE])
            return [rng.choice(["and","or","imp"]),gen(depth-1),gen(depth-1)]
        def val(f, env):
            if f[0]=="pred": return env[f[1]]
            if f==FALSE:return 0
            x,y=int(val(f[1],env)),int(val(f[2],env))
            if f[0]=="imp":return int(x<=y)
            if f[0]=="and":return min(x,y)
            return max(x,y)
        for _ in range(200):
            task={"premises":[gen(3),gen(2)],"goal":gen(3)}
            counter=any(all(val(f,env) for f in task["premises"]) and not val(task["goal"],env)
                        for bits in itertools.product((0,1),repeat=3)
                        for env in [dict(zip(("P","Q","R"),bits))])
            result=j.assess(task)["semantic"]
            self.assertEqual(result["status"],"COUNTERMODEL" if counter else "VALID_BY_TRUTH_TABLE",task)

if __name__=="__main__":
    unittest.main()
