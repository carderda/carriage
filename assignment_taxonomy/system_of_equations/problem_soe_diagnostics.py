from math_engine.SystemOfEquations import SystemOfEquations


class ProblemSOEDiagnostics:
    """
    SOE-only diagnostics adapter for Problem.

    Consumes strategy/inference signals prepared by SystemOfEquations and formats
    teacher-facing diagnostics.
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
            assignment_meta = self.problem.system_trace.get(
                "track_assignment_by_step_num", {}
            ).get(getattr(step, "num", None), {})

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
                    "track_assignment_mode": assignment_meta.get("mode"),
                    "track_assignment_source_step_num": assignment_meta.get(
                        "source_step_num"
                    ),
                    "fallback_warning": assignment_meta.get("fallback_warning", False),
                    "fallback_warning_message": assignment_meta.get("warning_message"),
                    "track_assignment_confidence_score": assignment_meta.get(
                        "confidence_score"
                    ),
                    "track_assignment_confidence_level": assignment_meta.get(
                        "confidence_level"
                    ),
                    "track_assignment_confidence_reasons": assignment_meta.get(
                        "confidence_reasons", []
                    ),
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
        return list(self.problem.system_trace.get("inferred_assignment_edge_labels", []))

    def inferred_soe_commentary_supplement(self, edge_label: str):
        """
        One-line teacher context for an inferred SOE combine edge, when the label
        matches a row in ``derived_events_by_step_num`` (elimination-check path).
        """
        if not edge_label:
            return None
        for _, evt in self.problem.system_trace.get(
            "derived_events_by_step_num", {}
        ).items():
            if evt.get("label") != edge_label:
                continue
            src = evt.get("source_step_nums") or []
            der = evt.get("derived_step_num")
            if len(src) >= 2 and der is not None:
                return (
                    f"elimination check: source steps {src[0]}, {src[1]} "
                    f"→ derived step {der} is not a valid ± combine of the two residuals"
                )
            return None
        return None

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
        return target_var is not None

    def infer_bad_derived_system_edges(self):
        return list(self.problem.system_trace.get("invalid_derived_edge_labels", []))

    def system_single_variable_assignment(self, equation):
        return SystemOfEquations.system_single_variable_assignment(equation)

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
