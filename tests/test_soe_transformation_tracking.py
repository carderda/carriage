import unittest

from math_engine.Equation import Equation
from math_engine.SystemOfEquations import SystemOfEquations


def _record(step_num, raw_step):
    return {"step_num": step_num, "raw_step": raw_step, "equation": Equation(raw_step)}


class TestSOETransformationTracking(unittest.TestCase):
    def setUp(self):
        SystemOfEquations.clear_all_cache_scopes()
        SystemOfEquations.set_active_cache_scope("test_scope")

    def test_prefers_transformation_attribution(self):
        trace = SystemOfEquations.build_work_trace(
            [
                _record(1, "x+y=6"),
                _record(2, "x-y=2"),
                _record(3, "x=6-y"),
            ]
        )

        assignment = trace["track_assignment_by_step_num"][3]
        self.assertEqual(assignment["mode"], "transformation")
        self.assertEqual(trace["track_by_step_num"][3], trace["track_by_step_num"][1])
        self.assertFalse(assignment["fallback_warning"])
        self.assertEqual(assignment["confidence_level"], "high")
        self.assertGreaterEqual(assignment["confidence_score"], 75)

    def test_similarity_fallback_sets_warning(self):
        trace = SystemOfEquations.build_work_trace(
            [
                _record(1, "x+y=6"),
                _record(2, "x-y=2"),
                _record(3, "2*x+3*y=99"),
            ]
        )

        assignment = trace["track_assignment_by_step_num"][3]
        self.assertEqual(assignment["mode"], "fallback_similarity")
        self.assertTrue(assignment["fallback_warning"])
        self.assertIn(3, trace["fallback_warning_step_nums"])
        self.assertIn(assignment["confidence_level"], {"low", "medium"})
        self.assertLess(assignment["confidence_score"], 75)

    def test_single_variable_track3_track4_rule(self):
        trace = SystemOfEquations.build_work_trace(
            [
                _record(1, "x+y=6"),
                _record(2, "x-y=2"),
                _record(3, "x=4"),
                _record(4, "y=2"),
            ]
        )

        assign3 = trace["track_assignment_by_step_num"][3]
        assign4 = trace["track_assignment_by_step_num"][4]
        self.assertEqual(assign3["mode"], "single_variable_rule")
        self.assertEqual(assign4["mode"], "single_variable_rule")
        self.assertEqual(trace["track_by_step_num"][3], 3)
        self.assertEqual(trace["track_by_step_num"][4], 4)

    def test_transition_cache_has_hits_on_repeated_trace(self):
        records = [
            _record(1, "x+y=10"),
            _record(2, "x-y=2"),
            _record(3, "2*x=12"),
            _record(4, "x=6"),
        ]
        SystemOfEquations.build_work_trace(records)
        SystemOfEquations.build_work_trace(records)
        stats = SystemOfEquations.cache_stats_for_scope("test_scope")
        self.assertGreater(stats["hits"], 0)


if __name__ == "__main__":
    unittest.main()
