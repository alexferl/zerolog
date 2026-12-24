import unittest

from zerolog.level import DebugLevel, Level, NoLevel, parse_level


class TestLevel(unittest.TestCase):
    def test_parse_known_levels(self):
        self.assertEqual(DebugLevel, parse_level("debug"))
        self.assertEqual(NoLevel, parse_level(""))

    def test_parse_invalid_level_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_level("invalid")

    def test_disabled_level_string(self):
        self.assertEqual("disabled", Level.Disabled.string())
