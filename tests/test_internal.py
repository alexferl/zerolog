import unittest

from zerolog.internal.util.atomic import Int
from zerolog.internal.util.time import convert_offset


class TestAtomicInt(unittest.TestCase):
    def test_operations(self):
        value = Int()

        self.assertEqual(0, value.load())
        self.assertEqual(1, value.add(1))
        self.assertEqual(2, value.store(2))
        self.assertTrue(value.compare_and_swap(2, 3))
        self.assertFalse(value.compare_and_swap(2, 4))
        self.assertEqual(3, value.swap(5))
        self.assertEqual(5, value.load())


class TestConvertOffset(unittest.TestCase):
    def test_utc_offset_is_replaced(self):
        self.assertEqual("2020-01-01T00:00:00Z", convert_offset("2020-01-01T00:00:00+00:00"))

    def test_other_offset_is_unchanged(self):
        self.assertEqual("2020-01-01T00:00:00+01:00", convert_offset("2020-01-01T00:00:00+01:00"))
