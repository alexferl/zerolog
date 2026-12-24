from __future__ import annotations

from datetime import datetime
from typing import Any

import zerolog
from zerolog import constants
from zerolog.internal.util.time import convert_offset

LEFT_BRACE = 123  # {

_ESCAPES = {
    '"': b'\\"',
    "\\": b"\\\\",
    "\b": b"\\b",
    "\f": b"\\f",
    "\n": b"\\n",
    "\r": b"\\r",
    "\t": b"\\t",
}


def _needs_escape(ch: str) -> bool:
    return ord(ch) < 0x20 or ord(ch) == 0x7F or ch in _ESCAPES


def _encode_escape(ch: str) -> bytes:
    if ch in _ESCAPES:
        return _ESCAPES[ch]
    return f"\\u{ord(ch):04x}".encode()


class Encoder:
    # append_begin_marker inserts a map start into the dst byte array.
    @staticmethod
    def append_begin_marker(dst: bytes) -> bytes:
        return dst + b"{"

    # append_end_marker inserts a map end into the dst byte array.
    @staticmethod
    def append_end_marker(dst: bytes) -> bytes:
        return dst + b"}"

    # append_any marshals the input to a string and
    # appends the encoded string to the input byte slice.
    def append_any(self, dst: bytes, val: Any) -> bytes:
        try:
            marshaled = zerolog.AnyMarshalFunc(val)
        except Exception as exc:
            return self.append_string(dst, f"marshaling error: {exc}")

        return dst + f"{marshaled}".encode()

    # append_bool converts the input bool to a string and
    # appends the encoded string to the input byte slice.
    @staticmethod
    def append_bool(dst: bytes, val: bool) -> bytes:
        return dst + str(val).lower().encode()

    # append_bools encodes the input bools to json and
    # appends the encoded string list to the input byte slice.
    @staticmethod
    def append_bools(dst: bytes, vals: list[bool]) -> bytes:
        if not vals:
            return dst + b"[]"

        dst += b"["
        dst += str(vals[0]).lower().encode()
        for val in vals[1:]:
            dst += b","
            dst += str(val).lower().encode()
        dst += b"]"
        return dst

    # append_float converts the input float to a string and
    # appends the encoded string to the input byte slice.
    @staticmethod
    def append_float(dst: bytes, val: float) -> bytes:
        return dst + str(val).encode()

    # append_floats encodes the input floats to json and
    # appends the encoded string list to the input byte slice.
    @staticmethod
    def append_floats(dst: bytes, vals: list[float]) -> bytes:
        if not vals:
            return dst + b"[]"

        dst += b"["
        dst += str(vals[0]).encode()
        for val in vals[1:]:
            dst += b","
            dst += str(val).encode()
        dst += b"]"
        return dst

    # append_int converts the input int to a string and
    # appends the encoded string to the input byte slice.
    @staticmethod
    def append_int(dst: bytes, val: int) -> bytes:
        return dst + str(val).encode()

    # append_ints encodes the input ints to json and
    # appends the encoded string list to the input byte slice.
    @staticmethod
    def append_ints(dst: bytes, vals: list[int]) -> bytes:
        if not vals:
            return dst + b"[]"

        dst += b"["
        dst += str(vals[0]).encode()
        for val in vals[1:]:
            dst += b","
            dst += str(val).encode()
        dst += b"]"
        return dst

    # append_line_break appends a line break.
    @staticmethod
    def append_line_break(dst: bytes) -> bytes:
        return dst + b"\n"

    # append_key appends a new key to the output JSON.
    def append_key(self, dst: bytes, key: str) -> bytes:
        if dst and dst[-1] != LEFT_BRACE:
            dst += b","

        dst = self.append_string(dst, key)
        return dst + b":"

    @staticmethod
    def append_string(dst: bytes, s: str) -> bytes:
        dst += b'"'
        for i, ch in enumerate(s):
            if _needs_escape(ch):
                dst += s[:i].encode("utf-8")
                dst = append_string_complex(dst, s, i)
                return dst + b'"'

        dst += s.encode("utf-8")
        return dst + b'"'

    # append_strings encodes the input strings to json and
    # appends the encoded string list to the input byte slice.
    def append_strings(self, dst: bytes, vals: list[str]) -> bytes:
        if not vals:
            return dst + b"[]"

        dst += b"["
        dst = self.append_string(dst, vals[0])
        for val in vals[1:]:
            dst += b","
            dst = self.append_string(dst, val)
        return dst + b"]"

    # append_time formats the input time with the given format
    # and appends the encoded string to the input byte slice.
    def append_time(self, dst: bytes, t: datetime, fmt: str) -> bytes:
        match fmt:
            case constants.TimeFormatUnix:
                return self.append_int(dst, int(t.timestamp()))
            case constants.TimeFormatUnixMs:
                return self.append_int(dst, int(t.timestamp() * 1000))
            case constants.TimeFormatUnixMicro:
                return self.append_int(dst, int(t.timestamp() * 1000000))
            case constants.TimeFormatRFC3339:
                return self.append_string(dst, convert_offset(t.isoformat(timespec="seconds")))
            case constants.TimeFormatRFC3339Ms:
                return self.append_string(dst, convert_offset(t.isoformat(timespec="milliseconds")))
            case constants.TimeFormatRFC3339Micro:
                return self.append_string(dst, convert_offset(t.isoformat(timespec="microseconds")))
            case _:
                return self.append_string(dst, t.strftime(fmt))

    # append_object_data takes in an object that is already in a byte array
    # and adds it to the dst.
    @staticmethod
    def append_object_data(dst: bytes, o: bytes) -> bytes:
        if not o:
            return dst

        # Three conditions apply here:
        # 1. new content starts with '{' - which should be dropped   OR
        # 2. new content starts with '{' - which should be replaced with ','
        #    to separate with existing content OR
        # 3. existing content has already other fields
        if o[0] == LEFT_BRACE:
            if len(dst) > 1:
                dst += b","
            o = o[1:]
        elif len(dst) > 1:
            dst += b","
        return dst + o


# append_string_complex is used by append_string to take over an in
# progress JSON string encoding that encountered a character that needs
# to be encoded.
def append_string_complex(dst: bytes, s: str, i: int) -> bytes:
    start = i
    while i < len(s):
        ch = s[i]
        if _needs_escape(ch):
            if start < i:
                dst += s[start:i].encode("utf-8")
            dst += _encode_escape(ch)
            start = i + 1
        i += 1

    if start < len(s):
        dst += s[start:].encode("utf-8")
    return dst
