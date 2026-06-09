"""Serialize/hydrate linear transition payloads for TransitionCacheService."""

from assignment_taxonomy.Operation import Operation
import transformation_assessment.Transformation as Transformation


def serialize_transition_payload(analyzer):
    T = analyzer.transformation
    op = analyzer.operation
    return {
        "validity": T.validity,
        "logical": T.logical,
        "desc_logic": T.desc_logic,
        "operation_type": getattr(op, "type", None),
        "operation_value": getattr(op, "value", None),
        "operation_side": getattr(op, "side", None),
        "transition_result": getattr(T, "transition_result", None),
    }


def hydrate_transformation(step_a, step_b, payload):
    """Rebuild a live Transformation bound to the current step pair."""
    T = Transformation.Transformation(step_a, step_b)
    op_type = payload.get("operation_type")
    if op_type is not None:
        op = Operation(
            op_type,
            payload.get("operation_value"),
            payload.get("operation_side"),
        )
        T.operation = op
    T.update_validity(payload.get("validity"))
    T.update_logical(payload.get("logical"))
    T.update_desc_logic(payload.get("desc_logic"))
    T.transition_result = payload.get("transition_result")
    return T
