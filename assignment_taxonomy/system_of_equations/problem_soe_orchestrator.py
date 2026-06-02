from transformation_assessment import TransformationAnalyzer
from math_engine.SystemOfEquations import SystemOfEquations

from assignment_taxonomy.system_of_equations.problem_soe_constants import (
    SYSTEM_NEW_TRACK_MIN_SCORE,
)


class ProblemSOEOrchestrator:
    """
    SOE lifecycle/orchestration adapter for Problem.

    Owns SOE state assembly:
    - system_trace
    - system_tracks
    - per-track transformations
    - system_step_timeline
    """

    def __init__(self, problem):
        self.problem = problem

    def setup_system_state(self):
        self.problem.system_trace = self.build_system_trace()
        self.problem.system_tracks = self.build_system_tracks()
        self.attach_track_transformations()
        self.problem.system_step_timeline = self.build_system_step_timeline()

    def build_system_trace(self):
        records = []
        for step in self.problem.steps:
            records.append(
                {
                    "step_num": getattr(step, "num", None),
                    "raw_step": step.raw_step,
                    "equation": getattr(step, "equation", None),
                }
            )
        return SystemOfEquations.build_work_trace(
            records, new_track_min_score=SYSTEM_NEW_TRACK_MIN_SCORE
        )

    def build_system_tracks(self):
        tracks = {}
        step_by_num = {
            getattr(step, "num", None): step
            for step in self.problem.steps
            if getattr(step, "num", None) is not None
        }
        for track_id, step_nums in self.problem.system_trace.get(
            "tracks_by_track_id", {}
        ).items():
            tracks[track_id] = [step_by_num[n] for n in step_nums if n in step_by_num]
        return tracks

    def attach_track_transformations(self):
        step_by_num = {
            getattr(step, "num", None): step
            for step in self.problem.steps
            if getattr(step, "num", None) is not None
        }

        for step in self.problem.steps:
            step.transformation_to_next_step = None

        for track_steps in self.problem.system_tracks.values():
            for step_a in track_steps:
                step_num = getattr(step_a, "num", None)
                if step_num is None:
                    continue
                nxt_num = self.track_next_step_num(step_num)
                if nxt_num is None:
                    continue
                step_b = step_by_num.get(nxt_num)
                if step_b is None or not step_a.equation or not step_b.equation:
                    continue
                analyzer = TransformationAnalyzer.EquationTransformationAnalyzer(
                    step_a, step_b
                )
                step_a.update_transformation_to_next_step(analyzer.transformation)

    def build_system_step_timeline(self):
        timeline = []
        for step in self.problem.steps:
            step_num = getattr(step, "num", None)
            assignment_meta = self.problem.system_trace.get(
                "track_assignment_by_step_num", {}
            ).get(step_num, {})
            event = {
                "step_num": step_num,
                "raw_step": step.raw_step,
                "track_id": self.track_id_for_step_num(step_num),
                "track_prev_step_num": self.track_prev_step_num(step_num),
                "track_next_step_num": self.track_next_step_num(step_num),
                "track_assignment_mode": assignment_meta.get("mode"),
                "track_assignment_source_track_id": assignment_meta.get("source_track_id"),
                "track_assignment_source_step_num": assignment_meta.get("source_step_num"),
                "track_assignment_fallback_warning": assignment_meta.get(
                    "fallback_warning", False
                ),
                "track_assignment_warning_message": assignment_meta.get("warning_message"),
                "track_assignment_transition": assignment_meta.get("transition"),
                "track_assignment_confidence_score": assignment_meta.get("confidence_score"),
                "track_assignment_confidence_level": assignment_meta.get("confidence_level"),
                "track_assignment_confidence_reasons": assignment_meta.get(
                    "confidence_reasons", []
                ),
                "transition_to_next_in_track": None,
            }

            T = getattr(step, "transformation_to_next_step", None)
            if T:
                tr = getattr(T, "transition_result", None)
                event["transition_to_next_in_track"] = {
                    "validity": T.validity,
                    "logical": T.logical,
                    "operation_type": getattr(getattr(T, "operation", None), "type", None),
                    "mistake_type": T.mistake_type,
                    "equation_transition_result": tr.to_dict() if tr else None,
                }
            timeline.append(event)
        return timeline

    def track_id_for_step_num(self, step_num):
        if step_num is None:
            return None
        return self.problem.system_trace.get("track_by_step_num", {}).get(step_num)

    def track_prev_step_num(self, step_num):
        if step_num is None:
            return None
        return self.problem.system_trace.get("track_prev_step_num_by_step_num", {}).get(
            step_num
        )

    def track_next_step_num(self, step_num):
        if step_num is None:
            return None
        return self.problem.system_trace.get("track_next_step_num_by_step_num", {}).get(
            step_num
        )
