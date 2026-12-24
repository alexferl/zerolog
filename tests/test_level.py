import unittest

from zerolog.level import DebugLevel, Level, NoLevel, parse_level


class TestLevel(unittest.TestCase):
    def test_all_level_strings(self):
        cases = [
            ("trace", Level.TraceLevel),
            ("debug", Level.DebugLevel),
            ("info", Level.InfoLevel),
            ("warn", Level.WarnLevel),
            ("error", Level.ErrorLevel),
            ("fatal", Level.FatalLevel),
            ("disabled", Level.Disabled),
            ("", Level.NoLevel),
        ]
        for text, level in cases:
            self.assertEqual(level, parse_level(text))
            self.assertEqual(text, level.string())

        self.assertEqual("info", str(Level.InfoLevel))

    def test_parse_known_levels(self):
        self.assertEqual(DebugLevel, parse_level("debug"))
        self.assertEqual(NoLevel, parse_level(""))

    def test_parse_invalid_level_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_level("invalid")

    def test_disabled_level_string(self):
        self.assertEqual("disabled", Level.Disabled.string())
