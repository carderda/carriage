"""Shared exception hierarchy for CargoGetGraded."""


class CargoGGError(Exception):
    """Base class for domain-specific project exceptions."""


class ParseError(CargoGGError):
    """Raised when assignment/roster input parsing fails."""


class StructuralParseError(ParseError):
    """Raised when required structural markers are missing."""


class ProblemParseError(ParseError):
    """Raised when a problem block is malformed."""


class TaskValidationError(CargoGGError):
    """Raised when task kind labels are invalid."""


class MathEngineError(CargoGGError):
    """Raised for symbolic math parsing/classification failures."""


class TransformationError(CargoGGError):
    """Raised when step-to-step transformation analysis fails."""


class ReportingError(CargoGGError):
    """Raised when report generation or write-out fails."""
