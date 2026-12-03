import unittest

from solutions import (
    SlidingWindowRateLimiter, are_anagrams, count_errors_by_service,
    find_duplicates, first_non_repeating_char, has_dependency_cycle,
    longest_failure_streak, merge_intervals, missing_numbers,
    retry_with_backoff, services_above_threshold, top_k_frequent,
    unhealthy_pods,
)


class InterviewSolutionsTests(unittest.TestCase):
    def test_top_k_frequent(self):
        self.assertEqual(top_k_frequent(["db", "5xx", "db", "db", "5xx"], 2),
                         [("db", 3), ("5xx", 2)])
        self.assertEqual(top_k_frequent(["a"], 0), [])

    def test_count_errors_by_service(self):
        lines = [
            "ts=1 service=api level=ERROR message=timeout",
            "ts=2 service=worker level=INFO message=ok",
            "ts=3 service=api level=ERROR message=failed",
        ]
        self.assertEqual(count_errors_by_service(lines), {"api": 2})

    def test_find_duplicates(self):
        self.assertEqual(find_duplicates([1, 2, 2, 3, 1]), {1, 2})

    def test_first_non_repeating_char(self):
        self.assertEqual(first_non_repeating_char("swiss"), "w")
        self.assertIsNone(first_non_repeating_char("aabb"))

    def test_merge_intervals(self):
        self.assertEqual(merge_intervals([[1, 3], [2, 6], [8, 10], [9, 12]]),
                         [[1, 6], [8, 12]])
        with self.assertRaises(ValueError):
            merge_intervals([[3, 1]])

    def test_missing_numbers(self):
        self.assertEqual(missing_numbers([1, 3, 5], 1, 5), [2, 4])

    def test_anagrams(self):
        self.assertTrue(are_anagrams("listen", "silent"))
        self.assertFalse(are_anagrams("hello", "world"))

    def test_unhealthy_pods(self):
        pods = [{"name": "api-1", "status": "Running"},
                {"name": "api-2", "status": "CrashLoopBackOff"}]
        self.assertEqual(unhealthy_pods(pods), [pods[1]])

    def test_services_above_threshold(self):
        self.assertEqual(services_above_threshold({"api": 80, "db": 95}, 90),
                         {"db": 95})

    def test_retry_with_backoff(self):
        attempts = {"count": 0}
        delays = []

        def flaky():
            attempts["count"] += 1
            if attempts["count"] < 3:
                raise RuntimeError("temporary")
            return "ok"

        self.assertEqual(retry_with_backoff(flaky, sleep=delays.append), "ok")
        self.assertEqual(delays, [1.0, 2.0])

    def test_retry_raises_final_exception(self):
        def always_fails():
            raise ValueError("bad")
        with self.assertRaisesRegex(ValueError, "bad"):
            retry_with_backoff(always_fails, max_attempts=2, sleep=lambda _: None)

    def test_sliding_window_rate_limiter(self):
        limiter = SlidingWindowRateLimiter(limit=2, window_seconds=10)
        self.assertTrue(limiter.allow("client", 1))
        self.assertTrue(limiter.allow("client", 2))
        self.assertFalse(limiter.allow("client", 3))
        self.assertTrue(limiter.allow("client", 12))

    def test_dependency_cycle(self):
        self.assertFalse(has_dependency_cycle(
            {"api": ["auth"], "auth": ["db"], "db": []}))
        self.assertTrue(has_dependency_cycle(
            {"api": ["auth"], "auth": ["db"], "db": ["api"]}))

    def test_longest_failure_streak(self):
        self.assertEqual(longest_failure_streak(
            [False, True, True, False, True, True, True]), 3)


if __name__ == "__main__":
    unittest.main()
