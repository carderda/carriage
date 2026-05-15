# CARGO_GG                                                              Operation

"""
ROLE: Stores information about the Transformation between two Step objects,
      given Step.equation

ATTRIBUTES:
• type
• value
• side

NOT DIRECT ATTRIBUTES
• equation

INVARIANTS
• working with equations
"""

###################################################################################

#                                                                   DATA STRUCTURES
# instance of Operation class of the form:
#
#                   -
#           (type, value, side)
#                   -
#       
#   self.type : str 
#       operation category
#       "add_term" | "multiply" | "divide"
#   
#   self.value : sympy expression HELLO
#       operand of operation
#
#   self.side : str
#       "both_sides" | "lhs_only" | "only"
# 
# interpretation: apply operation 'type' 'value' to 'side'
#                 of equation in a Transformation

#                                                                             VISUAL
# Domain Primitive


#                                                                     ROLE IN SYSTEM
# take in : lhs_delta / rhs_delta / lhs_times / rhs_times
#           provided by TransformationAnalyzer
# output: Operation = (type, value, side)


#                                                                   Operation.py OWNS
# class Operation
#   attributes:
#       self.type
#       self.value
#       self.side



#                                                          Operation.py DOES NOT OWN
#


#                                                              Operation.py OWNED BY
# Transformation

#                                                               Operation.py USED BY
# TransformationAnalyzer

#                                                                          FUNCTIONS
# 

#                                                                             ERRORS
# UNSUPPORTED TYPE ERROR when operation not in the finite set of operations needed
#                             in HS algebra that I've defined
#

# supported types: add_term | add_term_mismatch | subtract_term | multiply | divide | move_term_across_equals_sign | …

#                                                                  DATA FLOW IN/OUT
# in: 
#   type : str
#   value : sympy expression
#   side : str

# out:
#   Operation instance
#   (type, value, side)


#                                                                       ASSUMPTIONS
# • gets accurate info from TransformationAnalyzer

###################################################################################

import logging

logger = logging.getLogger(__name__)

###################################################################################

class Operation:
    def __init__(self, type, value, side):
        self.type = type        # "add_term", "multiply", "divide"
        logger.debug("Operation init: type=%s side=%s", type, side)
                                # invalid types:
                                #   "move_term"
        self.value = value      # sympy expression
        self.side = side        # "both sides", "lhs only", "rhs only"

    def __str__(self):
        return f"operation {self.type}, value {self.value}, side {self.side}"
