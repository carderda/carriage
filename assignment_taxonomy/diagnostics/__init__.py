"""Problem diagnostics for canonical expectation matching and dev tooling."""

from assignment_taxonomy.diagnostics.canonical_expectation_diagnostics import (
    normalize_expected_edges,
    print_canonical_expectation_diagnostics,
    print_equation_expectation_diagnostics,
)
from assignment_taxonomy.diagnostics.canonical_expectations_loader import (
    expectations_dict_for_section,
    load_expectations_by_section_basename,
    load_expectations_by_task,
    load_system_inefficiency,
)
from assignment_taxonomy.diagnostics.problem_diagnostics import ProblemDiagnostics

__all__ = [
    "ProblemDiagnostics",
    "expectations_dict_for_section",
    "load_expectations_by_section_basename",
    "load_expectations_by_task",
    "load_system_inefficiency",
    "normalize_expected_edges",
    "print_canonical_expectation_diagnostics",
    "print_equation_expectation_diagnostics",
]
