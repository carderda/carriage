"""Print expected-vs-detected canonical diagnostics for fixture section exports."""

from __future__ import annotations

from typing import Any, Dict, List

from assignment_taxonomy.diagnostics.canonical_expectations_loader import (
    expectations_dict_for_section,
)


def normalize_expected_edges(expected: Any) -> Dict[str, List[str]]:
    """
    Backward-compatible expectation parser.

    Supported formats:
    - list[str]  (legacy): full expected edge set
    - dict:
        {
          "first causal": [ ... ],
          "downstream": [ ... ]
        }
    """
    if expected is None:
        return {"all": [], "first causal": [], "downstream": []}

    if isinstance(expected, dict):
        first_causal = list(expected.get("first causal", []) or [])
        downstream = list(expected.get("downstream", []) or [])
        return {
            "all": first_causal + downstream,
            "first causal": first_causal,
            "downstream": downstream,
        }

    expected_list = list(expected)
    return {"all": expected_list, "first causal": [], "downstream": []}


def print_canonical_expectation_diagnostics(gradebook, debug_system: bool = False) -> None:
    """
    Print an expected-vs-detected comparison for canonical section data.

    Expectations load from ``data/canonical_expectations/``: file-specific
    ``by_file/<stem>.json`` overrides ``by_task/<task_kind>.json``.
    """
    print("\n=== CANONICAL TASK CHECK (expected vs detected) ===")
    total = 0
    exact_matches = 0
    missed_total = 0
    false_positive_total = 0
    total_mistakes_identified = 0

    section_filename = getattr(gradebook, "filename", None)

    for class_hour, classroom in gradebook.classrooms.items():
        print(f"\n[{class_hour}]")
        for student in classroom.students:
            for assignment in student.assignments:
                for problem_num, problem in assignment.problems:
                    tk = problem.task_kind or "unknown"
                    expectations = expectations_dict_for_section(section_filename, tk)
                    key = (assignment.name, problem_num)
                    expected_raw = expectations.get(key)
                    if expected_raw is None:
                        continue

                    detected_display = []
                    for step in problem.processed_mistakes:
                        detected_display.append(
                            problem.diagnostic_transition_display_for_step(step)
                        )
                    if tk == "solve_system_of_equations":
                        detected_display.extend(
                            problem.diagnostic_inferred_system_mistake_edges()
                        )

                    detected_by_role = problem.diagnostic_detected_mistake_edges_by_role()
                    expected_parsed = normalize_expected_edges(expected_raw)
                    expected = expected_parsed["all"]

                    expected_set = set(expected)
                    detected_set = set(detected_display)
                    missed = sorted(expected_set - detected_set)
                    false_positives = sorted(detected_set - expected_set)
                    is_exact = not missed and not false_positives

                    total += 1
                    if is_exact:
                        exact_matches += 1
                    missed_total += len(missed)
                    false_positive_total += len(false_positives)
                    total_mistakes_identified += len(detected_display)

                    status = "MATCH" if is_exact else "MISMATCH"
                    print(
                        f"- {assignment.name} | Problem {problem_num} "
                        f"[{tk}]: {status}"
                    )
                    print(
                        f"  expected mistakes ({len(expected)}): "
                        f"{expected if expected else ['<none>']}"
                    )
                    print(
                        f"  detected mistakes ({len(detected_display)}): "
                        f"{detected_display if detected_display else ['<none>']}"
                    )

                    if missed:
                        print(f"  MISSED expected mistakes: {missed}")
                    if false_positives:
                        print(f"  FALSE POSITIVE mistakes: {false_positives}")

                    if expected_parsed["first causal"] or expected_parsed["downstream"]:
                        print(
                            "  expected causal/downstream: "
                            f"{expected_parsed['first causal'] if expected_parsed['first causal'] else ['<none>']} / "
                            f"{expected_parsed['downstream'] if expected_parsed['downstream'] else ['<none>']}"
                        )
                        print(
                            "  detected causal/downstream: "
                            f"{detected_by_role['causal'] if detected_by_role['causal'] else ['<none>']} / "
                            f"{detected_by_role['downstream'] if detected_by_role['downstream'] else ['<none>']}"
                        )

                    if not expected and detected_display:
                        print("  NOTE: Correct work was flagged as incorrect.")
                    if expected and not detected_display:
                        print("  NOTE: Expected mistake was not detected.")
                    if debug_system and tk == "solve_system_of_equations" and not is_exact:
                        trace_rows = problem.diagnostic_system_mistake_trace()
                        if trace_rows:
                            print("  system attribution trace:")
                            for row in trace_rows:
                                print(
                                    "    "
                                    f"step {row['step_num']} "
                                    f"(track {row['step_track']} -> {row['next_track']}): "
                                    f"raw='{row['raw_edge']}' | "
                                    f"display='{row['display_edge']}' | "
                                    f"mode={row['attribution_mode']} | "
                                    f"derived_step={row['derived_step_num']} | "
                                    f"sources={row['source_equations'] if row['source_equations'] else ['<none>']}"
                                )

    print("\n=== CANONICAL TASK CHECK SUMMARY ===")
    print(f"pairs checked: {total}")
    print(f"exact matches: {exact_matches}/{total}")
    print(f"missed expected mistakes: {missed_total}")
    print(f"false positive mistakes: {false_positive_total}")
    print(f"total mistakes identified: {total_mistakes_identified}")


def print_equation_expectation_diagnostics(gradebook) -> None:
    """Backward-compatible alias."""
    print_canonical_expectation_diagnostics(gradebook)
