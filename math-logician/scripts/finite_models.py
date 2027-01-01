"""Bounded evaluation of finite classical first-order structures.
No external solver, no arbitrary code, and no validity claim from failed search.
The interpretation uses total tables in lexicographic argument order.
"""
from itertools import product

MAX_DOMAIN = 8
MAX_TABLE_CELLS = 4096
MAX_SEARCH_DOMAIN = 3
MAX_SEARCH_CELLS = 64
MAX_MODELS = 4096
MAX_EVAL_STEPS = 200_000


class ModelError(ValueError):
    pass


class EvaluationLimit(Exception):
    pass


def require(ok, message):
    if not ok:
        raise ModelError(message)


def validate(model, signature, free, digest):
    require(isinstance(model, dict) and set(model) ==
            {"task_sha256", "domain_size", "interpretation", "assignment"},
            "model requires task_sha256, domain_size, interpretation, assignment")
    require(model["task_sha256"] == digest, "model bound to a different task")
    n = model["domain_size"]
    require(type(n) is int and 1 <= n <= MAX_DOMAIN, "nonempty bounded integer domain required")
    table, env = model["interpretation"], model["assignment"]
    require(isinstance(table, dict) and set(table) == set(signature),
            "interpretation must define exactly the task's signature")
    require(isinstance(env, dict) and set(env) == set(free),
            "assignment must cover exactly the free variables")
    require(all(type(x) is int and 0 <= x < n for x in env.values()),
            "invalid free-variable assignment")
    cells = sum(n**arity for kind, arity in signature.values())
    require(cells <= MAX_TABLE_CELLS, "interpretation table limit")
    for name, (kind, arity) in signature.items():
        value = table[name]
        if kind == "const":
            require(type(value) is int and 0 <= value < n, f"invalid constant: {name}")
        else:
            require(isinstance(value, list) and len(value) == n**arity,
                    f"wrong total table length: {name}")
            require(all(type(x) is bool if kind == "pred" else type(x) is int and 0 <= x < n
                        for x in value), f"invalid table values: {name}")
    return n, table, env


class Evaluator:
    def __init__(self):
        self.steps = 0

    def tick(self):
        self.steps += 1
        if self.steps > MAX_EVAL_STEPS:
            raise EvaluationLimit

    def evaluate(self, premises, goal, model, signature, free, digest):
        n, table, env = validate(model, signature, free, digest)

        def index(terms, assignment):
            r = 0
            for t in terms:
                r = r*n + term(t, assignment)
            return r

        def term(t, assignment):
            self.tick()
            op, name = t[:2]
            if op == "var":
                return assignment[name]
            if op == "const":
                return table[name]
            return table[name][index(t[2:], assignment)]

        def val(f, assignment):
            self.tick()
            op = f[0]
            if op == "false": return False
            if op == "pred": return table[f[1]][index(f[2:], assignment)]
            if op == "eq": return term(f[1], assignment) == term(f[2], assignment)
            if op == "and": return val(f[1], assignment) and val(f[2], assignment)
            if op == "or": return val(f[1], assignment) or val(f[2], assignment)
            if op == "imp": return not val(f[1], assignment) or val(f[2], assignment)
            # A fresh mapping at each binder preserves lexical shadowing.
            values = (val(f[2], {**assignment, f[1]: x}) for x in range(n))
            return all(values) if op == "forall" else any(values)

        return [val(f, env) for f in premises], val(goal, env)


def review(premises, goal, signature, free, digest, witness=None, search_domain=None):
    """Check a supplied witness OR search a fixed tiny domain. No proof by search."""
    e = Evaluator()
    count = 0
    try:
        if witness is not None:
            pm, g = e.evaluate(premises, goal, witness, signature, free, digest)
            return {"status": "COUNTERMODEL" if all(pm) and not g else "NOT_A_COUNTERMODEL",
                    "model": witness, "premise_values": pm, "goal_value": g,
                    "models_tested": 1, "evaluation_steps": e.steps}
        require(type(search_domain) is int and 1 <= search_domain <= MAX_SEARCH_DOMAIN,
                "search domain maximum must be 1..3")
        names = sorted(signature)
        variables = sorted(free)
        for n in range(1, search_domain + 1):
            lengths = [n**signature[name][1] for name in names]
            if sum(lengths) + len(variables) > MAX_SEARCH_CELLS:
                return {"status": "NOT_DECIDED", "reason": "search table limit",
                        "models_tested": count, "evaluation_steps": e.steps}
            choices = []
            for name, length in zip(names, lengths):
                choices.extend([(False, True) if signature[name][0] == "pred" else range(n)]*length)
            choices.extend([range(n)]*len(variables))
            for values in product(*choices):
                if count >= MAX_MODELS:
                    return {"status": "NOT_DECIDED", "reason": "model count limit",
                            "models_tested": count, "evaluation_steps": e.steps}
                table, offset = {}, 0
                for name, length in zip(names, lengths):
                    table[name] = values[offset] if signature[name][0] == "const" else list(values[offset:offset+length])
                    offset += length
                model = {"task_sha256": digest, "domain_size": n, "interpretation": table,
                         "assignment": dict(zip(variables, values[offset:]))}
                pm, g = e.evaluate(premises, goal, model, signature, free, digest)
                count += 1
                if all(pm) and not g:
                    return {"status": "COUNTERMODEL", "model": model, "premise_values": pm,
                            "goal_value": g, "models_tested": count, "evaluation_steps": e.steps}
        return {"status": "NOT_DECIDED", "reason": "no countermodel in searched finite structures; not proof",
                "max_domain": search_domain, "models_tested": count, "evaluation_steps": e.steps}
    except ModelError as err:
        return {"status": "MODEL_REJECTED", "reason": str(err)}
    except EvaluationLimit:
        return {"status": "NOT_DECIDED", "reason": "evaluation step limit",
                "models_tested": count, "evaluation_steps": e.steps}
