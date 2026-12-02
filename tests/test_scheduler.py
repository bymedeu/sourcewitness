import unittest

from sourcewitness.scheduler import Scheduler, Task


class SchedulerTests(unittest.TestCase):
    def test_dependency_and_reassignment(self):
        scheduler = Scheduler(
            [Task("map"), Task("review", ("map",)), Task("verify", ("review",))],
            max_workers=1,
        )
        self.assertEqual(scheduler.admit(), "map")
        self.assertIsNone(scheduler.admit())
        scheduler.complete("map")
        self.assertEqual(scheduler.admit(), "review")
        scheduler.complete("review")
        self.assertEqual(scheduler.admit(), "verify")

    def test_shared_expensive_budget(self):
        scheduler = Scheduler(
            [Task("compile", kind="compile"), Task("fuzz", kind="fuzz"), Task("review")]
        )
        self.assertEqual(scheduler.admit(), "compile")
        self.assertEqual(scheduler.admit(), "review")
        self.assertIsNone(scheduler.admit())
        scheduler.complete("compile")
        self.assertEqual(scheduler.admit(), "fuzz")

    def test_memory_and_pressure(self):
        scheduler = Scheduler(
            [Task("large", memory_bytes=101), Task("small", memory_bytes=50)],
            memory_bytes=100,
        )
        scheduler.pressure = True
        self.assertIsNone(scheduler.admit())
        scheduler.pressure = False
        self.assertEqual(scheduler.admit(), "small")
        scheduler.complete("small", success=False)
        self.assertEqual(scheduler.telemetry()["tasks"][1]["state"], "blocked")

    def test_cycles_and_invalid_dependencies(self):
        for tasks in [
            [Task("a", ("b",))],
            [Task("a", ("b",)), Task("b", ("a",))],
            [Task("a"), Task("a")],
        ]:
            with self.assertRaises(ValueError):
                Scheduler(tasks)

    def test_benchmark_exclusive(self):
        scheduler = Scheduler([Task("benchmark", kind="benchmark"), Task("review")])
        self.assertEqual(scheduler.admit(), "benchmark")
        self.assertIsNone(scheduler.admit())
