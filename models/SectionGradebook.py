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
from assignment_taxonomy.diagnostics import print_canonical_expectation_diagnostics
import os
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

    def print_canonical_expectation_diagnostics(self, debug_system=False):
        print_canonical_expectation_diagnostics(self, debug_system=debug_system)

    def print_equation_expectation_diagnostics(self):
        print_canonical_expectation_diagnostics(self)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)