# CARGO_GG SectionGradebook

"""
ROLE:
  section orchestration — join roster + parsed section export, grade, write Excel

OWNS:
  classrooms (class_hour -> Classroom)
  assignment_type, assignment_number, filename

DOES NOT OWN:
  canonical expectation fixtures (data/canonical_expectations + diagnostics)
  per-problem grading (Problem / Classroom / StudentAssignment)
  raw file parsing (parsing.ProcessRawSectionAssignments)
  default task-kind policy (tasks.section_task_rubric)

FLOW:
  section file + roster -> load -> Classroom per hour -> full_report -> ExcelReport
"""

import logging
import os

import parsing.ProcessRawSectionAssignments as ProcessRawSectionAssignments
from assignment_taxonomy.Problem import Problem
from models.Classroom import Classroom
from reporting.ExcelReport import ExcelReport
from tasks.section_task_rubric import build_problem_task_lookup

logger = logging.getLogger(__name__)

_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
DEFAULT_SECTION_FILE = os.path.join(
    _REPO_ROOT, "data", "algI_raw_section_assignments", "simplify_expression.txt"
)
DEFAULT_ROSTER_FILE = os.path.join(_REPO_ROOT, "data", "algI_roster.txt")


class SectionGradebook:
    def __init__(
        self,
        filename=None,
        roster_path=None,
        pilot_task_lookup=None,
        print_flag=False,
    ):
        self.filename = filename or DEFAULT_SECTION_FILE
        self.roster_path = roster_path or DEFAULT_ROSTER_FILE
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug(
            "SectionGradebook init: filename=%s roster=%s",
            self.filename,
            self.roster_path,
        )
        try:
            Problem.configure_task_rubric(
                build_problem_task_lookup(self.filename, pilot_task_lookup)
            )

            raw_section_data, assignment_type, assignment_number = (
                ProcessRawSectionAssignments.load_section_work(self.filename)
            )
            roster = ProcessRawSectionAssignments.load_roster(self.roster_path)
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
        for class_hour, classroom in self.classrooms.items():
            report = ExcelReport(
                classroom,
                class_hour,
                self.assignment_type,
                self.assignment_number,
                print_flag=self.print_flag,
            )
            report.build()
            report.save()

    def __repr__(self):
        lines = []
        for class_hour, classroom in self.classrooms.items():
            lines.append(f"{class_hour}: {len(classroom.students)} students")
        return "\n".join(lines)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)
