import unittest

from zerolog.stacktrace import marshal_stack


def inner() -> None:
    raise ValueError("boom")


def outer() -> None:
    inner()


class TestStacktrace(unittest.TestCase):
    def test_marshal_stack(self):
        error = None
        try:
            outer()
        except ValueError as exc:
            error = exc

        self.assertIsNotNone(error)
        stack = marshal_stack(error)

        self.assertTrue(stack)
        self.assertTrue(all({"source", "line", "func"} <= set(frame) for frame in stack))
        self.assertTrue(any(frame["func"] == "outer" for frame in stack))
