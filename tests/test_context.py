import io
import json
import unittest
from datetime import UTC, datetime

import zerolog
from zerolog.encoder_json import decode_if_binary_to_string


class TestContext(unittest.TestCase):
    def setUp(self):
        self.out = io.BytesIO()
        self.log = zerolog.new(self.out)
        self._exception_marshal_func = zerolog.ExceptionMarshalFunc

    def tearDown(self):
        zerolog.ExceptionMarshalFunc = self._exception_marshal_func

    def _emit(self, context):
        event = context.logger().log()
        self.assertIsNotNone(event)
        event.msg("")
        return json.loads(decode_if_binary_to_string(self.out.getvalue()))

    def test_fields(self):
        ctx = self.log.ctx()
        ctx.any("any", {"a": 1})
        ctx.bool("bool", True)
        ctx.bools("bools", [True, False])
        ctx.float("float", 1.5)
        ctx.floats("floats", [1.5, 2.5])
        ctx.int("int", 1)
        ctx.ints("ints", [1, 2])
        ctx.str("str", "value")
        ctx.strs("strs", ["a", "b"])
        ctx.time("time", datetime(2006, 1, 2, tzinfo=UTC))
        ctx.stack()

        data = self._emit(ctx)

        self.assertEqual({"a": 1}, data["any"])
        self.assertEqual(True, data["bool"])
        self.assertEqual([True, False], data["bools"])
        self.assertEqual(1.5, data["float"])
        self.assertEqual([1.5, 2.5], data["floats"])
        self.assertEqual(1, data["int"])
        self.assertEqual([1, 2], data["ints"])
        self.assertEqual("value", data["str"])
        self.assertEqual(["a", "b"], data["strs"])
        self.assertEqual("2006-01-02T00:00:00.000Z", data["time"])

    def test_timestamp_and_caller(self):
        data = self._emit(self.log.ctx().timestamp().caller())

        self.assertIn("time", data)
        self.assertIn("caller", data)

    def test_caller_with_skip_frame_count(self):
        data = self._emit(self.log.ctx().caller_with_skip_frame_count(1))

        self.assertIn("caller", data)

    def test_exc_string(self):
        zerolog.ExceptionMarshalFunc = lambda e: "boom"

        data = self._emit(self.log.ctx().exc(Exception("ignored")))

        self.assertEqual("boom", data["exception"])

    def test_exc_exception(self):
        zerolog.ExceptionMarshalFunc = lambda e: e

        data = self._emit(self.log.ctx().exc(ValueError("bad")))

        self.assertEqual("bad", data["exception"])

    def test_exc_none(self):
        zerolog.ExceptionMarshalFunc = lambda e: None

        data = self._emit(self.log.ctx().exc(Exception("ignored")))

        self.assertNotIn("exception", data)

    def test_exc_mapping(self):
        zerolog.ExceptionMarshalFunc = lambda e: {"error": "bad"}

        data = self._emit(self.log.ctx().exc(Exception("ignored")))

        self.assertEqual({"error": "bad"}, data["exception"])
