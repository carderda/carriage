#CARGO_GG StudentAssignment

"""
ROLE:
StudentAssignment takes in name (str) & raw_problems (parsed by ProcessRawSectionAssignments)
& outputs a list of Problem objects.
"""


##########################################################################################
#                                                                           DATA STRUCTURES
# instance of StudentAssignment class of the form:
#       
#              -
#       StudentAssignment
#       (name, problems)
#              -
#
#   self.name : str
#   
#   self.problems : List[(num:int, Problem)]
#       num : problem number
#       Problem : DLL of Steps
# 
# see Problem.py for info on Problem Attributes

#                                                                                   VISUAL
# StudentAssignment
#   |_ name: str
#   |_ problems: List[Problem]
#                       |_ DLL[Step]


#                                                                           ROLE IN SYSTEM
# take in name, raw_problems & output list of Problems; 
# each Problem a DLL of Step objects



# output: (name, problems)
#          problems a List of Problem objects
#           • Problem objects have:
#                raw_work steps | raw_steps_with_transformation_mistakes |
#                processed_mistakes | problem_correctness


#                                                                  StudentAssignment OWNS
# Problems


#                                                          StudentAssignment DOES NOT OWN
# Step
# Problem
# MathObject (Equation / Expression)
# Transformation
# ProcessedMistakes

#                                                              StudentAssignment OWNED BY
# Classroom


#                                                                                FUNCTIONS
#

#                                                                                   ERRORS
# \consider edge cases\

#                                                                         DATA FLOW IN/OUT
# in: name, raw_problems
#   
# out: List of Problems
#   * each Problem a DLL of Steps


#                                                                              ASSUMPTIONS
# • raw_problems well intialized
# • self.name exactly matches roster name string
#       (nicknames, Mathpix misreads will break assignment_lookup)

#                                                                               INVARIANTS
# • transformation_matrix likely ragged: row lengths vary by num steps in problem
# • problems is ordered in assignment order

##########################################################################################

from assignment_taxonomy.Problem import Problem
import logging

logger = logging.getLogger(__name__)

##########################################################################################

class StudentAssignment:
    """
    input:
        name = "Alex Algebra"
        raw_problems = ["l1", "l2", "l3"]
    
    output:
        self.problems = [
            (num, Problem)
        ]

    Problem a problem object; see Problem.py
    """

    def __init__(self, name, raw_problems, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        logger.debug("StudentAssignment init: student=%s problems=%d", name, len(raw_problems))
        logger.info("processing student %s", name)
        self.name = name
        built = []
        for item in raw_problems:
            if len(item) == 2:
                num, problem_work = item
                explicit_task = None
            else:
                num, problem_work, explicit_task = item
            built.append(
                (
                    num,
                    Problem(
                        problem_work,
                        problem_num=num,
                        task_kind=explicit_task,
                        print_flag=self.print_flag,
                    ),
                )
            )
        self.problems = built

    def transformation_matrix(self):
        # note: likely ragged
        """
        output:
            [
        [Transformation1, Transformation2, Transformation3],
        [Transformation1, Transformation2, Transformation3],
            ...
            ]
    
        """
        rows = []
        for _, problem in self.problems:
            rows.append([
                step.transformation_to_next_step
                for step in problem.steps
            ])
        return rows

    def mistake_matrix(self):
        """
        output:
            [
        [None, TransformationMistake, None]
        [None, None None]
        ...
            ]
        
        """
        rows = []
        for _, problem in self.problems:
            rows.append([
                step.transformation_to_next_step.mistake_obj
                if step.transformation_to_next_step
                else None
                for step in problem.steps
            ])
        return rows
    
    def report(self):
        # later, want to summarize:
        # successes
        #   • student strengths, functional skills, intelligent moves
        #
        # mistakes
        #   • mistakes report

        lines = [f"Student: {self.name}"]
        for num, P in self.problems:
            lines.append(f"     Problem {num}: {P.summary()}")
        return "\n".join(lines)

    def grade(self):
        if not self.problems:
            return 0

        points = sum(1 for _, problem in self.problems if problem.correctness)

        # hello need to consider if self.problems gives correct total
        # say student does 10/20 problems, gets 5 correct. need to consider if
        # grade() would give them a 50% or a 25%. 
        return round((points / len(self.problems))*100)
    
    def commentary(self):
        parts = []
        for num, problem in self.problems:
            if problem.correctness:
                continue
            fragments = problem.teacher_mistake_commentary_fragments()
            if fragments:
                parts.append(" ".join(fragments))
            else:
                parts.append(f"P{num}: incorrect")
        return "\n".join(parts)

    def __repr__(self):
        lines = [f"Student: {self.name}"]
        for num, problem in self.problems:
            lines.append(f"  Problem {num}: {problem}")
        return "\n".join(lines)

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)