import datetime
import io
import os
import unittest
from typing import IO, Any

import zerolog
from zerolog import time


class TestConsoleLogger(unittest.TestCase):
    def test_numbers(self):
        buf = io.BytesIO()
        log = zerolog.new(zerolog.ConsoleWriter(out=buf, no_color=True))
        (log.info().float("float", 1.23).int("small", 123).int("big", 1152921504606846976).msg("msg"))
        got = buf.getvalue().decode().strip()
        want = "None INF msg big=1152921504606846976 float=1.23 small=123"
        self.assertEqual(want, got)


class TestConsoleWriter(unittest.TestCase):
    def test_default_field_formatter(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["foo"])

        w.write(b'{"foo": "DEFAULT"}')

        want = "DEFAULT foo=DEFAULT\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_colorized(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=False)

        w.write(b'{"level": "warn", "message": "Foobar"}')

        want = "\x1b[90mNone\x1b[0m \x1b[33mWRN\x1b[0m \x1b[1mFoobar\x1b[0m\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_no_color_true(self):
        os.environ["NO_COLOR"] = "anything"

        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf)

        w.write(b'{"level": "warn", "message": "Foobar"}')

        want = "None WRN Foobar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

        del os.environ["NO_COLOR"]

    def test_write_fields(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        d = datetime.datetime.fromtimestamp(0, datetime.UTC)
        w.write(f'{{"time": "{d}", "level": "debug", "message": "Foobar", "foo": "bar"}}'.encode())

        want = f"{d.strftime(time.Kitchen)} DBG Foobar foo=bar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_unix_timestamp_input_format(self):
        of = zerolog.TimeFieldFormat
        try:
            zerolog.TimeFieldFormat = zerolog.TimeFormatUnix

            buf = io.BytesIO()
            w = zerolog.ConsoleWriter(out=buf, time_format=time.StampMicro, no_color=True)

            w.write(b'{"time": 1234, "level": "debug", "message": "Foobar", "foo": "bar"}')

            ts = datetime.datetime.fromtimestamp(1234).strftime(time.StampMicro)
            want = f"{ts} DBG Foobar foo=bar\n"
            got = buf.getvalue().decode()
            self.assertEqual(want, got)
        finally:
            zerolog.TimeFieldFormat = of

    def test_no_message_field(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        w.write(b'{"level": "debug", "foo": "bar"}')

        want = "None DBG foo=bar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_no_level_field(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        w.write(b'{"message": "Foobar", "foo": "bar"}')

        want = "None ??? Foobar foo=bar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_colorized_fields(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=False)

        w.write(b'{"level": "warn", "message": "Foobar", "foo": "bar"}')

        want = "\x1b[90mNone\x1b[0m \x1b[33mWRN\x1b[0m \x1b[1mFoobar\x1b[0m \x1b[36mfoo=\x1b[0mbar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_exception_field(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        ts = datetime.datetime.fromtimestamp(0, datetime.UTC)
        d = ts.strftime(time.RFC3339)
        w.write(
            f'{{"time": "{d}", "level": "error", "message": "Foobar", "aaa": "bbb", "exception": "Exception"}}'.encode()
        )

        want = f"{ts.strftime(time.Kitchen)} ERR Foobar exception=Exception aaa=bbb\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_caller_field(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        cwd = os.getcwd()
        path = cwd + "/foo/bar.py"

        ts = datetime.datetime.fromtimestamp(0, datetime.UTC)
        d = ts.strftime(time.RFC3339)
        w.write(f'{{"time": "{d}", "level": "debug", "message": "Foobar", "foo": "bar", "caller": "{path}"}}'.encode())

        want = f"{ts.strftime(time.Kitchen)} DBG foo/bar.py > Foobar foo=bar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_json_field(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        w.write(b'{"level": "debug", "message": "Foobar", "foo": [1, 2, 3], "bar": true}')

        want = "None DBG Foobar bar=True foo=[1, 2, 3]\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_quotes_unsafe_string_fields(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["message"])

        w.write(b'{"message": "msg", "foo": "hello world"}')

        want = 'msg foo="hello world"\n'
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_write_escapes_control_characters_in_fields(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["message"])

        w.write(b'{"message": "msg", "foo": "a\\nb"}')

        want = 'msg foo="a\\nb"\n'
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_time_format_rfc3339_variants(self):
        stamp = datetime.datetime(2006, 1, 2, tzinfo=datetime.UTC)
        cases = [
            (zerolog.TimeFormatRFC3339, "2006-01-02T00:00:00Z"),
            (zerolog.TimeFormatRFC3339Ms, "2006-01-02T00:00:00.000Z"),
            (zerolog.TimeFormatRFC3339Micro, "2006-01-02T00:00:00.000000Z"),
        ]
        for time_format, want in cases:
            buf = io.BytesIO()
            w = zerolog.ConsoleWriter(out=buf, no_color=True, time_format=time_format, parts_order=["time"])
            w.write(f'{{"time": "{stamp.isoformat()}"}}'.encode())
            self.assertEqual(want + "\n", buf.getvalue().decode())

    def test_unix_timestamp_ms_and_micro(self):
        original = zerolog.TimeFieldFormat
        try:
            for time_format, value in [
                (zerolog.TimeFormatUnixMs, 1234000),
                (zerolog.TimeFormatUnixMicro, 1234000000),
            ]:
                zerolog.TimeFieldFormat = time_format
                buf = io.BytesIO()
                w = zerolog.ConsoleWriter(out=buf, no_color=True, time_format=time.StampMicro, parts_order=["time"])
                w.write(f'{{"time": {value}}}'.encode())
                seconds = value / 1000 if time_format == zerolog.TimeFormatUnixMs else value / 1_000_000
                want = datetime.datetime.fromtimestamp(seconds).strftime(time.StampMicro)
                self.assertEqual(want + "\n", buf.getvalue().decode())
        finally:
            zerolog.TimeFieldFormat = original

    def test_marshal_error_is_rendered(self):
        original = zerolog.AnyMarshalFunc

        def fail(value):
            raise ValueError("bad")

        zerolog.AnyMarshalFunc = fail
        try:
            buf = io.BytesIO()
            w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["message"])
            w.write(b'{"message": "msg", "foo": {"bar": 1}}')
            self.assertIn("[error: bad]", buf.getvalue().decode())
        finally:
            zerolog.AnyMarshalFunc = original


class TestConsoleWriterConfig(unittest.TestCase):
    def test_custom_formatters(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(
            out=buf,
            no_color=True,
            format_timestamp=lambda i: "T",
            format_level=lambda i: "L",
            format_caller=lambda i: "C",
            format_message=lambda i: "M",
            format_field_name=lambda i: f"{i}:",
            format_field_value=lambda i: f"v={i}",
            format_exc_field_name=lambda i: f"{i}!",
            format_exc_field_value=lambda i: f"e={i}",
        )

        w.write(b'{"time": 0, "level": "info", "caller": "x", "message": "m", "exception": "err", "foo": "bar"}')

        self.assertEqual("T L C M exception!e=err foo:v=bar\n", buf.getvalue().decode())

    def test_unknown_formatted_level_falls_back(self):
        original = zerolog.FormattedLevels[zerolog.InfoLevel]
        del zerolog.FormattedLevels[zerolog.InfoLevel]
        try:
            buf = io.BytesIO()
            w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["level"])
            w.write(b'{"level": "info"}')
            self.assertEqual("INF\n", buf.getvalue().decode())
        finally:
            zerolog.FormattedLevels[zerolog.InfoLevel] = original

    def test_set_time_format(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True)

        ts = datetime.datetime.fromtimestamp(0, datetime.UTC)
        d = ts.strftime(time.RFC3339)
        w.write(f'{{"time": "{d}", "level": "info", "message": "Foobar"}}'.encode())

        want = f"{ts.strftime(time.Kitchen)} INF Foobar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_set_parts_order(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_order=["message", "level"])

        w.write(b'{"level": "info", "message": "Foobar"}')

        want = "Foobar INF\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_set_parts_exclude(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, parts_exclude=["time"])

        ts = datetime.datetime.fromtimestamp(0, datetime.UTC)
        d = ts.strftime(time.RFC3339)
        w.write(f'{{"time": "{d}", "level": "info", "message": "Foobar"}}'.encode())

        want = "INF Foobar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_set_fields_exclude(self):
        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(out=buf, no_color=True, fields_exclude=["foo"])

        w.write(b'{"level": "info", "message": "Foobar", "foo": "bar", "baz": "quux"}')

        want = "None INF Foobar baz=quux\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_set_format_extra(self):
        def format_extra(evt: dict[str, Any], buf: IO):
            buf.write(b"\nAdditional stacktrace")

        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(
            out=buf,
            no_color=True,
            parts_order=["level", "message"],
            format_extra=format_extra,
        )

        w.write(b'{"level": "info", "message": "Foobar"}')

        want = "INF Foobar\nAdditional stacktrace\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)

    def test_set_format_prepare(self):
        def format_prepare(evt: dict[str, Any]):
            evt["message"] = f"msg={evt['message']}"

        buf = io.BytesIO()
        w = zerolog.ConsoleWriter(
            out=buf,
            no_color=True,
            parts_order=["level", "message"],
            format_prepare=format_prepare,
        )

        w.write(b'{"level": "info", "message": "Foobar"}')

        want = "INF msg=Foobar\n"
        got = buf.getvalue().decode()
        self.assertEqual(want, got)
