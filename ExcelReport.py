# CARGO_GG                                                             ExcelReport

import openpyxl
import openpyxl.cell.cell
from openpyxl.styles import Alignment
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
            self._build_HW(output_dir)
        elif self.assignment_type == "ICW":
            self._build_ICW(output_dir)
        elif self.assignment_type == "EXAM":
            self._build_EXAM(output_dir)
        else:
            raise ValueError(f"UNKNOWN ASSIGNMENT TYPE: {self.assignment_type}")

    def _build_HW(self, output_dir):
        print(f"DEBUG students: {self.students}")
        for student in self.students:
            print(f"student {student} of type: {type(student)}")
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
            print(f"DEBUG ws id in else: {id(ws)}")
            ws.title = f"{self.section_name} HW"
            ws.merge_cells("B1:E1")
            ws["B1"] = f"{self.section_name} HW {self.assignment_number}"
            for i, name in enumerate(self.students):
                display = self.display_name(name)
                print(f"display_name returned: {display!r} type: {type(display)}")
                ws.cell(row=i+3, column=1, value=self.display_name(name))
                print(f"immediately after write, A{i+3}={ws.cell(row=i+3, column=1).value!r}")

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

        assignment_lookup = {sa.name: sa for sa in self.assignments}

        for i, name in enumerate(self.students):
            sa = assignment_lookup.get(name)
            row = i+3
            if sa:
                ws.cell(row=row, column=start_col,     value="")
                ws.cell(row=row, column=start_col + 1, value="")
                ws.cell(row=row, column=start_col + 2, value="")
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

        for col in ws.columns:
            normal_cells = [cell for cell in col
                            if not isinstance(cell, openpyxl.cell.cell.MergedCell)]
            if not normal_cells:
                continue
            print(f"col: {normal_cells[0].column_letter}, cells: {[(c.value, type(c).__name__) for c in normal_cells[:3]]}")
            max_length = max(
                (len(str(cell.value)) for cell in normal_cells if cell.value),
                 default=10
            )
            ws.column_dimensions[normal_cells[0].column_letter].width = max_length + 4

        self.wb = wb
        print(f"DEBUG ws id before read: {id(ws)}")
        print(f"DEBUG cell A3: {ws.cell(row=3, column=1).value}")
        print(f"DEBUG cell A4: {ws.cell(row=4, column=1).value}")


    def _build_ICW(self, output_dir):
        pass

    def _build_EXAM(self, output_dir):
        pass

    def save(self, output_dir="outputs/"):
        filename = f"{output_dir}{self.section_name}_{self.assignment_type}.xlsx"
        self.wb.save(filename)