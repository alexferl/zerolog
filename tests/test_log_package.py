import io
import json
import unittest

import zerolog
from zerolog import log
from zerolog.encoder_json import decode_if_binary_to_string
from zerolog.hook import HookFunc


class TestLogPackage(unittest.TestCase):
    def setUp(self):
        self.out = io.BytesIO()
        self._global_logger = zerolog.GlobalLogger
        self._global_level = zerolog.global_level()
        zerolog.GlobalLogger = zerolog.new(self.out).level(zerolog.TraceLevel)
        zerolog.set_global_level(zerolog.TraceLevel)

    def tearDown(self):
        zerolog.GlobalLogger = self._global_logger
        zerolog.set_global_level(self._global_level)

    def _read(self):
        return decode_if_binary_to_string(self.out.getvalue())

    def test_levels(self):
        log.trace().msg("trace")
        log.debug().msg("debug")
        log.info().msg("info")
        log.warn().msg("warn")
        log.error().msg("error")
        log.with_level(zerolog.InfoLevel).msg("with_level")
        log.log().msg("log")

        lines = [json.loads(line) for line in self._read().strip().splitlines()]

        self.assertEqual(
            ["trace", "debug", "info", "warn", "error", "info", None],
            [line.get("level") for line in lines],
        )

    def test_print(self):
        log.print("hello", " ", "world")

        data = json.loads(self._read())

        self.assertEqual("debug", data["level"])
        self.assertEqual("hello world", data["message"])

    def test_exc(self):
        log.exc(ValueError("bad")).msg("")

        data = json.loads(self._read())

        self.assertEqual("error", data["level"])
        self.assertEqual("bad", data["exception"])

    def test_ctx(self):
        logger = log.ctx().str("ctx", "value").logger()
        logger.info().msg("")

        data = json.loads(self._read())

        self.assertEqual("value", data["ctx"])

    def test_level(self):
        log.level(zerolog.InfoLevel).info().msg("level")

        data = json.loads(self._read())

        self.assertEqual("info", data["level"])

    def test_sample(self):
        log.sample(zerolog.BasicSampler(1)).info().msg("sample")

        data = json.loads(self._read())

        self.assertEqual("info", data["level"])

    def test_hook(self):
        def add_hook(event, level, message):
            event.str("hooked", "yes")

        log.hook(HookFunc(add_hook)).info().msg("")

        data = json.loads(self._read())

        self.assertEqual("yes", data["hooked"])

    def test_output(self):
        other = io.BytesIO()

        log.output(other).info().msg("output")

        data = json.loads(decode_if_binary_to_string(other.getvalue()))

        self.assertEqual("output", data["message"])

    def test_fatal(self):
        with self.assertRaises(SystemExit):
            log.fatal().msg("fatal")

        data = json.loads(self._read())

        self.assertEqual("fatal", data["level"])
        self.assertEqual("fatal", data["message"])
