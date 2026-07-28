import re

from caching.TransitionCacheService import TransitionCacheService
from math_engine.Equation import Equation
from math_engine.invalid_transform_patterns import best_unary_invalid_pattern_match
from sympy import simplify, solve

from transformation_assessment.TransformationAnalyzer import analyze_equation_transition


class SystemOfEquations:
    """
    System representation using one equation per line.
    Input can be a multiline string or list of equation strings.
    """
    def __init__(self, system_input, print_flag=False):
        self.print_flag = print_flag
        self.system_str = self._normalize_input(system_input)
        self.equations = self._parse_equations()
        if len(self.equations) < 1:
            raise ValueError("SYSTEM MUST CONTAIN AT LEAST ONE EQUATION")
        # phase switch support: once work collapses to one equation, downstream
        # logic can treat it as single-equation solving mode.
        self.mode = "single_equation" if len(self.equations) == 1 else "system"
        self._solution_signature_cache = None

    def _normalize_input(self, system_input):
        if isinstance(system_input, list):
            return "\n".join(str(line).strip() for line in system_input if str(line).strip())
        return str(system_input).strip()

    def _parse_equations(self):
        cleaned = self.system_str
        cleaned = cleaned.replace("{", "").replace("}", "")
        parts = [p.strip() for p in re.split(r"\n|\\\\", cleaned) if p.strip()]
        equations = [Equation(p, print_flag=self.print_flag) for p in parts]
        return equations

    @classmethod
    def build_work_trace(cls, step_items, new_track_min_score=3):
        """
        Build SOE track/attribution metadata from ordered step records.

        step_items shape:
          [{"step_num": int, "raw_step": str, "equation": Equation|None}, ...]
        """
        equation_steps = [s for s in step_items if s.get("equation") is not None]
        if not equation_steps:
            return {
                "track_by_step_num": {},
                "track_prev_step_num_by_step_num": {},
                "track_next_step_num_by_step_num": {},
                "tracks_by_track_id": {},
                "first_step_num_by_track": {},
                "derived_events_by_step_num": {},
                "forward_lookup_attribution_by_edge": {},
                "track_assignment_by_step_num": {},
                "fallback_warning_step_nums": [],
            }

        track_by_step_num = {}
        tracks_by_track_id = {}
        track_tails = {}
        track_assignment_by_step_num = {}
        fallback_warning_step_nums = []
        assigned_records = []
        next_track_id = 1

        for record in equation_steps:
            invalid_pattern_meta = None
            eq = record["equation"]
            solved_var, solved_rhs = cls._symbolic_solved_form_signature(eq)
            assignment_mode = "new_track"
            source_track_id = None
            source_step_num = None
            transition = None
            fallback_margin = None
            if not track_tails:
                track_id = next_track_id
                next_track_id += 1
            elif len(track_tails) == 1:
                # Bootstrap behavior: second substantive equation in a system is
                # usually the companion equation, not a rewrite of the first.
                track_id = next_track_id
                next_track_id += 1
            else:
                transformation_pick = cls._best_track_from_transformations(eq, track_tails)
                if transformation_pick is not None:
                    track_id = transformation_pick["track_id"]
                    invalid_pattern_meta = transformation_pick.get("invalid_pattern")
                    assignment_mode = (
                        "invalid_pattern_match"
                        if invalid_pattern_meta
                        else "transformation"
                    )
                    source_track_id = transformation_pick["track_id"]
                    source_step_num = transformation_pick["source_step_num"]
                    transition = transformation_pick["transition"]
                else:
                    track_id, best_score = cls._best_track_for_equation(
                        eq,
                        track_tails,
                        solved_var=solved_var,
                        solved_rhs=solved_rhs,
                    )
                    assignment_mode = "fallback_similarity"
                    source_track_id = track_id
                    source_step_num = track_tails.get(track_id, {}).get("step_num")
                    if best_score < new_track_min_score:
                        track_id = next_track_id
                        next_track_id += 1
                        assignment_mode = "new_track"
                        source_track_id = None
                        source_step_num = None
                fallback_margin = (
                    (best_score - new_track_min_score)
                    if assignment_mode == "fallback_similarity"
                    else None
                )

            track_id, assignment_mode = cls._apply_single_variable_track_rule(
                eq,
                track_id,
                assignment_mode,
                tracks_by_track_id,
                track_tails,
                assigned_records,
            )
            if track_id >= next_track_id:
                next_track_id = track_id + 1

            if assignment_mode == "fallback_similarity":
                fallback_warning_step_nums.append(record["step_num"])

            if assignment_mode == "fallback_similarity" and source_track_id is None:
                source_track_id = track_id
                source_step_num = track_tails.get(track_id, {}).get("step_num")

            if assignment_mode == "single_variable_rule":
                source_track_id = track_id
                source_step_num = track_tails.get(track_id, {}).get("step_num")

            if transition is not None:
                transition_payload = {
                    "validity": transition.validity,
                    "logical": transition.logical,
                    "equivalent": transition.equivalent,
                    "operation_type": transition.operation_type,
                    "desc_logic": transition.desc_logic,
                }
            else:
                transition_payload = None

            confidence = cls._assignment_confidence_payload(
                assignment_mode=assignment_mode,
                transition=transition,
                source_step_num=source_step_num,
                fallback_margin=fallback_margin,
            )

            step_num = record["step_num"]
            track_assignment_by_step_num[step_num] = {
                "mode": assignment_mode,
                "step_num": step_num,
                "track_id": track_id,
                "source_track_id": source_track_id,
                "source_step_num": source_step_num,
                "invalid_pattern": invalid_pattern_meta,
                "fallback_warning": bool(assignment_mode == "fallback_similarity"),
                "warning_message": (
                    "No identifiable transformation source; used equation similarity fallback."
                    if assignment_mode == "fallback_similarity"
                    else None
                ),
                "transition": transition_payload,
                "confidence_score": confidence["score"],
                "confidence_level": confidence["level"],
                "confidence_reasons": confidence["reasons"],
            }
            track_by_step_num[step_num] = track_id
            tracks_by_track_id.setdefault(track_id, []).append(step_num)
            track_tails[track_id] = record
            assigned_records.append(
                {
                    "step_num": step_num,
                    "track_id": track_id,
                    "equation": eq,
                }
            )

        track_prev = {}
        track_next = {}
        for _, step_nums in tracks_by_track_id.items():
            for i, step_num in enumerate(step_nums):
                track_prev[step_num] = step_nums[i - 1] if i > 0 else None
                track_next[step_num] = step_nums[i + 1] if i < len(step_nums) - 1 else None

        first_step_num_by_track = {
            track_id: nums[0] for track_id, nums in tracks_by_track_id.items() if nums
        }

        step_by_num = {s["step_num"]: s for s in equation_steps}
        derived_events_by_step_num = {}
        sorted_nums = sorted(step_by_num.keys())
        for step_num in sorted_nums:
            track_id = track_by_step_num.get(step_num)
            if first_step_num_by_track.get(track_id) != step_num:
                continue

            latest_by_track = {}
            for prev_num in sorted_nums:
                if prev_num >= step_num:
                    break
                prev_track = track_by_step_num.get(prev_num)
                if prev_track is None or prev_track == track_id:
                    continue
                latest_by_track[prev_track] = prev_num

            source_step_nums = sorted(latest_by_track.values())
            if len(source_step_nums) < 2:
                continue
            source_step_nums = source_step_nums[-2:]
            source_equations = [step_by_num[n]["raw_step"] for n in source_step_nums]
            label = (
                f"{source_equations[0]} ; {source_equations[1]} -> "
                f"{step_by_num[step_num]['raw_step']}"
            )
            derived_events_by_step_num[step_num] = {
                "derived_step_num": step_num,
                "derived_track_id": track_id,
                "source_step_nums": source_step_nums,
                "source_equations": source_equations,
                "label": label,
            }

        forward_lookup_by_edge = {}
        for i in range(len(equation_steps) - 1):
            cur = equation_steps[i]
            nxt = equation_steps[i + 1]
            edge_key = (cur["step_num"], nxt["step_num"])

            if nxt["step_num"] in derived_events_by_step_num:
                evt = derived_events_by_step_num[nxt["step_num"]]
                forward_lookup_by_edge[edge_key] = {
                    "mode": "new_track_start",
                    "derived_step_num": evt["derived_step_num"],
                    "source_step_nums": list(evt["source_step_nums"]),
                    "source_equations": list(evt["source_equations"]),
                    "label": evt["label"],
                }
                continue

            for derived_step_num, evt in sorted(derived_events_by_step_num.items()):
                if derived_step_num <= nxt["step_num"]:
                    continue
                src_eqs = set(evt["source_equations"])
                if cur["raw_step"] in src_eqs or nxt["raw_step"] in src_eqs:
                    forward_lookup_by_edge[edge_key] = {
                        "mode": "forward_lookup",
                        "derived_step_num": evt["derived_step_num"],
                        "source_step_nums": list(evt["source_step_nums"]),
                        "source_equations": list(evt["source_equations"]),
                        "label": evt["label"],
                    }
                    break

        invalid_derived_edge_labels = cls._infer_bad_derived_edges(
            step_by_num, derived_events_by_step_num
        )
        inferred_assignment_edge_labels = cls._infer_assignment_mismatch_edges(step_by_num)

        return {
            "track_by_step_num": track_by_step_num,
            "track_prev_step_num_by_step_num": track_prev,
            "track_next_step_num_by_step_num": track_next,
            "tracks_by_track_id": tracks_by_track_id,
            "first_step_num_by_track": first_step_num_by_track,
            "derived_events_by_step_num": derived_events_by_step_num,
            "forward_lookup_attribution_by_edge": forward_lookup_by_edge,
            "invalid_derived_edge_labels": invalid_derived_edge_labels,
            "inferred_assignment_edge_labels": inferred_assignment_edge_labels,
            "track_assignment_by_step_num": track_assignment_by_step_num,
            "fallback_warning_step_nums": sorted(set(fallback_warning_step_nums)),
        }

    @staticmethod
    def _single_variable_assignment(equation):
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

    @staticmethod
    def system_single_variable_assignment(equation):
        """Public helper used by higher layers for substitution-oriented checks."""
        return SystemOfEquations._single_variable_assignment(equation)

    @classmethod
    def _infer_assignment_mismatch_edges(cls, step_by_num):
        inferred = []
        assignment_by_var = {}
        assignment_step_by_var = {}
        seen_labels = set()
        sorted_steps = [step_by_num[n] for n in sorted(step_by_num.keys())]

        for step in sorted_steps:
            eq = step.get("equation")
            if eq is None:
                continue

            solved_assignment = cls._single_variable_assignment(eq)
            if solved_assignment is None:
                continue

            cur_num = step.get("step_num")
            var_name, value_expr = solved_assignment
            assignment_by_var[var_name] = value_expr
            assignment_step_by_var[var_name] = step

            has_symbolic_relation_for_var = False
            for prior in sorted_steps:
                prior_num = prior.get("step_num")
                if (
                    prior_num is None
                    or cur_num is None
                    or prior_num >= cur_num
                    or prior.get("equation") is None
                ):
                    continue
                prior_assign = cls._single_variable_assignment(prior["equation"])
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

            for prior in sorted_steps:
                prior_num = prior.get("step_num")
                prior_eq = prior.get("equation")
                if (
                    prior_num is None
                    or cur_num is None
                    or prior_num >= cur_num
                    or prior_eq is None
                ):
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
                    residual = simplify(
                        prior_eq.lhs.subs(subs_map) - prior_eq.rhs.subs(subs_map)
                    )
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

                label = (
                    f"{prior['raw_step']} ; {other_assignment_step['raw_step']} -> "
                    f"{step['raw_step']}"
                )
                if label not in seen_labels:
                    inferred.append(label)
                    seen_labels.add(label)
                break
        return inferred

    @classmethod
    def _infer_bad_derived_edges(cls, step_by_num, derived_events_by_step_num):
        inferred = []
        if not derived_events_by_step_num:
            return inferred

        for _, event in sorted(derived_events_by_step_num.items()):
            source_nums = event.get("source_step_nums", [])
            if len(source_nums) != 2:
                continue

            source_steps = [step_by_num.get(n) for n in source_nums]
            if any(s is None or s.get("equation") is None for s in source_steps):
                continue

            derived_step = step_by_num.get(event.get("derived_step_num"))
            if derived_step is None or derived_step.get("equation") is None:
                continue

            src_eq_a = source_steps[0]["equation"]
            src_eq_b = source_steps[1]["equation"]
            derived_eq = derived_step["equation"]
            if (
                len(getattr(src_eq_a, "vars", set()) or set()) < 2
                or len(getattr(src_eq_b, "vars", set()) or set()) < 2
            ):
                # substitution / elimination steps use a single-variable line; combining
                # those with two-variable rows is not a same-step elimination combine.
                continue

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

            if not cls._pair_can_be_elimination_step(expr_a, expr_b, all_vars):
                continue

            try:
                derived_expr = simplify(derived_eq.lhs - derived_eq.rhs)
                combo_exprs = [
                    simplify(expr_a + expr_b),
                    simplify(expr_a - expr_b),
                    simplify(-expr_a + expr_b),
                    simplify(-expr_a - expr_b),
                ]
                equivalent = False
                for cand in combo_exprs:
                    if cand == 0:
                        continue
                    if cls._equiv_up_to_scalar_multiple(derived_expr, cand):
                        equivalent = True
                        break
            except Exception:
                equivalent = True

            if not equivalent:
                label = event.get("label")
                if label:
                    inferred.append(label)
        return inferred

    @staticmethod
    def _coeff_linearity_ok(expr, var):
        try:
            p = expr.as_poly(var)
            return p is not None and p.degree() <= 1
        except Exception:
            return False

    @classmethod
    def _pair_can_be_elimination_step(cls, eq_a, eq_b, vars_):
        """
        True if a single addition/subtraction of equations cancels (at least) one variable.
        Covers:
        - opposing coefficients → eq_a + eq_b cancels that variable
        - equal coefficients → eq_a - eq_b cancels that variable
        """
        for v in vars_:
            if not (cls._coeff_linearity_ok(eq_a, v) and cls._coeff_linearity_ok(eq_b, v)):
                continue
            try:
                coeff_a = simplify(eq_a.coeff(v))
                coeff_b = simplify(eq_b.coeff(v))
                if coeff_a == 0 or coeff_b == 0:
                    continue
                if simplify(coeff_a + coeff_b) == 0:
                    return True
                if simplify(coeff_a - coeff_b) == 0:
                    return True
            except Exception:
                continue
        return False

    @staticmethod
    def _equiv_up_to_scalar_multiple(e1, e2):
        try:
            if simplify(e1 - e2) == 0:
                return True
            if simplify(e1 + e2) == 0:
                return True
            if simplify(e2) == 0:
                return simplify(e1) == 0
            q = simplify(e1 / e2)
            return not q.free_symbols
        except Exception:
            return False

    @classmethod
    def _best_track_from_transformations(cls, equation, track_tails):
        top_k = 2
        cheap_candidates = []
        for track_id, tail_record in track_tails.items():
            tail_eq = tail_record.get("equation")
            if tail_eq is None:
                continue
            cheap_score = cls._score_equation_similarity(equation, tail_eq)
            cheap_candidates.append((cheap_score, track_id, tail_record))

        if not cheap_candidates:
            return None

        cheap_candidates.sort(reverse=True, key=lambda t: t[0])
        shortlisted = cheap_candidates[:top_k]
        if shortlisted and shortlisted[0][0] < 0:
            # When no candidate even shares useful structure, skip expensive
            # transition analysis and let similarity/new-track path decide.
            return None

        ranked = []
        for idx, (_, track_id, tail_record) in enumerate(shortlisted):
            tail_eq = tail_record.get("equation")
            if tail_eq is None:
                continue
            transition = TransitionCacheService.get_or_compute_soe_eq_transition(
                tail_eq,
                equation,
                lambda: analyze_equation_transition(tail_eq, equation),
            )
            if transition is None:
                continue
            identifiable = bool(
                transition.equivalent
                or transition.operation_type
                or transition.desc_logic
            )
            if not identifiable:
                continue
            # Track continuation should only use equation-to-equation transitions
            # that preserve equivalence. "logical but invalid" often indicates a
            # cross-equation strategy jump (e.g., substitution into another line),
            # which should start a derived track instead.
            if transition.validity is not True and transition.equivalent is not True:
                continue

            ranked.append(
                (
                    1 if transition.validity is True else 0,
                    1 if transition.logical is True else 0,
                    1 if transition.equivalent else 0,
                    1 if transition.operation_type else 0,
                    idx,
                    track_id,
                    transition,
                    tail_record.get("step_num"),
                )
            )

        if ranked:
            ranked.sort()
            best = ranked[-1]
            return {
                "track_id": best[5],
                "transition": best[6],
                "source_step_num": best[7],
            }

        # Phase 2: unary invalid-but-logical patterns. Only accept a unique top score
        # among all track tails (ambiguous ties → None so similarity fallback runs).
        pattern_rows = []
        for track_id, tail_record in track_tails.items():
            tail_eq = tail_record.get("equation")
            if tail_eq is None:
                continue
            transition = TransitionCacheService.get_or_compute_soe_eq_transition(
                tail_eq,
                equation,
                lambda: analyze_equation_transition(tail_eq, equation),
            )
            if transition is None:
                continue
            p_score, p_id, p_label = best_unary_invalid_pattern_match(tail_eq, equation)
            if p_score <= 0:
                continue
            pattern_rows.append(
                {
                    "score": p_score,
                    "track_id": track_id,
                    "tail_record": tail_record,
                    "transition": transition,
                    "pattern_id": p_id,
                    "pattern_label": p_label,
                }
            )

        if not pattern_rows:
            return None

        max_score = max(r["score"] for r in pattern_rows)
        winners = [r for r in pattern_rows if r["score"] == max_score]
        if len(winners) != 1:
            return None

        w = winners[0]
        return {
            "track_id": w["track_id"],
            "transition": w["transition"],
            "source_step_num": w["tail_record"].get("step_num"),
            "invalid_pattern": {
                "id": w["pattern_id"],
                "label": w["pattern_label"],
                "score": w["score"],
            },
        }

    @classmethod
    def _apply_single_variable_track_rule(
        cls,
        equation,
        candidate_track_id,
        assignment_mode,
        tracks_by_track_id,
        track_tails,
        assigned_records,
    ):
        target_var = cls._single_variable_assignment_var(equation)
        if target_var is None:
            return candidate_track_id, assignment_mode

        reference_vars = cls._reference_vars_from_base_records(assigned_records, track_tails)
        if len(reference_vars) < 2 or target_var not in reference_vars:
            return candidate_track_id, assignment_mode

        track3_var = cls._single_variable_var_for_track(3, track_tails)
        if track3_var is None:
            prior_single_var = cls._first_single_variable_from_track_history(
                assigned_records, reference_vars
            )
            track3_var = prior_single_var if prior_single_var is not None else target_var
            if target_var == track3_var:
                return 3, "single_variable_rule"
            if 4 not in tracks_by_track_id:
                return 4, "single_variable_rule"

        if target_var == track3_var:
            return 3, "single_variable_rule"
        if target_var in reference_vars and target_var != track3_var:
            return 4, "single_variable_rule"

        return candidate_track_id, assignment_mode

    @staticmethod
    def _single_variable_assignment_var(eq):
        try:
            if len(getattr(eq, "vars", set())) != 1:
                return None
            var = next(iter(eq.vars))
            if simplify(eq.lhs - var) == 0:
                return str(var)
            if simplify(eq.rhs - var) == 0:
                return str(var)
        except Exception:
            return None
        return None

    @classmethod
    def _single_variable_var_for_track(cls, track_id, track_tails):
        tail_record = track_tails.get(track_id)
        if tail_record is None:
            return None
        tail_eq = tail_record.get("equation")
        if tail_eq is None:
            return None
        return cls._single_variable_assignment_var(tail_eq)

    @staticmethod
    def _reference_vars_from_base_records(assigned_records, track_tails):
        """
        Determine the primary variable pair from the first two substantive
        equations observed in chronological history. Falls back to current tails
        for tracks 1 and 2 when history is sparse.
        """
        vars_union = []
        base_equations = []
        for rec in sorted(assigned_records, key=lambda r: r["step_num"]):
            eq = rec.get("equation")
            if eq is None:
                continue
            base_equations.append(eq)
            if len(base_equations) >= 2:
                break

        if len(base_equations) < 2:
            for track_id in (1, 2):
                tail_record = track_tails.get(track_id)
                if tail_record is None:
                    continue
                tail_eq = tail_record.get("equation")
                if tail_eq is None:
                    continue
                base_equations.append(tail_eq)
                if len(base_equations) >= 2:
                    break

        for eq in base_equations:
            for sym in sorted(getattr(eq, "vars", set()), key=lambda s: str(s)):
                name = str(sym)
                if name not in vars_union:
                    vars_union.append(name)
                if len(vars_union) >= 2:
                    return vars_union
        return vars_union

    @classmethod
    def _first_single_variable_from_track_history(
        cls, assigned_records, reference_vars
    ):
        for rec in sorted(assigned_records, key=lambda r: r["step_num"]):
            eq = rec.get("equation")
            if eq is None:
                continue
            var_name = cls._single_variable_assignment_var(eq)
            if var_name is not None and var_name in reference_vars:
                return var_name
        return None

    @classmethod
    def _best_track_for_equation(cls, equation, track_tails, solved_var=None, solved_rhs=None):
        best_track_id = None
        best_score = -10**9
        for track_id, tail_record in track_tails.items():
            score = cls._score_equation_similarity(equation, tail_record["equation"])
            if solved_var is not None and solved_rhs is not None:
                rhs_candidate = cls._isolated_rhs_for_var(
                    tail_record["equation"], solved_var
                )
                if rhs_candidate is not None:
                    try:
                        diff = simplify(rhs_candidate - solved_rhs)
                        if diff == 0:
                            score += 8
                        elif len(getattr(diff, "free_symbols", set())) == 0:
                            # same solved variable, close affine form, constant-only
                            # offset (useful for incorrect but related isolation).
                            score += 4
                    except Exception:
                        pass
            # Tie-break toward the most recently seen track (later tails appear
            # later in insertion order), which better matches step chronology.
            if score >= best_score:
                best_score = score
                best_track_id = track_id
        return best_track_id, best_score

    @staticmethod
    def _assignment_confidence_payload(
        assignment_mode, transition, source_step_num, fallback_margin
    ):
        score = 50
        reasons = []

        if assignment_mode == "transformation":
            score += 35
            reasons.append("identified equation transformation source")
        elif assignment_mode == "invalid_pattern_match":
            score += 30
            reasons.append("unary invalid-transform pattern matched (structured attribution)")
        elif assignment_mode == "fallback_similarity":
            score -= 25
            reasons.append("used similarity fallback attribution")
        elif assignment_mode == "single_variable_rule":
            score += 5
            reasons.append("used deterministic single-variable track rule")
        elif assignment_mode == "new_track":
            reasons.append("started new track")

        if transition is not None:
            if transition.validity is True:
                score += 15
                reasons.append("transition marked valid")
            if transition.logical is True:
                score += 10
                reasons.append("transition marked logical")
            if transition.operation_type:
                score += 10
                reasons.append("detected explicit operation")
            if transition.equivalent:
                score += 5
                reasons.append("equivalent equation edge")
            if transition.error_message:
                score -= 10
                reasons.append("transition analyzer reported parse/error path")

        if source_step_num is None and assignment_mode != "new_track":
            score -= 20
            reasons.append("missing explicit source step")

        if fallback_margin is not None:
            if fallback_margin <= 0:
                score -= 15
                reasons.append("fallback similarity near threshold")
            elif fallback_margin <= 2:
                score -= 8
                reasons.append("fallback similarity weakly above threshold")

        score = max(0, min(100, score))
        if score >= 75:
            level = "high"
        elif score >= 45:
            level = "medium"
        else:
            level = "low"

        return {"score": score, "level": level, "reasons": reasons}

    @staticmethod
    def _symbolic_solved_form_signature(eq):
        """
        Return (var_symbol, rhs_expr) for symbolic solved-form lines like y=x-1.
        Ignore numeric solved lines like y=3 to avoid over-biasing later steps.
        """
        try:
            if eq.lhs in eq.vars and len(eq.lhs.free_symbols) == 1:
                rhs = eq.rhs
                if len(getattr(rhs, "free_symbols", set())) > 0:
                    return eq.lhs, rhs
            if eq.rhs in eq.vars and len(eq.rhs.free_symbols) == 1:
                rhs = eq.lhs
                if len(getattr(rhs, "free_symbols", set())) > 0:
                    return eq.rhs, rhs
        except Exception:
            return None, None
        return None, None

    @staticmethod
    def _isolated_rhs_for_var(eq, target_var):
        """
        Best-effort linear isolation of target_var from equation.
        Returns expression for target_var, or None if unsupported.
        """
        try:
            expr = simplify(eq.lhs - eq.rhs)
            coeff = simplify(expr.coeff(target_var))
            if coeff == 0:
                return None
            remainder = simplify(expr - coeff * target_var)
            return simplify(-remainder / coeff)
        except Exception:
            return None

    @staticmethod
    def _score_equation_similarity(eq_a, eq_b):
        score = 0
        if eq_a.vars == eq_b.vars:
            score += 3
        elif eq_a.vars.intersection(eq_b.vars):
            score += 1
        else:
            score -= 3

        try:
            if simplify(eq_a.lhs - eq_b.lhs) == 0:
                score += 1
            if simplify(eq_a.rhs - eq_b.rhs) == 0:
                score += 1
        except Exception:
            pass
        return score

    def is_equivalent_to(self, other):
        return self.solution_sets_match(other)

    def analyze_transition_to(self, next_system, matched_equation_pairs=None):
        """
        Analyze one system step transition.

        Layer 2 combines:
        - system-level validity (solution set),
        - strategy heuristics,
        - layer-1 EquationTransitionResult for each matched equation pair.

        matched_equation_pairs:
            Optional list of (Equation, Equation) from prior to next snapshot.
            If omitted, pairs are index-aligned when lengths match.

        Returns a dict with:
            validity: True | False | None
            strategy_hint: "substitution" | "elimination" | "unknown"
            details: dict (includes equation_transitions, attribution hint)
        """
        mode_transition = self._mode_transition(next_system)
        validity = self.solution_sets_match(next_system)
        solved_term_candidates = self._solved_term_candidates()
        substitution = self._looks_like_substitution_transition(
            next_system, solved_term_candidates=solved_term_candidates
        )
        deferred_substitution = self._has_deferred_substitution(
            next_system, solved_term_candidates=solved_term_candidates
        )
        elimination = self._looks_like_elimination_transition(next_system)

        equation_transitions = self._equation_transition_results(
            next_system, matched_equation_pairs
        )
        elimination_from_ops = self._elimination_signal_from_operations(
            equation_transitions
        )
        if elimination_from_ops:
            elimination = True

        if substitution:
            strategy = "substitution"
        elif elimination:
            strategy = "elimination"
        elif mode_transition["to_mode"] == "single_equation":
            strategy = "reduce_to_single_equation"
        else:
            strategy = "unknown"

        any_equation_rewrite_issue = any(
            r.likely_equation_rewrite_issue for r in equation_transitions
        )
        strategy_signal = substitution or elimination
        attribution = self._attribution_hint(
            any_equation_rewrite_issue, strategy_signal
        )

        return {
            "validity": validity,
            "strategy_hint": strategy,
            "details": {
                "from_mode": mode_transition["from_mode"],
                "to_mode": mode_transition["to_mode"],
                "mode_switched": mode_transition["switched"],
                "phase_transition": (
                    "system_to_single_equation"
                    if mode_transition["from_mode"] == "system"
                    and mode_transition["to_mode"] == "single_equation"
                    else None
                ),
                "substitution_signal": substitution,
                "deferred_substitution_signal": deferred_substitution,
                "elimination_signal": elimination,
                "elimination_from_operation_layer": elimination_from_ops,
                "equation_transitions": [r.to_dict() for r in equation_transitions],
                "any_equation_rewrite_issue": any_equation_rewrite_issue,
                "attribution_hint": attribution,
            },
        }

    def _equation_transition_results(self, next_system, matched_equation_pairs=None):
        if matched_equation_pairs is not None:
            pairs = matched_equation_pairs
        else:
            if len(self.equations) != len(next_system.equations):
                return []
            pairs = list(zip(self.equations, next_system.equations))

        results = []
        for eq_a, eq_b in pairs:
            if eq_a is None or eq_b is None:
                continue
            results.append(analyze_equation_transition(eq_a, eq_b))
        return results

    def _elimination_signal_from_operations(self, equation_transitions):
        """
        Heuristic for elimination setup should be conservative:
        - do NOT treat add_term alone as elimination (often substitution prep),
        - look for scaling operations (multiply/divide) across multiple equation
          transitions, which more strongly indicates elimination setup.
        """
        if len(equation_transitions) < 2:
            return False

        op_types = [r.operation_type for r in equation_transitions if r.operation_type]
        scaling_ops = [op for op in op_types if op in {"multiply", "divide"}]

        # Require at least two scaling operations in the same system transition;
        # this approximates "scaled equations to align coefficients before canceling".
        if len(scaling_ops) >= 2:
            return True

        return False

    def _attribution_hint(self, any_equation_rewrite_issue, strategy_signal):
        if any_equation_rewrite_issue and strategy_signal:
            return "mixed"
        if any_equation_rewrite_issue:
            return "equation_rewrite"
        if strategy_signal:
            return "strategy"
        return "unknown"

    def solution_sets_match(self, other):
        """
        Return:
            True  -> same solved system (best-effort solve comparison)
            False -> different solved system
            None  -> undecidable by current solver path
        """
        if self.mode == "single_equation" or other.mode == "single_equation":
            # Once the system collapses to one equation, exact system-level
            # equivalence is not directly comparable here.
            return None

        if len(self.equations) != len(other.equations):
            return False

        sig_a = self._solution_signature()
        sig_b = other._solution_signature()
        if sig_a is not None and sig_b is not None:
            return sig_a == sig_b

        # Fallback: exact pairwise equivalence up to permutation.
        # This is conservative and misses some valid transformations.
        return self._pairwise_equivalent_up_to_permutation(other)

    def _solution_signature(self):
        if self._solution_signature_cache is not None:
            return self._solution_signature_cache
        try:
            system_equations = [eq.sympy_equation for eq in self.equations]
            all_vars = sorted(
                set().union(*(eq.vars for eq in self.equations)),
                key=lambda s: str(s),
            )
            solved = solve(system_equations, all_vars, dict=True)
            normalized = []
            for soln in solved:
                items = tuple(sorted((str(k), str(v)) for k, v in soln.items()))
                normalized.append(items)
            self._solution_signature_cache = tuple(sorted(normalized))
            return self._solution_signature_cache
        except Exception:
            return None

    def _pairwise_equivalent_up_to_permutation(self, other):
        unmatched = list(other.equations)
        for eq_a in self.equations:
            match_i = None
            for i, eq_b in enumerate(unmatched):
                try:
                    if eq_a.is_equivalent_to(eq_b):
                        match_i = i
                        break
                except Exception:
                    continue
            if match_i is None:
                return None
            unmatched.pop(match_i)
        return True

    def _looks_like_substitution_transition(self, next_system, solved_term_candidates=None):
        solved_vars = self._variables_solved_for_in_any_equation()
        if solved_term_candidates is None:
            solved_term_candidates = self._solved_term_candidates()
        if not solved_vars and not solved_term_candidates:
            return False

        # Substitution usually reduces appearance of at least one solved variable
        # in some other equation in the next system snapshot.
        for var in solved_vars:
            if self._var_occurrence_count(var) > next_system._var_occurrence_count(var):
                return True

        # Support substitutions of isolated non-unit terms (e.g., 2x = 8-4y then
        # substitute into another equation containing 2x).
        #
        # Important: only count disappearance from dependent equations, not from
        # the source equation itself. This avoids false positives for algebraic
        # simplification like 2x = 4y+8 -> x = 2y+4 before substitution is used.
        for candidate in solved_term_candidates:
            term = candidate["term"]
            for dep_idx in candidate["dependent_indices"]:
                if dep_idx >= len(next_system.equations):
                    continue
                before = self._term_occurrence_count_in_equation(
                    self.equations[dep_idx], term
                )
                after = self._term_occurrence_count_in_equation(
                    next_system.equations[dep_idx], term
                )
                if before > after:
                    return True
        return False

    def _mode_transition(self, next_system):
        return {
            "from_mode": self.mode,
            "to_mode": next_system.mode,
            "switched": self.mode != next_system.mode,
        }

    def _variables_solved_for_in_any_equation(self):
        solved_vars = set()
        for eq in self.equations:
            for var in eq.vars:
                try:
                    if eq.determine_if_solved_for_variable(var):
                        solved_vars.add(var)
                except Exception:
                    continue
        return solved_vars

    def _solved_term_candidates(self):
        """
        Build substitution candidates of the form:
            {
                "term": <sympy term>,
                "source_index": i,            # equation solved for this term
                "dependent_indices": [j, ...] # other equations containing term
            }
        """
        candidates = []
        seen = set()

        for i, source_eq in enumerate(self.equations):
            for j, other_eq in enumerate(self.equations):
                if i == j:
                    continue
                for term in other_eq.terms_lhs + other_eq.terms_rhs:
                    try:
                        if not source_eq.determine_if_solved_for_term(term):
                            continue
                    except Exception:
                        continue

                    key = (str(term), i)
                    if key in seen:
                        for c in candidates:
                            if c["source_index"] == i and str(c["term"]) == str(term):
                                if j not in c["dependent_indices"]:
                                    c["dependent_indices"].append(j)
                                break
                        continue

                    seen.add(key)
                    candidates.append(
                        {
                            "term": term,
                            "source_index": i,
                            "dependent_indices": [j],
                        }
                    )
        return candidates

    def _looks_like_elimination_transition(self, next_system):
        candidate_vars = self._elimination_candidate_vars()
        if not candidate_vars:
            return False

        # Elimination signal: a candidate variable disappears from one or more equations.
        for var in candidate_vars:
            if self._var_equation_presence_count(var) > next_system._var_equation_presence_count(var):
                return True
        return False

    def _elimination_candidate_vars(self):
        """
        Simple first-pass heuristic:
        a variable is an elimination candidate if terms involving that variable
        appear in at least two different equations.
        """
        vars_by_equation = [eq.vars for eq in self.equations]
        counts = {}
        for varset in vars_by_equation:
            for var in varset:
                counts[var] = counts.get(var, 0) + 1
        return {var for var, count in counts.items() if count >= 2}

    def _var_occurrence_count(self, var):
        total = 0
        for eq in self.equations:
            for term in eq.terms_lhs + eq.terms_rhs:
                if var in term.free_symbols:
                    total += 1
        return total

    def _var_equation_presence_count(self, var):
        total = 0
        for eq in self.equations:
            if var in eq.vars:
                total += 1
        return total

    def _term_occurrence_count_in_equation(self, equation, target_term):
        total = 0
        for term in equation.terms_lhs + equation.terms_rhs:
            try:
                if simplify(term - target_term) == 0:
                    total += 1
            except Exception:
                continue
        return total

    def _has_deferred_substitution(self, next_system, solved_term_candidates=None):
        """
        Efficiency signal:
        - a solved-for-term candidate exists, but
        - substitution is not yet applied in dependent equation(s).
        """
        if solved_term_candidates is None:
            solved_term_candidates = self._solved_term_candidates()
        if not solved_term_candidates:
            return False

        if self._looks_like_substitution_transition(
            next_system, solved_term_candidates=solved_term_candidates
        ):
            return False

        for candidate in solved_term_candidates:
            term = candidate["term"]
            for dep_idx in candidate["dependent_indices"]:
                if dep_idx >= len(next_system.equations):
                    continue
                after = self._term_occurrence_count_in_equation(
                    next_system.equations[dep_idx], term
                )
                if after > 0:
                    return True
        return False

    @classmethod
    def clear_all_cache_scopes(cls):
        """Clear every TransitionCacheService scope (all namespaces, all scope keys)."""
        TransitionCacheService.clear_all_scopes()

    @classmethod
    def set_active_cache_scope(cls, scope_key):
        """Set the active TransitionCacheService scope (e.g. per test run or per section)."""
        TransitionCacheService.set_active_scope(scope_key)

    @classmethod
    def cache_stats_for_scope(cls, scope_key=None):
        """
        Aggregate TransitionCacheService stats across the namespaces this class drives
        (soe_equation_transition, linear_equation_transition, linear_expression_transition)
        for the given scope (defaults to the active scope).
        """
        namespaces = (
            "soe_equation_transition",
            "linear_equation_transition",
            "linear_expression_transition",
        )
        totals = {"hits": 0, "misses": 0, "evictions": 0, "size": 0}
        by_namespace = {}
        for namespace in namespaces:
            stats = TransitionCacheService.cache_stats(namespace, scope_key)
            by_namespace[namespace] = stats
            totals["hits"] += stats["hits"]
            totals["misses"] += stats["misses"]
            totals["evictions"] += stats["evictions"]
            totals["size"] += stats["size"]
        totals["scope"] = scope_key or TransitionCacheService.get_active_scope()
        totals["by_namespace"] = by_namespace
        return totals

    def __str__(self):
        return self.system_str
