import unittest
from dataclasses import dataclass
from unittest import mock

from zerolog import Level
from zerolog.sampler import BasicSampler, BurstSampler, LevelSampler, RandomSampler, Sampler


class TestSampler(unittest.TestCase):
    def test_zero_basic_sampler(self):
        self.assertFalse(BasicSampler(0).sample(Level.DebugLevel))

    def test_zero_random_sampler(self):
        self.assertFalse(RandomSampler(0).sample(Level.DebugLevel))

    def test_random_sampler(self):
        with mock.patch("zerolog.sampler.random.randrange", return_value=0) as randrange:
            self.assertTrue(RandomSampler(5).sample(Level.DebugLevel))
            randrange.assert_called_once_with(5)

        with mock.patch("zerolog.sampler.random.randrange", return_value=1):
            self.assertFalse(RandomSampler(5).sample(Level.DebugLevel))

    def test_burst_sampler_without_next_sampler(self):
        self.assertFalse(BurstSampler(0, 0).sample(Level.DebugLevel))

    def test_burst_sampler_with_next_sampler(self):
        self.assertTrue(BurstSampler(0, 0, BasicSampler(1)).sample(Level.DebugLevel))

    def test_burst_sampler_counter_swap_failure(self):
        sampler = BurstSampler(1, 1)
        reset_at = mock.Mock()
        reset_at.load.return_value = 0
        reset_at.compare_and_swap.return_value = False
        sampler._reset_at = reset_at

        self.assertEqual(2, sampler._inc())

    def test_level_sampler(self):
        cases = [
            (Level.TraceLevel, "trace_sampler"),
            (Level.DebugLevel, "debug_sampler"),
            (Level.InfoLevel, "info_sampler"),
            (Level.WarnLevel, "warn_sampler"),
            (Level.ErrorLevel, "error_sampler"),
        ]
        for level, field in cases:
            sampler = LevelSampler(**{field: BasicSampler(1)})
            self.assertTrue(sampler.sample(level))

        empty = LevelSampler()
        for level in [
            Level.TraceLevel,
            Level.DebugLevel,
            Level.InfoLevel,
            Level.WarnLevel,
            Level.ErrorLevel,
            Level.FatalLevel,
        ]:
            self.assertTrue(empty.sample(level))

    def test_samplers(self):
        @dataclass
        class TestCase:
            name: str
            sampler: Sampler
            total: int
            want_min: int
            want_max: int

        tests = [
            TestCase("basic_sampler_1", BasicSampler(1), 100, 100, 100),
            TestCase("basic_sampler_5", BasicSampler(5), 100, 20, 20),
            TestCase("burst_sampler", BurstSampler(20, 1), 100, 20, 20),
            TestCase("burst_sampler_next", BurstSampler(20, 1, BasicSampler(5)), 120, 40, 40),
        ]

        for t in tests:
            got = 0
            for _ in range(t.total, 0, -1):
                if t.sampler.sample(Level.DebugLevel):
                    got += 1

            msg = f"{t.name}.sample(0) == true {got} on {t.total}, want [{t.want_min}, {t.want_max}]"
            self.assertFalse(got < t.want_min or got > t.want_max, msg)
