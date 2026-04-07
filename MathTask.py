from dataclasses import dataclass


@dataclass(frozen=True)
class MathTask:
    task_kind: str

    def expected_form(self):
        if self.task_kind == "solve_for_variable":
            return "equation"
        if self.task_kind == "simplify_expression":
            return "expression"
        if self.task_kind == "solve_system_of_equations":
            return "system"
        return None

def normalize_task_kind(task_kind):
    if task_kind is None:
        return None

    normalized = str(task_kind).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "solveforvariable": "solve_for_variable",
        "simplifyexpression": "simplify_expression",
        "solvesystemofequations": "solve_system_of_equations",
        "system_of_equations": "solve_system_of_equations",
    }
    return aliases.get(normalized, normalized)


def build_math_task(task_kind):
    normalized = normalize_task_kind(task_kind)
    valid = {"solve_for_variable", "simplify_expression", "solve_system_of_equations"}
    if normalized not in valid:
        raise ValueError(
            "task_kind must be one of solve_for_variable, simplify_expression, solve_system_of_equations"
        )
    return MathTask(normalized)
