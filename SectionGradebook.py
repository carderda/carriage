# CARGO_GG                                                             SectionGradebook

"""
ROLE: Take in class data (from ProcessRawClassAssignments), & initializes Classroom. Later, it will
      update Classroom, but because I currently do one entry per run, each run greates fresh Classroom
      objects from scratch.

      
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

import ProcessRawClassAssignments
from Classroom import Classroom

SECTION_FILE = "data/algI_raw.txt"

class SectionGradebook:
    def __init__(self, filename=SECTION_FILE):
        raw_section_data = ProcessRawClassAssignments.load_section_work(filename)
        self.classrooms = {
            section_name: Classroom(raw_data)
            for section_name, raw_data in raw_section_data.items()
        }

    def full_report(self):
        for section_name, classroom in self.classrooms.items():
            # generate ExcelReport for each section
            pass

    def __repr__(self):
        lines = []
        for section_name, classroom in self.classrooms.items():
            lines.append(f"{section_name}: {len(classroom.students)} students")
        return "\n".join(lines)