# CARGO_GG                                                             ExcelReport

# hello rn roster initialization happens at _build_HW() level, but it'd be better if
# it happened at the build() level

"""
ROLE: Takes in classroom (Classroom object), 
      section_name, assignment_type, assignment_number (from ProcessRawSectionAssignments)
      & creates (if initializing the roster) or updates (if inputting an assignment)
      the teacher excel sheet by class & by assignment type (HW, ICW, Exam).

ATTRIBUTES:
Intrinsic
    classroom
    section_name
    assignment_type
    assignment_number
Derived
    students         (list of Student objects)
    wb (Excel sheet)

METHODS:
    display_name
    build
        _build_HW
        _build_ICW
        _build_EXAM
    save

NOT DIRECT ATTRIBUTES:


INVARIANTS:
_build_HW: each additional assignment takes up the next 4 columns:
           Mastery Score (0-4), Grade (0-100), Commentary, Link to student report / assignment
_build_ICW:
_build_EXAM:

• column A for student names
• row 1 reserved for assignment title headers (ex: "HW 1")
• row 2 reserved for column sub-headers
        (Mastery Score (0-4), Grade (0-100), Commentary, Link to student report / assignment
"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of ExcelReport class of the form:
#       
#               -
#        Excel Worksheet
#               -

#                                                                                   VISUAL

#                                                                           ROLE IN SYSTEM
# Takes in classroom (Classroom object), 
# section_name, assignment_type, assignment_number (from ProcessRawSectionAssignments)
# & creates (if initializing the roster) or updates (if inputting an assignment)
# the teacher excel sheet by class & by assignment type (HW, ICW, Exam).



#                                                                           ExcelReport OWNS
# ws

#                                                                     ExcelReport DEPENDS ON
# Classroom


#                                                                   ExcelReport DOES NOT OWN
# 

#                                                                       ExcelReport OWNED BY
# SectionGradebook (full_report builds/saves ExcelReport per class hour)


#                                                                                FUNCTIONS
#

#                                                                                   ERRORS
# ValueError if unknown assignment_type

#                                                                         DATA FLOW IN/OUT
# in: classroom (Classroom object)
#     section_name (str, normalized e.g. "1st_hour")
#     assignment_type (str, "HW" | "ICW" | "EXAM")
#     assignment_number (str)
#   
# out: .xlsx file written to output_dir
#      self.wb updated (Workbook object)


#                                                                              ASSUMPTIONS
#  • all student_assignments have student_assignment.name matching a string identified in
#    the roster
#       (nicknames, Mathpix misreads will break assignment_lookup)
#
#  • if (somehow) duplicate assignment for a student, the second assignment info will
#    overwrite the first.

#                                                                               INVARIANTS
# • in _build_HW, each additional assignment takes up the next 4 columns:
#       Mastery Score (0-4), Grade (0-100), Commentary, Link to student report / assignment


#                                                                             KNOWN ISSUES
# • roster initialization (writing student names to col A) currently happens inside
#   _build_HW(). this should be refactored to build() level so that ICW & EXAM
#   sheets also get initialized correctly without duplicating the logic.

##########################################################################################

import openpyxl
import openpyxl.cell.cell
from openpyxl.styles import Alignment
import os
from models.Classroom import Classroom
import logging

logger = logging.getLogger(__name__)


class ExcelReport:
    def __init__(self, classroom, section_name, assignment_type, assignment_number, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("ExcelReport init: section=%s type=%s number=%s", section_name, assignment_type, assignment_number)
        # classroom: a Classroom object
        # section_name: str, e.g. "1st_Hour"
        # assignment_type: str, "HW", "ICW", or "EXAM"
        # assignment_number: str... want to convert to int hello
        # *** see SectionGradebook
        self.classroom = classroom
        self.students = classroom.students
        # [Alex Algebra, Bob Binomial, ...]
        self.section_name = section_name
        self.assignment_type = assignment_type
        self.assignment_number = assignment_number
        self.wb = openpyxl.Workbook()

    # can update later for encryption of student names
    def display_name(self, name, mode="full"):
        if mode == "full":
            return name

    def build(self, output_dir="outputs/"):
        if self.assignment_type == "HW":
            self._build_HW(output_dir)
        elif self.assignment_type == "ICW":
            self._build_ICW(output_dir)
        elif self.assignment_type == "EXAM":
            self._build_EXAM(output_dir)
        else:
            raise ValueError(f"UNKNOWN ASSIGNMENT TYPE: {self.assignment_type}")

    def _build_HW(self, output_dir):
        filename = f"{output_dir}{self.section_name}_{self.assignment_type}.xlsx"
        # of the form "outputs/1st_hour_HW.xlsx

        # open existing Excel file if it exists
        if os.path.exists(filename):
            wb = openpyxl.load_workbook(filename)
            ws = wb.active
        # create a new Excel file if not
        else:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = f"{self.section_name} HW"
            ws.merge_cells("B1:E1")
            ws["B1"] = f"{self.section_name} HW {self.assignment_number}"
            for i, student in enumerate(self.students):
                display = self.display_name(student.name)
                ws.cell(row=i+3, column=1, value=display)

        # find next empty column (first column X st X2 is empty)
        # so finds "HW 1" or "HW 2"; 
        # circumvents Alex Algebra missing an assigmnet issue
        start_col = 2
        while ws.cell(row=2, column=start_col).value is not None:
            start_col += 1

        end_col = start_col + 3
        ws.merge_cells(
            start_row=1, start_column=start_col,
            end_row=1, end_column=end_col
        )

        ws.cell(row=1, column=start_col).value = f"HW {self.assignment_number}"

        
        ws.cell(row=2, column=start_col,   value="Mastery Score (0-4)")
        ws.cell(row=2, column=start_col+1, value="Grade (0-100)")
        ws.cell(row=2, column=start_col+2, value="Commentary")
        ws.cell(row=2, column=start_col+3, value="Student Report")

        assignment_lookup = {sa.name: sa 
                             for student in self.students
                             for sa in student.assignments}

        for i, student in enumerate(self.students):
            row = i+3
            if student.assignments:
                sa = student.assignments[0] # pilot: one assignment per run
                ws.cell(row=row, column=start_col,     value="") # Mastery Score
                ws.cell(row=row, column=start_col + 1, value=sa.grade()) # Grade
                ws.cell(row=row, column=start_col + 2, value=sa.commentary()) # Commentary
                ws.cell(row=row, column=start_col + 3, value="link to student report/assignment")
        # if a student in the roster did not submit work,
        # the cells associated with that assignment remain empty

        for ws_row in ws.iter_rows():
            for cell in ws_row:
                if not isinstance(cell, openpyxl.cell.cell.MergedCell):
                    if cell.row == 1:
                        cell.alignment = Alignment(horizontal = "left")
                    else:
                        cell.alignment = Alignment(horizontal = "center")

        for ws_row in ws.iter_rows(min_col=1, max_col=1):
            for cell in ws_row:
                if not isinstance(cell,openpyxl.cell.cell.MergedCell):
                    cell.alignment = Alignment(horizontal="left")

        comment_alignment = Alignment(
            wrap_text=True, horizontal="center", vertical="top"
        )
        for i in range(len(self.students)):
            ws.cell(row=i + 3, column=start_col + 2).alignment = comment_alignment

        commentary_col = start_col + 2

        def _excel_line_width(value):
            """Approximate column width from longest line (wrapped text)."""
            if value is None:
                return 0
            lines = str(value).split("\n")
            return max((len(line) for line in lines), default=0)

        for col in ws.columns:
            normal_cells = [cell for cell in col
                            if not isinstance(cell, openpyxl.cell.cell.MergedCell)]
            if not normal_cells:
                continue
            if normal_cells[0].column == commentary_col:
                max_length = max(
                    (_excel_line_width(cell.value) for cell in normal_cells if cell.value),
                    default=10,
                )
                width = max_length + 2
            else:
                max_length = max(
                    (len(str(cell.value)) for cell in normal_cells if cell.value),
                    default=10,
                )
                width = max_length + 4
            letter = normal_cells[0].column_letter
            ws.column_dimensions[letter].width = width

        self.wb = wb


    def _build_ICW(self, output_dir):
        pass

    def _build_EXAM(self, output_dir):
        pass

    def save(self, output_dir="outputs/"):
        filename = f"{output_dir}{self.section_name}_{self.assignment_type}.xlsx"
        self.wb.save(filename)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)