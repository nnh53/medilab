"""test_shards.py splits classes by measured time, and test_shard_times.py measures them from shard output."""

import unittest

import test_shard_times
import test_shards


def log(shard, clock, message):
    return (
        f"ci\ttests\t2026-12-01T09:00:00Z [shard {shard}] 2026-12-01 {clock} 15 INFO medilab_test_{shard} {message}\n"
    )


class TestShards(unittest.TestCase):
    def test_a_measured_class_weighs_its_seconds(self):
        weights = test_shards.class_weights({"/a:Slow": 1, "/a:Fast": 9}, {"/a:Slow": 60.0, "/a:Fast": 3.0})
        self.assertEqual(weights, {"/a:Slow": 60.0, "/a:Fast": 3.0})

    def test_an_unmeasured_class_weighs_its_methods_at_the_average_measured_method(self):
        weights = test_shards.class_weights({"/a:Known": 4, "/a:New": 3}, {"/a:Known": 20.0})
        self.assertEqual(weights["/a:New"], 15.0)

    def test_without_any_time_a_class_weighs_its_methods(self):
        self.assertEqual(test_shards.class_weights({"/a:New": 3}, {}), {"/a:New": 3})

    def test_the_split_balances_seconds_not_class_counts(self):
        weights = {"/a:Slow": 60.0, "/a:B": 20.0, "/a:C": 20.0, "/a:D": 20.0}
        shards, loads = test_shards.split(weights, 2)
        self.assertEqual(shards, [["/a:Slow"], ["/a:B", "/a:C", "/a:D"]])
        self.assertEqual(loads, [60.0, 60.0])

    def test_a_class_runs_until_the_next_class_or_the_end_of_its_shard(self):
        lines = [
            log(1, "09:00:00,000", "odoo.addons.sol_a.tests.test_one: Starting TestOne.test_first ..."),
            log(2, "09:00:01,000", "odoo.addons.sol_b.tests.test_other: Starting TestOther.test_first ..."),
            log(1, "09:00:04,500", "odoo.addons.sol_a.tests.test_one: Starting TestOne.test_second ..."),
            log(1, "09:00:10,000", "odoo.addons.sol_a.tests.test_two: Starting TestTwo.test_first ..."),
            log(1, "09:00:12,000", "odoo.service.server: 3 post-tests in 12.00s, 40 queries"),
            log(2, "09:00:31,000", "odoo.service.server: 1 post-tests in 30.00s, 10 queries"),
        ]
        self.assertEqual(
            test_shard_times.class_times(lines),
            {"/sol_a:TestOne": 10.0, "/sol_a:TestTwo": 2.0, "/sol_b:TestOther": 30.0},
        )

    def test_a_shard_number_reused_by_another_runner_starts_fresh(self):
        lines = [
            log(1, "09:00:00,000", "odoo.addons.sol_a.tests.test_one: Starting TestOne.test_first ..."),
            log(1, "09:00:05,000", "odoo.service.server: 1 post-tests in 5.00s, 4 queries"),
            log(1, "08:00:00,000", "odoo.addons.sol_demo.tests.test_demo: Starting TestDemo.test_first ..."),
            log(1, "08:00:07,000", "odoo.service.server: 1 post-tests in 7.00s, 4 queries"),
        ]
        self.assertEqual(test_shard_times.class_times(lines), {"/sol_a:TestOne": 5.0, "/sol_demo:TestDemo": 7.0})


if __name__ == "__main__":
    unittest.main()
