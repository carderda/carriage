import re
from sympy import simplify


class ProblemSOEDiagnostics:
    """
    SOE-only diagnostics adapter for Problem.

    Keeps display attribution and inferred SOE-edge logic out of Problem core.
    """

    def __init__(self, problem):
        self.problem = problem

    def system_context_transition_label(self, step, nxt):
        attribution = self.system_derived_attribution_for_transition(step, nxt)
        if attribution is None:
            return None

        if attribution["mode"] == "forward_lookup":
            if self.is_symbolic_solve_rewrite_edge(step, nxt):
                return f"{step.raw_step} -> {nxt.raw_step}"
            source_steps = attribution.get("source_steps", [])
            if len(source_steps) >= 2:
                src_a = source_steps[0].raw_step
                src_b = source_steps[1].raw_step
                source_eqs = {src_a, src_b}
                rhs = src_b.split("=", 1)[1] if "=" in src_b else ""
                rhs_has_variable = bool(re.search(r"[A-Za-z]", rhs))
                if (
                    nxt.raw_step == src_b
                    and step.raw_step not in source_eqs
                    and rhs_has_variable
                ):
                    return f"{src_a} -> {src_b}"
            return f"{step.raw_step} -> {nxt.raw_step}"

        if attribution["mode"] == "new_track_start":
            if any(tok in step.raw_step for tok in ("+", "-", "*", "/")):
                return f"{step.raw_step} -> {nxt.raw_step}"
        return attribution["label"]

    def system_derived_attribution_for_transition(self, step, nxt):
        next_num = getattr(nxt, "num", None)
        step_num = getattr(step, "num", None)
        if step_num is None or next_num is None:
            return None
        edge_key = (step_num, next_num)
        trace_hit = self.problem.system_trace.get(
            "forward_lookup_attribution_by_edge", {}
        ).get(edge_key)
        if trace_hit is None:
            derived_events = self.problem.system_trace.get("derived_events_by_step_num", {})
            for derived_step_num, evt in sorted(derived_events.items()):
                if derived_step_num <= next_num:
                    continue
                src_eqs = set(evt.get("source_equations", []))
                if step.raw_step in src_eqs or nxt.raw_step in src_eqs:
                    trace_hit = {
                        "mode": "forward_lookup",
                        "derived_step_num": evt.get("derived_step_num"),
                        "source_step_nums": evt.get("source_step_nums", []),
                        "source_equations": evt.get("source_equations", []),
                        "label": evt.get("label"),
                    }
                    break
        if trace_hit is None:
            return None

        step_by_num = {
            getattr(s, "num", None): s
            for s in self.problem.steps
            if getattr(s, "num", None) is not None
        }
        derived_step = step_by_num.get(trace_hit.get("derived_step_num"))
        source_steps = [
            step_by_num[n]
            for n in trace_hit.get("source_step_nums", [])
            if n in step_by_num
        ]
        return {
            "label": trace_hit.get("label"),
            "mode": trace_hit.get("mode"),
            "derived_step": derived_step,
            "source_steps": source_steps,
        }

    def diagnostic_system_mistake_trace(self):
        if self.problem.problem_form != "system":
            return []

        rows = []
        for step in self.problem.processed_mistakes:
            T = getattr(step, "transformation_to_next_step", None)
            nxt = getattr(T, "step_b", None) if T is not None else step.next
            if nxt is None:
                continue

            raw_edge = self.problem.diagnostic_transition_key_for_step(step)
            display_edge = self.problem.diagnostic_transition_display_for_step(step)
            attribution = self.system_derived_attribution_for_transition(step, nxt)
            source_eqs = []
            mode = "none"
            derived_num = None
            if attribution is not None:
                source_eqs = [s.raw_step for s in attribution["source_steps"]]
                mode = attribution["mode"]
                derived_num = getattr(attribution["derived_step"], "num", None)

            rows.append(
                {
                    "step_num": getattr(step, "num", None),
                    "raw_edge": raw_edge,
                    "display_edge": display_edge,
                    "step_track": self.problem._track_id_for_step(step),
                    "next_track": self.problem._track_id_for_step(nxt),
                    "attribution_mode": mode,
                    "derived_step_num": derived_num,
                    "source_equations": source_eqs,
                }
            )
        return rows

    def diagnostic_inferred_system_mistake_edges(self):
        if self.problem.problem_form != "system":
            return []
        if len(self.problem.processed_mistakes) > 0:
            return []

        derived_edge_inference = self.infer_bad_derived_system_edges()
        if derived_edge_inference:
            return derived_edge_inference

        inferred = []
        assignment_by_var = {}
        assignment_step_by_var = {}
        seen_labels = set()

        for step in self.problem.steps:
            eq = getattr(step, "equation", None)
            if eq is None:
                continue

            solved_assignment = self.system_single_variable_assignment(eq)
            if solved_assignment is None:
                continue

            var_name, value_expr = solved_assignment
            assignment_by_var[var_name] = value_expr
            assignment_step_by_var[var_name] = step

            has_symbolic_relation_for_var = False
            for prior in self.problem.steps:
                prior_num = getattr(prior, "num", None)
                cur_num = getattr(step, "num", None)
                if prior_num is None or cur_num is None or prior_num >= cur_num:
                    continue
                prior_eq = getattr(prior, "equation", None)
                if prior_eq is None:
                    continue
                prior_assign = self.system_single_variable_assignment(prior_eq)
                if prior_assign is None:
                    continue
                prior_var_name, prior_value_expr = prior_assign
                if (
                    prior_var_name == var_name
                    and getattr(prior_value_expr, "free_symbols", set())
                ):
                    has_symbolic_relation_for_var = True
                    break
            if has_symbolic_relation_for_var:
                continue

            for prior in self.problem.steps:
                prior_num = getattr(prior, "num", None)
                cur_num = getattr(step, "num", None)
                if prior_num is None or cur_num is None or prior_num >= cur_num:
                    continue
                prior_eq = getattr(prior, "equation", None)
                if prior_eq is None:
                    continue

                prior_vars = sorted(str(v) for v in getattr(prior_eq, "vars", set()))
                if var_name not in prior_vars:
                    continue
                if not all(v in assignment_by_var for v in prior_vars):
                    continue

                subs_map = {}
                for symbol in prior_eq.vars:
                    key = str(symbol)
                    if key in assignment_by_var:
                        subs_map[symbol] = assignment_by_var[key]
                try:
                    residual = simplify(prior_eq.lhs.subs(subs_map) - prior_eq.rhs.subs(subs_map))
                except Exception:
                    continue
                if residual == 0:
                    continue

                other_assignment_step = None
                for v in prior_vars:
                    if v != var_name and v in assignment_step_by_var:
                        other_assignment_step = assignment_step_by_var[v]
                        break
                if other_assignment_step is None:
                    continue

                label = f"{prior.raw_step} ; {other_assignment_step.raw_step} -> {step.raw_step}"
                if label not in seen_labels:
                    inferred.append(label)
                    seen_labels.add(label)
                break

        return inferred

    def is_symbolic_solve_rewrite_edge(self, step, nxt):
        eq_a = getattr(step, "equation", None)
        eq_b = getattr(nxt, "equation", None)
        if eq_a is None or eq_b is None:
            return False

        var_sym = None
        rhs_expr = None
        try:
            if eq_b.lhs in eq_b.vars and len(eq_b.lhs.free_symbols) == 1:
                var_sym = eq_b.lhs
                rhs_expr = eq_b.rhs
            elif eq_b.rhs in eq_b.vars and len(eq_b.rhs.free_symbols) == 1:
                var_sym = eq_b.rhs
                rhs_expr = eq_b.lhs
        except Exception:
            return False
        if var_sym is None or rhs_expr is None:
            return False
        if len(getattr(rhs_expr, "free_symbols", set())) == 0:
            return False

        target_var = None
        for v in eq_a.vars:
            if str(v) == str(var_sym):
                target_var = v
                break
        if target_var is None:
            return False
        return True

    def infer_bad_derived_system_edges(self):
        inferred = []
        derived_events = self.problem.system_trace.get("derived_events_by_step_num", {})
        if not derived_events:
            return inferred

        step_by_num = {
            getattr(s, "num", None): s
            for s in self.problem.steps
            if getattr(s, "num", None) is not None
        }

        for _, event in sorted(derived_events.items()):
            source_nums = event.get("source_step_nums", [])
            if len(source_nums) != 2:
                continue

            source_steps = [step_by_num.get(n) for n in source_nums]
            if any(s is None or getattr(s, "equation", None) is None for s in source_steps):
                continue

            derived_step = step_by_num.get(event.get("derived_step_num"))
            if derived_step is None or getattr(derived_step, "equation", None) is None:
                continue

            src_eq_a = source_steps[0].equation
            src_eq_b = source_steps[1].equation
            derived_eq = derived_step.equation

            try:
                all_vars = sorted(set(src_eq_a.vars).union(src_eq_b.vars), key=lambda v: str(v))
            except Exception:
                continue
            if len(all_vars) < 2:
                continue

            try:
                expr_a = simplify(src_eq_a.lhs - src_eq_a.rhs)
                expr_b = simplify(src_eq_b.lhs - src_eq_b.rhs)
            except Exception:
                continue

            elimination_var = None
            for v in all_vars:
                try:
                    coeff_sum = simplify(expr_a.coeff(v) + expr_b.coeff(v))
                    if coeff_sum == 0 and simplify(expr_a.coeff(v)) != 0:
                        elimination_var = v
                        break
                except Exception:
                    continue
            if elimination_var is None:
                continue

            try:
                expected_expr = simplify(expr_a + expr_b)
                derived_expr = simplify(derived_eq.lhs - derived_eq.rhs)
                equivalent = (
                    simplify(derived_expr - expected_expr) == 0
                    or simplify(derived_expr + expected_expr) == 0
                )
            except Exception:
                equivalent = True

            if not equivalent:
                label = event.get("label")
                if label:
                    inferred.append(label)
        return inferred

    def system_single_variable_assignment(self, equation):
        try:
            if len(getattr(equation, "vars", set())) != 1:
                return None
            var = next(iter(equation.vars))
            if simplify(equation.lhs - var) == 0:
                if getattr(equation.rhs, "free_symbols", set()):
                    return None
                return str(var), equation.rhs
            if simplify(equation.rhs - var) == 0:
                if getattr(equation.lhs, "free_symbols", set()):
                    return None
                return str(var), equation.lhs
        except Exception:
            return None
        return None

    def system_source_steps_for_derived_track_start(self, derived_step):
        derived_num = getattr(derived_step, "num", None)
        if derived_num is None:
            return []
        evt = self.problem.system_trace.get("derived_events_by_step_num", {}).get(derived_num)
        if not evt:
            return []
        step_by_num = {
            getattr(s, "num", None): s
            for s in self.problem.steps
            if getattr(s, "num", None) is not None
        }
        return [step_by_num[n] for n in evt.get("source_step_nums", []) if n in step_by_num]

    def system_label_for_derived_track_start(self, derived_step):
        source_steps = self.system_source_steps_for_derived_track_start(derived_step)
        if len(source_steps) < 2:
            return None
        eq_a = source_steps[0].raw_step
        eq_b = source_steps[1].raw_step
        return f"{eq_a} ; {eq_b} -> {derived_step.raw_step}"
