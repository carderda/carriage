import re

from math_engine.Equation import Equation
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
        if len(self.equations) < 2:
            raise ValueError("SYSTEM MUST CONTAIN AT LEAST TWO EQUATIONS")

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
        validity = self.solution_sets_match(next_system)
        substitution = self._looks_like_substitution_transition(next_system)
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
                "substitution_signal": substitution,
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
        Heuristic: multiple add_term / multiply on equation-line work often aligns
        with elimination setup (scaling / adding to cancel).
        """
        if len(equation_transitions) < 2:
            return False
        op_types = {r.operation_type for r in equation_transitions if r.operation_type}
        interesting = op_types.intersection({"add_term", "multiply", "divide"})
        return len(interesting) >= 1 and len(equation_transitions) >= 2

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
            return tuple(sorted(normalized))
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

    def _looks_like_substitution_transition(self, next_system):
        solved_vars = self._variables_solved_for_in_any_equation()
        if not solved_vars:
            return False

        # Substitution usually reduces appearance of at least one solved variable
        # in some other equation in the next system snapshot.
        for var in solved_vars:
            if self._var_occurrence_count(var) > next_system._var_occurrence_count(var):
                return True
        return False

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

    def __str__(self):
        return self.system_str
