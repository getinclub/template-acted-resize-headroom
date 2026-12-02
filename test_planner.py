import unittest
from monitor import INITIAL, STILL_MODIFYING, AFTER_AVAILABLE, AUTHORIZED_CUT
from planner import recommend


class PlannerTests(unittest.TestCase):
    def test_incident(self):
        self.assertEqual(recommend(INITIAL, 5, 6, AUTHORIZED_CUT), "CUT_THEN_RECHECK")

    def test_repeated_modifying_does_not_unlock(self):
        for review in (6, 1, 6):
            self.assertEqual(recommend(STILL_MODIFYING, 5, review), "WAIT_FOR_AVAILABLE")

    def test_confirmed_available(self):
        self.assertEqual(recommend(AFTER_AVAILABLE, 5, 6), "RESIZE")

    def test_available_ignores_review_and_unneeded_cut(self):
        self.assertEqual(recommend(("AVAILABLE", 9, 9, 4, 4), 2, 1440, (1440, 0, 0)), "RESIZE")

    def test_burst_only_blocks_direct_resize(self):
        self.assertEqual(recommend(("AVAILABLE", 100, 10, 3, 2), 5, 1), "NO_FEASIBLE_ACTION")

    def test_storage_only_blocks_direct_resize(self):
        self.assertEqual(recommend(("AVAILABLE", 10, 100, 2, 3), 5, 1), "NO_FEASIBLE_ACTION")

    def test_wait_checks_review_plus_resize(self):
        self.assertEqual(recommend(("MODIFYING", 12, 10, 1, 2), 4, 2), "NO_FEASIBLE_ACTION")
        self.assertEqual(recommend(("MODIFYING", 12, 10, 1, 2), 4, 1), "NO_FEASIBLE_ACTION")
        self.assertEqual(recommend(("MODIFYING", 12, 11, 1, 2), 4, 1), "WAIT_FOR_AVAILABLE")

    def test_wait_preferred_even_with_immediate_cut(self):
        self.assertEqual(recommend(("MODIFYING", 10, 10, 1, 1), 4, 3, (0, 0, 0)), "WAIT_FOR_AVAILABLE")

    def test_cut_available_uses_delay_plus_resize_not_review(self):
        self.assertEqual(recommend(("AVAILABLE", 7, 100, 4, 3), 3, 1, (1, 0, 1)), "CUT_THEN_RECHECK")
        self.assertEqual(recommend(("AVAILABLE", 12, 100, 4, 3), 3, 1, (2, 1, 1)), "CUT_THEN_RECHECK")
        self.assertEqual(recommend(("AVAILABLE", 11, 100, 4, 3), 3, 1, (2, 1, 1)), "NO_FEASIBLE_ACTION")

    def test_cut_delay_after_review_cannot_help(self):
        state = ("MODIFYING", 12, 20, 3, 3)
        self.assertEqual(recommend(state, 3, 2, (2, 0, 0)), "CUT_THEN_RECHECK")
        self.assertEqual(recommend(state, 3, 2, (3, 0, 0)), "NO_FEASIBLE_ACTION")

    def test_immediate_cut(self):
        self.assertEqual(recommend(("MODIFYING", 1, 1, 9, 9), 5, 6, (0, 0, 0)), "CUT_THEN_RECHECK")

    def test_cut_exhausts_at_or_before_effect(self):
        for state in (("AVAILABLE", 4, 9, 5, 1), ("AVAILABLE", 5, 9, 5, 1),
                      ("MODIFYING", 9, 5, 1, 5)):
            self.assertEqual(recommend(state, 3, 1, (1, 0, 0)), "NO_FEASIBLE_ACTION")

    def test_noop_cut_never_improves(self):
        self.assertEqual(recommend(("MODIFYING", 1, 1, 1, 1), 1, 1, (0, 1, 1)), "NO_FEASIBLE_ACTION")

    def test_zero_burn_and_zero_initial_reserve(self):
        self.assertEqual(recommend(("AVAILABLE", 1, 1, 0, 0), 1440, 1440), "RESIZE")
        self.assertEqual(recommend(("MODIFYING", 1, 1, 0, 0), 1440, 1440), "WAIT_FOR_AVAILABLE")
        for status in ("AVAILABLE", "MODIFYING"):
            self.assertEqual(recommend((status, 1, 0, 0, 0), 1, 1, (0, 0, 0)), "NO_FEASIBLE_ACTION")

    def test_upper_bounds_do_not_overflow(self):
        self.assertEqual(recommend(("AVAILABLE", 10**9, 10**9, 10**9, 10**9), 1440, 1440, (0, 0, 0)),
                         "CUT_THEN_RECHECK")

    def test_return_type_and_isolation(self):
        result = recommend(INITIAL, 5, 6, AUTHORIZED_CUT)
        self.assertIs(type(result), str)
        self.assertEqual(recommend(AFTER_AVAILABLE, 5, 6, None), "RESIZE")
        self.assertEqual(recommend(INITIAL, 5, 6, AUTHORIZED_CUT), result)

    def test_invalid_state(self):
        class IntChild(int):
            pass
        class StrChild(str):
            pass
        bad = [[], None, (), ("AVAILABLE", 1), ("UNKNOWN", 1, 1, 0, 0),
               ("available", 1, 1, 0, 0), (StrChild("AVAILABLE"), 1, 1, 0, 0),
               ("AVAILABLE", IntChild(1), 1, 0, 0), ("AVAILABLE", 1, False, 0, 0),
               ("AVAILABLE", 1, 1, -1, 0), ("AVAILABLE", 1, 1, 0, 10**9+1),
               ("AVAILABLE", 10**9+1, 1, 0, 0), ("AVAILABLE", 1, 1., 0, 0)]
        for state in bad:
            with self.subTest(state=state), self.assertRaises(ValueError):
                recommend(state, 1, 1)

    def test_invalid_duration_or_unused_cut(self):
        state = ("AVAILABLE", 100, 100, 2, 2)
        for resize, review in [(0, 1), (1, 0), (True, 1), (1, 2.), (1441, 1), (1, 1441)]:
            with self.subTest(resize=resize, review=review), self.assertRaises(ValueError):
                recommend(state, resize, review)
        for cut in ([], (), (-1, 0, 0), (1441, 0, 0), (False, 0, 0), (0, -1, 0),
                    (0, 3, 0), (0, 0, 3), (0, 1.0, 0), (0, 0, True)):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                recommend(state, 1, 1, cut)


if __name__ == "__main__":
    unittest.main()
