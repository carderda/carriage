# CARGO_GG                                                             ExcelReport

import openpyxl
import os
from Classroom import Classroom


class ExcelReport:
    def __init__(self, Classroom, section_name, assignment_type, assignment_number):
        # Classroom: a Classroom object
        # section_name: str, e.g. "1st_Hour"
        # assignment_type: str, "HW", "ICW", or "EXAM"
        # assignment_number: str... want to convert to int hello
        # *** see SectionGradebook
        self.Classroom = Classroom
        self.students = Classroom.students 
        # [Alex Algebra, Bob Binomial, ...]
        self.assignments = Classroom.student_assignments 
        # [StudentAssignment1, StudentAssignment2, ...]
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
            self._build_HW()
        elif self.assignment_type == "ICW":
            self._build_ICW()
        elif self.assignment_type == "EXAM":
            self._build_EXAM()
        else:
            raise ValueError(f"UNKNOWN ASSIGNMENT TYPE: {self.assignment_type}")

    def _build_HW(self, output_dir):
        filename = f"{output_dir}{self.section_name}_HW.xlsx"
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
            for i, name in enumerate(self.students):
                ws.cell(row=i+3, column=1, value=self.display_name(name))

        # find next empty column (first column X st X2 is empty)
        # so finds "HW 1" or "HW 2"; 
        # circumvents Alex Algebra missing an assigmnet issue
        start_col = 1
        while ws.cell(row=2, column=start_col).value is not None:
            start_col += 1

        end_col = start_col + 3
        ws.merge_cells(
            start_row=1, start_column=start_col,
            end_row=1, end_column=end_col
        )
        ws.cell(row=1, column=start_col).value = f"HW {self.assignment_number}"

        
        for i, name in enumerate(self.students):
            ws.cell(row=i+3, column=1, value=name)

        for i, name in enumerate(self.assignments):
            ws.cell(row=i+3, column=start_col, value="mastery score 0-4")
            ws.cell(row=i+3, column=start_col, value="grade 0-100")
            ws.cell(row=i+3, column=start_col+1, value="commentary")
            ws.cell(row=i+3, column=start_col+2, value="link to student report/assignment")

        for col in ws.columns:
            max_length = max(
                (len(str(cell.value)) for cell in col if cell.value)
            )
            ws.column_dimensions[col[0].column_letter].width = max_length + 4

        self.wb = wb

    def _build_ICW(self, output_dir):
        pass

    def _build_EXAM(self, output_dir):
        pass

    def save(self, output_dir="outputs/"):
        filename = f"{output_dir}{self.section_name}_{self.assignment_type}.xlsx"
        self.wb.save(filename)