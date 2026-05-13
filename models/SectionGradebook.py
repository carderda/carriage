# CARGO_GG                                                             SectionGradebook

"""
ROLE: Take in class data (from ProcessRawSectionAssignments), & initializes Classroom. 
      Later, it will update Classroom, but because I currently do one entry per run, 
      each run greates fresh Classroom objects from scratch.

      
ATTRIBUTES:
Sections, & Classroom is an attribute of Sections


METHODS:
full_report

NOT DIRECT ATTRIBUTES:


INVARIANTS:
    each Classroom in self.classrooms in the same section (e.g. AlgI)
    len(self.classrooms) >= 1
"""

###############################################################################################

#                                                                               DATA STRUCTURES
# instance of SectionGradebook class of the form:
#
#                          -
#       (Classroom1, Classroom2, ...)
#
#   self.classrooms = dictionary of Classrooms
# 
#   see Classroom.py for info on Classroom


#                                                                                ROLE IN SYSTEM
# Gradebook for classes in the same section; next step is to make Gradebook for all sections (post pilot)


#                                                                         SectionGradebook OWNS
# class SectionGradebook
# class Classroom


#                                                                 SectionGradebook DOES NOT OWN
# 

#                                                                     SectionGradebook OWNED BY
# 

#                                                                                     FUNCTIONS
# 

#                                                                                        ERRORS
# 

#                                                                              DATA FLOW IN/OUT
# in: text files
#   * 
# out: Excel Sheet updated
#   * 


#                                                                                   ASSUMPTIONS
# 

###############################################################################################

import parsing.ProcessRawSectionAssignments as ProcessRawSectionAssignments
from models.Classroom import Classroom
from reporting.ExcelReport import ExcelReport
from assignment_taxonomy.Problem import Problem
import os
import re
import logging
logger = logging.getLogger(__name__)

SECTION_FILE = "data/algI_raw_section_assignments/simplify_expression.txt"
SECTION_ROSTER = "data/algI_roster.txt"

# Pilot teacher rubric: problem number -> task kind
# task kind options:
# - solve_for_variable
# - simplify_expression
# - solve_system_of_equations
PILOT_PROBLEM_TASK_LOOKUP = {}


def infer_task_kind_from_section_filename(filename):
    """
    Optional default for **whole-file drill** exports (e.g. ``solve_for_variable.txt``).

    For a **standard mixed-skill assignment**, do not rely on this: put a
    ``Task: <kind>`` line inside each problem block (parsed in
    ProcessRawSectionAssignments), and/or set :attr:`PILOT_PROBLEM_TASK_LOOKUP`
    with per-problem numbers. Explicit per-problem task (from the file or rubric)
    wins inside :class:`Problem` because it is passed as ``task_kind=``.

    When this function returns a kind, SectionGradebook seeds
    ``Problem.TASK_KIND_BY_NUMBER`` for numbers 1..30 so problems **without**
    an explicit ``Task:`` line still pick up the file default. That would
    conflict with a single file that truly mixes skills **and** omits ``Task:``
    labels—in that case, omit the filename token or use only PILOT / ``Task:``.
    """
    if not filename:
        return None
    base = os.path.basename(filename).lower()
    # Longer / more specific tokens first
    ordered = (
        "solve_system_of_equations",
        "simplify_expression",
        "solve_for_variable",
        "combine_like_terms",
        "binomial_expansion",
        "factor_polynomial",
        "reduce_fraction",
    )
    for kind in ordered:
        if kind in base:
            return kind
    return None


# Canonical expectation set used for fast terminal diagnostics.
# Keyed by (student_name, problem_number) -> expected mistake transitions.
# A transition is represented as "from_step -> to_step".
CANONICAL_EQUATION_EXPECTATIONS = {
    ("Alex Algebra", 1): ["3x+9=24 -> 3x=16"],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): [],
    ("Bob Binomial", 2): ["-2x=8 -> x=4"],
    ("Carol Calculus", 1): ["3x+9=24 -> 3x=14"],
    ("Carol Calculus", 2): ["-2x=8 -> x=5"],
    ("Dave Denominator", 1): ["3x=15 -> x=15"],
    ("Dave Denominator", 2): ["-2x=8 -> x=8"],
    ("Ellie Exponent", 1): ["3x=15 -> x=25"],
    ("Ellie Exponent", 2): ["-2x=8 -> x=-16"],
    ("Amanda Arithmetic", 1): ["3x=15 -> x=3"],
    ("Amanda Arithmetic", 2): ["-8=2x -> x=4"],
    ("Billie Bijection", 1): [],
    ("Billie Bijection", 2): ["-2x=8 -> x=-8"],
    ("Cory Coefficient", 1): ["3x=15 -> x=-5"],
    ("Cory Coefficient", 2): ["-2x=8 -> x=0"],
    ("Andy AlJabr", 1): ["6x=30 -> x=-5"],
    ("Andy AlJabr", 2): ["-2x=8 -> x=6"],
}

# First-step error: addend moved to the other side with the wrong sign
# (e.g. ``5x+3=8`` written as ``5x=3+8``). Pairs with ``equation_one_side_mistakes.txt``.
CANONICAL_EQUATION_ONE_SIDE_MISTAKES_EXPECTATIONS = {
    ("Alex Algebra", 1): ["5x+15=40 -> 5x=15+40"],
    ("Alex Algebra", 2): ["2x+7=21 -> 2x=7+21"],
    ("Bob Binomial", 1): ["4x+8=24 -> 4x=8+24"],
    ("Bob Binomial", 2): ["3x+9=21 -> 3x=9+21"],
    ("Carol Calculus", 1): ["6x+18=48 -> 6x=18+48"],
    ("Carol Calculus", 2): ["2x+9=19 -> 2x=9+19"],
    ("Dave Denominator", 1): ["5x+10=35 -> 5x=10+35"],
    ("Dave Denominator", 2): ["4x+6=26 -> 4x=6+26"],
    ("Ellie Exponent", 1): ["3x+12=30 -> 3x=12+30"],
    ("Ellie Exponent", 2): ["7x+14=49 -> 7x=14+49"],
    ("Amanda Arithmetic", 1): ["2x+10=24 -> 2x=10+24"],
    ("Amanda Arithmetic", 2): ["6x+6=36 -> 6x=6+36"],
    ("Billie Bijection", 1): ["8x+16=48 -> 8x=16+48"],
    ("Billie Bijection", 2): ["5x+20=45 -> 5x=20+45"],
    ("Cory Coefficient", 1): ["4x+12=28 -> 4x=12+28"],
    ("Cory Coefficient", 2): ["9x+9=45 -> 9x=9+45"],
    ("Andy AlJabr", 1): ["3x+21=36 -> 3x=21+36"],
    ("Andy AlJabr", 2): ["5x+5=30 -> 5x=5+30"],
}

# Mixed-skills pilot (see SAMPLE_ASSIGNMENT.txt): same diagnostic shape as single-task fixtures.
CANONICAL_SAMPLE_ASSIGNMENT_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Alex Algebra", 3): [],
    ("Alex Algebra", 4): [],
    ("Alex Algebra", 5): [],
    ("Bob Binomial", 1): ["2(x+1)-3x -> 2x+1-3x"],
    ("Bob Binomial", 2): [],
    ("Bob Binomial", 3): [],
    ("Bob Binomial", 4): [],
    ("Bob Binomial", 5): ["x^2+5x+6 -> (x+6)(x+1)"],
    ("Carol Calculus", 1): [],
    ("Carol Calculus", 2): ["4a+2-a+3 -> 5a+1"],
    ("Carol Calculus", 3): [],
    ("Carol Calculus", 4): [],
    ("Carol Calculus", 5): [],
    ("Dave Denominator", 1): ["2(x+1)-3x -> x+1-3x"],
    ("Dave Denominator", 2): ["4a+2-a+3 -> 5a+5"],
    ("Dave Denominator", 3): ["3x+9=24 -> 3x=24+9"],
    ("Dave Denominator", 4): [],
    ("Dave Denominator", 5): ["x^2+5x+6 -> (x+1)(x+6)"],
    ("Ellie Exponent", 1): [],
    ("Ellie Exponent", 2): [],
    ("Ellie Exponent", 3): ["3x+9=24 -> 3x=16"],
    ("Ellie Exponent", 4): [],
    ("Ellie Exponent", 5): [],
    ("Amanda Arithmetic", 1): ["2x+1-3x -> -x"],
    ("Amanda Arithmetic", 2): ["4a+2-a+3 -> 3a+2"],
    ("Amanda Arithmetic", 3): ["3x+9=24 -> x+9=8"],
    ("Amanda Arithmetic", 4): [r"\frac{4x+8}{4} -> \frac{4x}{4}+8"],
    ("Amanda Arithmetic", 5): ["x^2+5x+6 -> (x+2)(x+4)"],
    ("Billie Bijection", 1): ["2(x+1)-3x -> 2x+2-x"],
    ("Billie Bijection", 2): ["(4a-a)+(2+3) -> 3a+4"],
    ("Billie Bijection", 3): ["3x+9=24 -> 3x=-15"],
    ("Billie Bijection", 4): [r"\frac{4x+8}{4} -> x-2"],
    ("Billie Bijection", 5): ["x^2+5x+6 -> (x-2)(x-3)"],
    ("Cory Coefficient", 1): ["2x+3-3x -> 3"],
    ("Cory Coefficient", 2): ["4a+2-a+3 -> 5a+5"],
    ("Cory Coefficient", 3): ["3x+9=24 -> 3x=9"],
    ("Cory Coefficient", 4): [r"\frac{4x+8}{4} -> 4x+2"],
    ("Cory Coefficient", 5): ["x^2+5x+6 -> (x+5)(x+1)"],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): ["4a+2-a+3 -> 2a+5"],
    ("Andy AlJabr", 3): [],
    ("Andy AlJabr", 4): [r"\frac{4x+8}{4} -> 2x+2"],
    ("Andy AlJabr", 5): ["x^2+5x+6 -> (x+1)(x+5)"],
}

# Override ``CANONICAL_EXPECTATIONS_BY_TASK`` for named raw files (same task_kind, different golden set).
FILE_SPECIFIC_CANONICAL_EXPECTATIONS = {
    "equation_one_side_mistakes.txt": CANONICAL_EQUATION_ONE_SIDE_MISTAKES_EXPECTATIONS,
    "SAMPLE_ASSIGNMENT.txt": CANONICAL_SAMPLE_ASSIGNMENT_EXPECTATIONS,
}

CANONICAL_EXPRESSION_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): ["2(x+3)-4x -> 2x+3-4x"],
    ("Bob Binomial", 2): ["3(2x-1)-2(x+5) -> 6x-3-2x+10"],
    ("Carol Calculus", 1): ["2x+6-4x -> 2x+6"],
    ("Carol Calculus", 2): ["6x-3-2x-10 -> 6x-2x-7"],
    ("Dave Denominator", 1): ["2x+6-4x -> -2x-6"],
    ("Dave Denominator", 2): ["6x-3-2x-10 -> 4x+7"],
    ("Ellie Exponent", 1): ["2x+3-4x -> -x+3"],
    ("Ellie Exponent", 2): ["6x-3-2x-10 -> 4x-7"],
    ("Amanda Arithmetic", 1): ["2(x+3)-4x -> 2x+6+4x"],
    ("Amanda Arithmetic", 2): ["6x-3-2x-10 -> 6x-2x-7"],
    ("Billie Bijection", 1): [],
    ("Billie Bijection", 2): ["6x-3-2x+10 -> 4x+13"],
    ("Cory Coefficient", 1): ["2x+3-4x -> 5x+3"],
    ("Cory Coefficient", 2): ["6x-3-2x-10 -> 4x+13"],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): ["6x-3-2x-10 -> 4x+13"],
}

CANONICAL_SYSTEM_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Alex Algebra", 3): [],
    ("Alex Algebra", 4): [],
    ("Bob Binomial", 1): [],
    ("Bob Binomial", 2): [],
    ("Bob Binomial", 3): [],
    ("Bob Binomial", 4): [],
    ("Carol Calculus", 1): ["x+y=10 ; x-y=2 -> 2x=8"],
    ("Carol Calculus", 2): ["2x+x-1=11 -> 3x=10"],
    ("Carol Calculus", 3): ["2x-15=-11 -> 2x=-4"],
    ("Carol Calculus", 4): ["x+3y=23 -> 2x+4y=24"],
    ("Dave Denominator", 1): ["x+y=10 ; x-y=2 -> 2x=10"],
    ("Dave Denominator", 2): [],
    ("Dave Denominator", 3): ["6x+9y=-33 ; 6x+8y=-28 -> y=5"],
    ("Dave Denominator", 4): ["2x+2y=18 ; 2x+6y=46 -> 4y=-28"],
    ("Ellie Exponent", 1): ["6+y=10 -> y=5"],
    ("Ellie Exponent", 2): [],
    ("Ellie Exponent", 3): ["3x=-4y-14 -> 2x=-5y-15"],
    ("Ellie Exponent", 4): [],
    ("Amanda Arithmetic", 1): [],
    ("Amanda Arithmetic", 2): [],
    ("Amanda Arithmetic", 3): [],
    ("Amanda Arithmetic", 4): [],
    ("Billie Bijection", 1): ["x+y=10 ; x=6 -> y=5"],
    ("Billie Bijection", 2): ["x-y=1 -> y=x+1"],
    ("Billie Bijection", 3): [],
    ("Billie Bijection", 4): [],
    ("Cory Coefficient", 1): ["2x=12 -> x=5"],
    ("Cory Coefficient", 2): ["x-y=1 -> y=x+1", "2x+x+1=11 -> 3x=12"],
    ("Cory Coefficient", 3): [],
    ("Cory Coefficient", 4): [],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): [],
    ("Andy AlJabr", 3): [],
    ("Andy AlJabr", 4): ["x+3y=23 ; x+y=9 -> 4y=32"],
}

# solve_system_of_equations canonical diagnostics only: True = inefficient work path.
# Missing key defaults to efficient (False).
CANONICAL_SYSTEM_INEFFICIENCY = {
    ("Ellie Exponent", 4): True,
    ("Billie Bijection", 4): True,
}

CANONICAL_BINOMIAL_EXPANSION_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): ["(x+3)^2 -> x^2+9"],
    ("Bob Binomial", 2): ["(2a-1)^2 -> 4a^2+1"],
    ("Carol Calculus", 1): ["(x+3)^2 -> x^2+3x+9"],
    ("Carol Calculus", 2): ["(2a-1)^2 -> 4a^2-2a+1"],
    ("Dave Denominator", 1): ["(x+3)^2 -> x^2+6x+3"],
    ("Dave Denominator", 2): ["(2a-1)^2 -> 2a^2-4a+1"],
    ("Ellie Exponent", 1): ["(x+3)^2 -> x^2+5x+9"],
    ("Ellie Exponent", 2): ["(2a-1)^2 -> 4a^2-4a-1"],
    ("Amanda Arithmetic", 1): [],
    ("Amanda Arithmetic", 2): ["(2a-1)^2 -> 4a^2-1"],
    ("Billie Bijection", 1): ["(x+3)^2 -> x^2+9x+9"],
    ("Billie Bijection", 2): ["(2a-1)^2 -> 4a^2+4a+1"],
    ("Cory Coefficient", 1): [],
    ("Cory Coefficient", 2): [],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): [],
}

CANONICAL_COMBINE_LIKE_TERMS_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): ["4x+1-2x+3 -> 2x-2"],
    ("Bob Binomial", 2): ["5a-2b+3a+4b -> 8a-2b"],
    ("Carol Calculus", 1): ["4x+1-2x+3 -> 6x+4"],
    ("Carol Calculus", 2): ["5a-2b+3a+4b -> 2a+4b"],
    ("Dave Denominator", 1): ["4x+1-2x+3 -> 3x+4"],
    ("Dave Denominator", 2): ["5a-2b+3a+4b -> 8a+6b"],
    ("Ellie Exponent", 1): ["4x+1-2x+3 -> 2x+3"],
    ("Ellie Exponent", 2): ["5a+3a-2b+4b -> 5a+7b"],
    ("Amanda Arithmetic", 1): [],
    ("Amanda Arithmetic", 2): ["5a-2b+3a+4b -> 8a+6b"],
    ("Billie Bijection", 1): [],
    ("Billie Bijection", 2): ["5a-2b+3a+4b -> 8a-2b"],
    ("Cory Coefficient", 1): ["4x-2x+1+3 -> 2x-4"],
    ("Cory Coefficient", 2): [],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): [],
}

CANONICAL_FACTOR_POLYNOMIAL_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): ["x^2+7x+10 -> (x+10)(x+1)"],
    ("Bob Binomial", 2): ["x^2-9 -> (x-3)^2"],
    ("Carol Calculus", 1): ["x^2+7x+10 -> (x+7)(x+3)"],
    ("Carol Calculus", 2): ["x^2-9 -> (x+9)(x-1)"],
    ("Dave Denominator", 1): [],
    ("Dave Denominator", 2): [],
    ("Ellie Exponent", 1): ["x^2+7x+10 -> (x+6)(x+1)"],
    ("Ellie Exponent", 2): ["x^2-9 -> (x+4)(x-3)"],
    ("Amanda Arithmetic", 1): [],
    ("Amanda Arithmetic", 2): ["x^2-9 -> (x+1)(x-9)"],
    ("Billie Bijection", 1): ["x^2+7x+10 -> (x+1)(x+10)"],
    ("Billie Bijection", 2): ["x^2-9 -> (x+3)(x+3)"],
    ("Cory Coefficient", 1): [],
    ("Cory Coefficient", 2): [],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): [],
}

CANONICAL_REDUCE_FRACTION_EXPECTATIONS = {
    ("Alex Algebra", 1): [],
    ("Alex Algebra", 2): [],
    ("Bob Binomial", 1): [r"\frac{6x+12}{3} -> \frac{6x}{3}+12"],
    ("Bob Binomial", 2): [r"\frac{10y-5}{5} -> \frac{10y}{5}-5"],
    ("Carol Calculus", 1): [r"\frac{6x+12}{3} -> 2x+3"],
    ("Carol Calculus", 2): [r"\frac{10y-5}{5} -> 2y+1"],
    ("Dave Denominator", 1): [r"\frac{6x+12}{3} -> 3x+4"],
    ("Dave Denominator", 2): [],
    ("Ellie Exponent", 1): [],
    ("Ellie Exponent", 2): [r"\frac{10y-5}{5} -> 10y-1"],
    ("Amanda Arithmetic", 1): [],
    ("Amanda Arithmetic", 2): [r"\frac{10y-5}{5} -> 5y-5"],
    ("Billie Bijection", 1): [r"\frac{6x+12}{3} -> 2x-4"],
    ("Billie Bijection", 2): [r"\frac{10y-5}{5} -> 2y+1"],
    ("Cory Coefficient", 1): [],
    ("Cory Coefficient", 2): [r"\frac{10y-5}{5} -> 2y+5"],
    ("Andy AlJabr", 1): [],
    ("Andy AlJabr", 2): [],
}

# Golden expected mistake edges keyed by the Problem.task_kind value (after normalize).
CANONICAL_EXPECTATIONS_BY_TASK = {
    "solve_for_variable": CANONICAL_EQUATION_EXPECTATIONS,
    "simplify_expression": CANONICAL_EXPRESSION_EXPECTATIONS,
    "solve_system_of_equations": CANONICAL_SYSTEM_EXPECTATIONS,
    "combine_like_terms": CANONICAL_COMBINE_LIKE_TERMS_EXPECTATIONS,
    "reduce_fraction": CANONICAL_REDUCE_FRACTION_EXPECTATIONS,
    "binomial_expansion": CANONICAL_BINOMIAL_EXPANSION_EXPECTATIONS,
    "factor_polynomial": CANONICAL_FACTOR_POLYNOMIAL_EXPECTATIONS,
}


class SectionGradebook:
    def __init__(self, filename=SECTION_FILE, print_flag=False):
        self.filename = filename
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("SectionGradebook init: filename=%s", filename)
        try:
            inferred_task = infer_task_kind_from_section_filename(filename)
            spread = (
                {i: inferred_task for i in range(1, 31)} if inferred_task else {}
            )
            pilot = dict(PILOT_PROBLEM_TASK_LOOKUP or {})
            Problem.configure_task_rubric({**spread, **pilot})

            raw_section_data, assignment_type, assignment_number = ProcessRawSectionAssignments.load_section_work(filename)
            roster = ProcessRawSectionAssignments.load_roster(SECTION_ROSTER)
            # roster of the form
            """
            # data/algI_roster.txt
            Class: 1st Hour
            Alex Algebra
            Bob Binomial
            Carol Calculus

            Class: 5th Hour
            Amanda Arithmetic
            Billie Bijective
            """
            
        except ValueError as e:
            logger.info("could not load file %s", e)
            logger.info("ensure file starts with 'HW #, ICW #, or EXAM #'")
            return
        self.assignment_type = assignment_type
        self.assignment_number = assignment_number

        self.classrooms = {
            class_hour: Classroom(
                raw_data,
                roster.get(class_hour, []),
                class_hour,
                print_flag=self.print_flag,
            )
            for class_hour, raw_data in raw_section_data.items()
        }

    def full_report(self):
        # hello update class_hour so that it takes
        # 1, 1st Hour, 1st & normalizes it to 1st_hour
        # this will help in naming the file; see ExcelReport
        for class_hour, classroom in self.classrooms.items():
            report = ExcelReport(classroom, class_hour, 
                                 self.assignment_type, self.assignment_number,
                                 print_flag=self.print_flag)
            report.build()
            report.save()
            # generate ExcelReport for each section

    def __repr__(self):
        lines = []
        for class_hour, classroom in self.classrooms.items():
            lines.append(f"{class_hour}: {len(classroom.students)} students")
        return "\n".join(lines)

    def _expectations_dict_for_diagnostics(self, task_kind):
        base = os.path.basename(self.filename or "")
        return FILE_SPECIFIC_CANONICAL_EXPECTATIONS.get(
            base, CANONICAL_EXPECTATIONS_BY_TASK.get(task_kind, {})
        )

    def _normalize_expected_edges(self, expected):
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

    def print_canonical_expectation_diagnostics(self, debug_system=False):
        """
        Print an expected-vs-detected comparison for canonical section data.
        Uses :data:`FILE_SPECIFIC_CANONICAL_EXPECTATIONS` when the loaded
        section filename matches; otherwise expectations follow ``task_kind``.
        """
        print("\n=== CANONICAL TASK CHECK (expected vs detected) ===")
        total = 0
        exact_matches = 0
        missed_total = 0
        false_positive_total = 0
        total_mistakes_identified = 0

        for class_hour, classroom in self.classrooms.items():
            print(f"\n[{class_hour}]")
            for student in classroom.students:
                for assignment in student.assignments:
                    for problem_num, problem in assignment.problems:
                        tk = problem.task_kind or "unknown"
                        expectations = self._expectations_dict_for_diagnostics(tk)
                        key = (assignment.name, problem_num)
                        expected_raw = expectations.get(key)
                        if expected_raw is None:
                            continue

                        detected = []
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
                        expected_parsed = self._normalize_expected_edges(expected_raw)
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
                        print(f"  expected mistakes ({len(expected)}): {expected if expected else ['<none>']}")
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

    def print_equation_expectation_diagnostics(self):
        # Backward-compatible alias.
        self.print_canonical_expectation_diagnostics()

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)