#CARGO_GG Student_Problem

"""
class S_S assumes step is a latex output

class S_P assumes problem_work has one step per line, & proceeds top to bottom
"""
import ME_Equations

import Class_Assignments

import ME_Transformation_Analyzer

import re

class_trimmed = Class_Assignments.load_class_work()


# HOW TO SKIP INTERMEDIATE WORK?
# ... & THEN GUESS WHAT INTERMEDIATE STEP WAS?
class Student_Problem:
# problem work is a list of trimmed latex strings
# instance of the class a DLL

    def __init__(self, problem_work):
        self.raw_work = problem_work
        print("Initializing Student_Problem with:", problem_work)
        self.steps = []
        self.build_steps()
        print(f"STEPS: {self.steps}")
        self.link_steps()
        # self.analyze_transition()

        i = 0
        for step in self.steps:
            i += 1
            if step.next:
                step_to_next = self.classify_transition(step.equation, step.next.equation)
                step.step_to_next = step_to_next
            print(f"in self.steps, step {i}: {step}\n")
        # print(self.analyze_transition())

    def build_steps(self):
        for line in self.raw_work:
            print(f"line: {line}")
            if line.strip():
                print("continue")
                step = Student_Step(line)
                if step.equation:
                    print(f"step: {step.equation.sympy_equation}")
                    print(f"appending {line}")
                    self.steps.append(step)
    
    def link_steps(self):
        for i in range(len(self.steps)):
            if i>0:
                self.steps[i].update_prev(self.steps[i-1])
            if i < len(self.steps) - 1:
                self.steps[i].update_next(self.steps[i+1])

    # if multiple transitions happen in one step... ?
    def analyze_transition(self):
        results = []

        for step in self.steps:
            if step.prev != None:
                equivalent = step.equation.is_equivalent_to(step.prev.equation)
                results.append((step.prev.raw_step, step.raw_step, equivalent))
        return results
    
    # if multiple transitions happen in one step... ?
    def classify_transition(self, step_a, step_b):
        # returns "equivalent",
        # "multiplied both sides"
        # added constant
        # divided incorrectly
        # dropped term
        # solved for variable
        # etc
        

        # if equation...
        return ME_Transformation_Analyzer.Transformation_Analyzer_Equations(step_a, step_b)

    def __str__(self):
        pass

class Student_Step: 
    def __init__(self, trimmed_latex_step, prev=None, next=None, step_to_next=None):
        self.raw_step = trimmed_latex_step

        # if /identified as equation/:
        try:
            self.equation = ME_Equations.Equation(self.raw_step)
        except Exception:
        # if ValueError raised, likely an operation step
            self.equation = None

        # elif ...

        self.prev = prev
        self.next = next
        self.step_to_next = step_to_next

    def get_step(self):
        return self.raw_step
    
    def get_prev(self):
        return self.prev
    
    def update_prev(self, new_prev):
        self.prev = new_prev

    def get_next(self):
        return self.next
    
    def update_next(self, new_next):
        self.next = new_next

    def is_equivalent_to(self, other):
    # calls method from appropriate class
        pass

    def __str__(self):
        prev = self.prev.raw_step if self.prev else None
        next = self.next.raw_step if self.next else None
        # step_to_next = self.step_to_next if self.step_to_next else None

        return f"\nNode(step: {self.raw_step}, prev: {prev}, next: {next}, step to next:{self.step_to_next})"




   

