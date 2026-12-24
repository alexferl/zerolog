import contextlib
import io
import json
import unittest
from datetime import UTC, datetime

import zerolog
from zerolog.encoder_json import decode_if_binary_to_string


class FailingWriter:
    def write(self, data: bytes) -> int:
        raise OSError("write failed")

    def seek(self, position: int) -> int:
        return 0


class TestEvent(unittest.TestCase):
    def setUp(self):
        self.out = io.BytesIO()
        self.log = zerolog.new(self.out)
        self._exception_handler = zerolog.ExceptionHandler
        self._exception_marshal_func = zerolog.ExceptionMarshalFunc
        self._exception_stack_marshaler = zerolog.ExceptionStackMarshaler

    def tearDown(self):
        zerolog.ExceptionHandler = self._exception_handler
        zerolog.ExceptionMarshalFunc = self._exception_marshal_func
        zerolog.ExceptionStackMarshaler = self._exception_stack_marshaler

    def _read(self):
        return json.loads(decode_if_binary_to_string(self.out.getvalue()))

    def test_discard_and_func(self):
        event = self.log.info()
        self.assertIsNotNone(event)
        called = []

        event.func(lambda e: called.append(e))
        self.assertEqual([event], called)

        event.discard()
        self.assertFalse(event.enabled())
        event.msg("ignored")

        self.assertEqual(b"", self.out.getvalue())

    def test_func_on_disabled_event(self):
        event = self.log.info()
        self.assertIsNotNone(event)
        event.discard()
        called = []

        event.func(lambda e: called.append(e))

        self.assertEqual([], called)

    def test_caller_skip_frame(self):
        event = self.log.info()
        self.assertIsNotNone(event)

        event.caller_skip_frame(1).caller().msg("")

        data = self._read()
        self.assertIn("caller", data)
        self.assertEqual("info", data["level"])

    def test_caller_out_of_range(self):
        event = self.log.info()
        self.assertIsNotNone(event)

        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            event.caller(9999).msg("")

        self.assertIn("could not get traceback", stderr.getvalue())
        self.assertEqual("info", self._read()["level"])

    def test_exception_handler_is_called(self):
        seen = []
        zerolog.ExceptionHandler = seen.append
        log = zerolog.new(FailingWriter())

        log.info().msg("failure")

        self.assertEqual(1, len(seen))
        self.assertIsInstance(seen[0], OSError)

    def test_default_exception_handler_prints(self):
        zerolog.ExceptionHandler = None
        log = zerolog.new(FailingWriter())

        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            log.info().msg("failure")

        self.assertIn("could not write event", stderr.getvalue())

    def test_exc_marshal_none(self):
        zerolog.ExceptionMarshalFunc = lambda e: None
        event = self.log.info()
        self.assertIsNotNone(event)

        event.exc(Exception("ignored")).msg("")

        self.assertNotIn("exception", self._read())

    def test_exc_marshal_string(self):
        zerolog.ExceptionMarshalFunc = lambda e: "boom"
        event = self.log.info()
        self.assertIsNotNone(event)

        event.exc(Exception("ignored")).msg("")

        self.assertEqual("boom", self._read()["exception"])

    def test_exc_marshal_exception(self):
        zerolog.ExceptionMarshalFunc = lambda e: ValueError("bad")
        event = self.log.info()
        self.assertIsNotNone(event)

        event.exc(Exception("ignored")).msg("")

        self.assertEqual("bad", self._read()["exception"])

    def test_exc_marshal_mapping(self):
        zerolog.ExceptionMarshalFunc = lambda e: {"error": "bad"}
        event = self.log.info()
        self.assertIsNotNone(event)

        event.exc(Exception("ignored")).msg("")

        self.assertEqual({"error": "bad"}, self._read()["exception"])

    def test_stack_marshaler_string(self):
        zerolog.ExceptionStackMarshaler = lambda e: "trace"
        event = self.log.info()
        self.assertIsNotNone(event)

        event.stack().exc(Exception("boom")).msg("")

        data = self._read()
        self.assertEqual("trace", data["stack"])
        self.assertEqual("boom", data["exception"])

    def test_stack_marshaler_exception(self):
        zerolog.ExceptionStackMarshaler = lambda e: ValueError("stack error")
        event = self.log.info()
        self.assertIsNotNone(event)

        event.stack().exc(Exception("boom")).msg("")

        data = self._read()
        self.assertEqual("stack error", data["exception"])
        self.assertNotIn("stack", data)

    def test_stack_marshaler_mapping(self):
        zerolog.ExceptionStackMarshaler = lambda e: {"frames": 1}
        event = self.log.info()
        self.assertIsNotNone(event)

        event.stack().exc(Exception("boom")).msg("")

        data = self._read()
        self.assertEqual({"frames": 1}, data["stack"])
        self.assertEqual("boom", data["exception"])

    def test_timestamp_and_time(self):
        event = self.log.info()
        self.assertIsNotNone(event)
        stamp = datetime(2006, 1, 2, tzinfo=UTC)

        event.timestamp().time("custom", stamp).msg("")

        data = self._read()
        self.assertIn("time", data)
        self.assertEqual("2006-01-02T00:00:00.000Z", data["custom"])
