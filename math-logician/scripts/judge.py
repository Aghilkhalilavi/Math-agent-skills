"""Small classical first-order natural-deduction certificate checker.

No LLM, eval, network, proof search or external code execution. Inputs are
strict JSON. The task must originate separately from the solver/certificate.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path

MAX_BYTES = 65536
MAX_DEPTH = 32
MAX_AST_NODES = 512
MAX_PROOF_NODES = 256
MAX_PREMISES = 32
MAX_ATOMS = 12
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}\Z")


class Rejected(ValueError):
    """Invalid or unsupported certificate."""


class JsonArgumentParser(argparse.ArgumentParser):
    """Report invalid requests in the same JSON format as invalid task data."""

    def error(self, message):
        print(json.dumps({"status": "INVALID_INPUT", "finding": message[:500]}))
        self.exit(1)


def require(condition, message):
    if not condition:
        raise Rejected(message)


def strict_load(path):
    def object_pairs(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    def bad_constant(name):
        raise Rejected(f"non-JSON constant {name}")

    with Path(path).open("rb") as file:
        data = file.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "input exceeds byte limit")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=object_pairs,
                          parse_constant=bad_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as err:
        raise Rejected(f"invalid JSON: {str(err)[:160]}") from err


def identifier(value):
    require(isinstance(value, str) and IDENTIFIER.fullmatch(value),
            "invalid identifier")
    return value


class Syntax:
    """Parse to immutable tuples; enforce a consistent first-order signature."""
    def __init__(self):
        self.signature = {}

    def symbol(self, name, kind, arity):
        identifier(name)
        entry = (kind, arity)
        require(name not in self.signature or self.signature[name] == entry,
                f"inconsistent symbol signature: {name}")
        self.signature[name] = entry
        return name

    def parse(self, raw, term=False):
        count = 0

        def visit(obj, is_term, depth):
            nonlocal count
            count += 1
            require(count <= MAX_AST_NODES and depth <= MAX_DEPTH,
                    "formula/term complexity limit")
            require(isinstance(obj, list) and obj and isinstance(obj[0], str),
                    "formula/term must be a nonempty tagged array")
            op, args = obj[0], obj[1:]
            if is_term:
                if op in ("var", "const"):
                    require(len(args) == 1, "wrong variable/constant arity")
                    name = identifier(args[0])
                    if op == "const":
                        self.symbol(name, "const", 0)
                    return op, name
                if op == "fn":
                    require(2 <= len(args) <= 9, "function must have 1–8 arguments")
                    name = self.symbol(args[0], "fn", len(args)-1)
                    return (op, name, *(visit(t, True, depth+1) for t in args[1:]))
            else:
                if op == "false" and not args:
                    return (op,)
                if op == "pred":
                    require(1 <= len(args) <= 9, "predicate must have 0–8 arguments")
                    name = self.symbol(args[0], "pred", len(args)-1)
                    return (op, name, *(visit(t, True, depth+1) for t in args[1:]))
                if op == "eq" and len(args) == 2:
                    return op, visit(args[0], True, depth+1), visit(args[1], True, depth+1)
                if op in ("and", "or", "imp") and len(args) == 2:
                    return op, visit(args[0], False, depth+1), visit(args[1], False, depth+1)
                if op in ("forall", "exists") and len(args) == 2:
                    return op, identifier(args[0]), visit(args[1], False, depth+1)
            raise Rejected(f"unknown or malformed {'term' if is_term else 'formula'} tag: {op[:40]}")

        return visit(raw, term, 0)


FALSE = ("false",)


def free_vars(expr):
    op = expr[0]
    if op == "var":
        return {expr[1]}
    if op in ("const", "false"):
        return set()
    if op in ("forall", "exists"):
        return free_vars(expr[2]) - {expr[1]}
    children = expr[2:] if op in ("pred", "fn") else expr[1:]
    return set().union(*(free_vars(a) for a in children))


def substitute(expr, variable, term):
    """Replace free occurrences, rejecting capture (rename binder explicitly)."""
    if variable not in free_vars(expr):
        return expr
    op = expr[0]
    if op == "var":
        return term
    if op in ("forall", "exists"):
        require(expr[1] not in free_vars(term), "substitution would capture variable")
        return op, expr[1], substitute(expr[2], variable, term)
    if op in ("pred", "fn"):
        return (*expr[:2], *(substitute(a, variable, term) for a in expr[2:]))
    return (op, *(substitute(a, variable, term) for a in expr[1:]))


def task_parse(task):
    require(isinstance(task, dict) and set(task) == {"premises", "goal"},
            "task must contain exactly premises and goal")
    require(isinstance(task["premises"], list) and len(task["premises"]) <= MAX_PREMISES,
            "invalid premise list")
    syntax = Syntax()
    premises = tuple(syntax.parse(f) for f in task["premises"])
    goal = syntax.parse(task["goal"])
    frozen = {"premises": premises, "goal": goal}
    digest = hashlib.sha256(json.dumps(frozen, sort_keys=True,
                                       separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    return syntax, premises, goal, digest


# Rule -> exact child count and any auxiliary fields
RULES = {
    "premise": (0, ()), "assumption": (0, ()),
    "and_i": (2, ()), "and_l": (1, ()), "and_r": (1, ()),
    "or_l": (1, ()), "or_r": (1, ()), "or_e": (3, ()),
    "imp_i": (1, ()), "imp_e": (2, ()), "false_e": (1, ()), "raa": (1, ()),
    "forall_i": (1, ()), "forall_e": (1, ("term",)),
    "exists_i": (1, ("term",)), "exists_e": (2, ("eigen",)),
    "eq_refl": (0, ()), "eq_e": (2, ("variable", "template")),
}


class Checker:
    def __init__(self, syntax, premises):
        self.syntax = syntax
        self.premises = premises
        self.visited = 0

    def check(self, node, expected, local=(), path="root", depth=0):
        self.visited += 1
        try:
            require(self.visited <= MAX_PROOF_NODES and depth <= MAX_DEPTH,
                    "proof complexity limit")
            require(isinstance(node, dict) and isinstance(node.get("rule"), str),
                    "proof node must be a rule object")
            r = node["rule"]
            require(r in RULES, "unsupported inference rule")
            n, extra = RULES[r]
            require(set(node) == {"rule", "formula", "children", *extra},
                    "unexpected or missing proof node field")
            require(isinstance(node["children"], list) and len(node["children"]) == n,
                    f"{r}: expected {n} children")
            f = self.syntax.parse(node["formula"])
            require(f == expected, "formula does not match required conclusion")
            children = node["children"]

            def child(i, target=None, assumptions=local):
                if target is None:
                    require(isinstance(children[i], dict) and "formula" in children[i],
                            "missing child formula")
                    target = self.syntax.parse(children[i]["formula"])
                return self.check(children[i], target, assumptions, f"{path}.{i+1}", depth+1)

            def main(formula, op):
                require(formula[0] == op, f"{r} requires main connective {op}")

            ctx = self.premises + local
            if r == "premise":
                require(f in self.premises, "formula is not a declared premise")
            elif r == "assumption":
                require(f in local, "assumption is outside the open scope")
            elif r == "and_i":
                main(f, "and")
                child(0, f[1]); child(1, f[2])
            elif r in ("and_l", "and_r"):
                g = child(0); main(g, "and")
                require(f == g[1 if r == "and_l" else 2], "wrong conjunct")
            elif r in ("or_l", "or_r"):
                main(f, "or")
                child(0, f[1 if r == "or_l" else 2])
            elif r == "or_e":
                g = child(0); main(g, "or")
                child(1, f, local + (g[1],))
                child(2, f, local + (g[2],))
            elif r == "imp_i":
                main(f, "imp")
                child(0, f[2], local + (f[1],))
            elif r == "imp_e":
                g = child(0); main(g, "imp")
                require(g[2] == f, "implication consequent mismatch")
                child(1, g[1])
            elif r == "false_e":
                child(0, FALSE)
            elif r == "raa":
                child(0, FALSE, local + (("imp", f, FALSE),))
            elif r == "forall_i":
                main(f, "forall")
                require(all(f[1] not in free_vars(a) for a in ctx),
                        "universal introduction variable occurs free in an open premise/assumption")
                child(0, f[2])
            elif r == "forall_e":
                g = child(0); main(g, "forall")
                t = self.syntax.parse(node["term"], term=True)
                require(f == substitute(g[2], g[1], t), "wrong universal instance")
            elif r == "exists_i":
                main(f, "exists")
                t = self.syntax.parse(node["term"], term=True)
                child(0, substitute(f[2], f[1], t))
            elif r == "exists_e":
                g = child(0); main(g, "exists")
                eigen = identifier(node["eigen"])
                require(all(eigen not in free_vars(a) for a in (*ctx, g, f)),
                        "existential witness variable escapes its scope")
                h = substitute(g[2], g[1], ("var", eigen))
                child(1, f, local + (h,))
            elif r == "eq_refl":
                main(f, "eq")
                require(f[1] == f[2], "reflexivity requires syntactically identical terms")
            elif r == "eq_e":
                e = child(0); main(e, "eq")
                variable = identifier(node["variable"])
                template = self.syntax.parse(node["template"])
                child(1, substitute(template, variable, e[1]))
                require(f == substitute(template, variable, e[2]),
                        "equality substitution conclusion mismatch")
            return f
        except Rejected as err:
            # Preserve the innermost offending proof locator.
            if str(err).startswith("root"):
                raise
            raise Rejected(f"{path}: {err}") from err


def propositional_semantics(premises, goal):
    atoms = set()

    def collect(f):
        if f == FALSE:
            return True
        if f[0] == "pred" and len(f) == 2:
            atoms.add(f[1]); return True
        if f[0] in ("and", "or", "imp"):
            return collect(f[1]) and collect(f[2])
        return False

    if not all(collect(f) for f in (*premises, goal)):
        return {"status": "NOT_DECIDED", "reason": "first-order task: no general semantic search"}
    if len(atoms) > MAX_ATOMS:
        return {"status": "NOT_DECIDED", "reason": "propositional atom limit"}

    def val(f, env):
        if f == FALSE:
            return False
        if f[0] == "pred":
            return env[f[1]]
        a, b = val(f[1], env), val(f[2], env)
        if f[0] == "and": return a and b
        if f[0] == "or": return a or b
        return (not a) or b

    names = sorted(atoms)
    tested = 0
    satisfiable = False
    for bits in itertools.product((False, True), repeat=len(names)):
        env = dict(zip(names, bits)); tested += 1
        if all(val(f, env) for f in premises):
            satisfiable = True
            if not val(goal, env):
                return {"status": "COUNTERMODEL", "assignment": env, "valuations_tested": tested}
    return {"status": "VALID_BY_TRUTH_TABLE", "valuations_tested": tested,
            "premises_satisfiable": satisfiable,
            "note": "Material entailment may be vacuous if premises are inconsistent."}


def assess(task, certificate=None, *, countermodel=None, search_domain=None, expected_task_sha256=None):
    """Return separate proof and entailment statuses; never infer natural-language correctness."""
    syntax, premises, goal, digest = task_parse(task)
    if expected_task_sha256 is not None:
        require(isinstance(expected_task_sha256,str) and len(expected_task_sha256)==64 and all(c in "0123456789abcdef" for c in expected_task_sha256), "invalid expected task hash")
        require(digest==expected_task_sha256, "task differs from operator-frozen hash")
    semantic = propositional_semantics(premises, goal)
    out = {"task_sha256": digest, "logic": "classical first-order with equality; nonempty domains",
           "proof_status": "NO_CERTIFICATE", "semantic": semantic,
           "operator_task_lock": "MATCH" if expected_task_sha256 is not None else "NOT_REQUESTED",
           "scope": "Only the exact encoded task under supplied premises; correspondence with original mathematics and premise truth require separate review.",
           "input_trust": "Task must be fixed by a trusted caller independently of solver certificate."}
    require(countermodel is None or search_domain is None, "choose witness or search, not both")
    if countermodel is not None or search_domain is not None:
        from finite_models import review
        free = set().union(*(free_vars(f) for f in (*premises, goal)))
        finite = review(premises, goal, dict(syntax.signature), free, digest,
                        witness=countermodel, search_domain=search_domain)
        out["finite_model"] = finite
        if finite["status"] == "COUNTERMODEL":
            if semantic["status"] == "VALID_BY_TRUTH_TABLE":
                out["integrity_status"] = "CHECKER_CONFLICT"
            else:
                out["semantic"] = {"status": "COUNTERMODEL", "method": "FINITE_STRUCTURE",
                                   "model": finite["model"]}
    if certificate is None:
        return out
    checker = Checker(syntax, premises)
    try:
        require(isinstance(certificate, dict) and set(certificate) == {"task_sha256", "proof"},
                "certificate must contain exactly task_sha256 and proof")
        require(certificate["task_sha256"] == digest, "certificate bound to a different task")
        checker.check(certificate["proof"], goal)
        if out["semantic"]["status"] == "COUNTERMODEL" or "integrity_status" in out:
            out["integrity_status"] = "CHECKER_CONFLICT"
            raise Rejected("checker inconsistency: independent countermodel")
        out["proof_status"] = "RULE_CHECKED"
        out["formal_entailment"] = "DERIVED_FROM_DECLARED_PREMISES"
    except (Rejected, RecursionError) as err:
        out["proof_status"] = "PROOF_REJECTED"
        out["finding"] = str(err)[:500]
    out["proof_nodes_checked"] = checker.visited
    return out


def main():
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, help="trusted encoded task JSON")
    parser.add_argument("--certificate", help="untrusted candidate certificate JSON")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--countermodel", help="untrusted finite structure JSON")
    group.add_argument("--search-domain", type=int, choices=(1, 2, 3),
                       help="bounded countermodel search up to this domain size")
    parser.add_argument("--expected-task-sha256", help="independently pinned exact encoded task digest")
    args = parser.parse_args()
    try:
        task = strict_load(args.task)
        certificate = strict_load(args.certificate) if args.certificate else None
        # A supplied JSON null is not an omitted certificate.
        require(not args.certificate or certificate is not None, "certificate cannot be null")
        model = strict_load(args.countermodel) if args.countermodel else None
        require(not args.countermodel or model is not None, "countermodel cannot be null")
        out = assess(task, certificate, countermodel=model, search_domain=args.search_domain, expected_task_sha256=args.expected_task_sha256)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        if out.get("integrity_status") == "CHECKER_CONFLICT": return 3
        if out["proof_status"] == "PROOF_REJECTED": return 3
        if out.get("finite_model", {}).get("status") == "MODEL_REJECTED": return 1
        if args.countermodel and out.get("finite_model", {}).get("status") != "COUNTERMODEL": return 2
        if out["proof_status"] == "RULE_CHECKED" or out["semantic"]["status"] == "VALID_BY_TRUTH_TABLE": return 0
        return 2
    except (OSError, Rejected, RecursionError) as err:
        print(json.dumps({"status": "INVALID_INPUT", "finding": str(err)[:500]}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
