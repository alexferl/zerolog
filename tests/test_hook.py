import io
import unittest
from collections.abc import Callable
from dataclasses import dataclass

import zerolog
from zerolog import Level, Logger
from zerolog.context import CallerHook
from zerolog.encoder_json import decode_if_binary_to_string
from zerolog.hook import HookFunc, LevelHook, new_level_hook

level_name_hook = HookFunc(
    lambda e, level, msg: e.str("level_name", level.string() if level != Level.NoLevel else "nolevel")
)
simple_hook = HookFunc(
    lambda e, level, msg: (
        e.bool("has_level", level != Level.NoLevel),
        e.str("test", "logged"),
    )
)
copy_hook = HookFunc(
    lambda e, level, msg: (
        e.bool("copy_has_level", level != Level.NoLevel),
        e.str("copy_level", level.string()) if level != Level.NoLevel else None,
        e.str("copy_msg", msg),
    )
)
discard_hook = HookFunc(lambda e, level, message: e.discard())


class FakeEvent:
    skip = None

    def caller(self, skip):
        self.skip = skip


class TestCallerHook(unittest.TestCase):
    def test_uses_own_skip_frame_count(self):
        event = FakeEvent()

        CallerHook(caller_skip_frame_count=7).run(event, Level.InfoLevel, "")

        self.assertEqual(10, event.skip)

    def test_uses_global_skip_frame_count_by_default(self):
        event = FakeEvent()

        CallerHook().run(event, Level.InfoLevel, "")

        self.assertEqual(zerolog.CallerSkipFrameCount + 3, event.skip)


class RecordingHook:
    def __init__(self):
        self.calls = []

    def run(self, event, level, message):
        self.calls.append((level, message))


class TestLevelHook(unittest.TestCase):
    def test_new_level_hook(self):
        self.assertIsInstance(new_level_hook(), LevelHook)

    def test_empty_hooks(self):
        hook = LevelHook()
        for level in [
            Level.TraceLevel,
            Level.DebugLevel,
            Level.InfoLevel,
            Level.WarnLevel,
            Level.ErrorLevel,
            Level.FatalLevel,
            Level.NoLevel,
            Level.Disabled,
        ]:
            hook.run(FakeEvent(), level, "")

    def test_matching_hooks(self):
        hooks = {
            level: RecordingHook()
            for level in [
                Level.TraceLevel,
                Level.DebugLevel,
                Level.InfoLevel,
                Level.WarnLevel,
                Level.ErrorLevel,
                Level.FatalLevel,
                Level.NoLevel,
            ]
        }
        hook = LevelHook(
            no_level_hook=hooks[Level.NoLevel],
            trace_hook=hooks[Level.TraceLevel],
            debug_hook=hooks[Level.DebugLevel],
            info_hook=hooks[Level.InfoLevel],
            warn_hook=hooks[Level.WarnLevel],
            error_hook=hooks[Level.ErrorLevel],
            fatal_hook=hooks[Level.FatalLevel],
        )

        for level, recorder in hooks.items():
            hook.run(FakeEvent(), level, "message")
            self.assertEqual([(level, "message")], recorder.calls)

        hook.run(FakeEvent(), Level.Disabled, "ignored")
        for recorder in hooks.values():
            self.assertEqual(1, len(recorder.calls))


class TestHook(unittest.TestCase):
    def test_hooks(self):
        @dataclass
        class TestCase:
            name: str
            want: str
            test: Callable[[Logger], None]

        tests = [
            TestCase(
                "Message",
                '{"level_name":"nolevel","message":"test message"}\n',
                lambda lgr: (log.hook(level_name_hook), log.log().msg("test message")),
            ),
            TestCase(
                "NoLevel",
                '{"level_name":"nolevel"}\n',
                lambda lgr: (log.hook(level_name_hook), log.log().msg("")),
            ),
            TestCase(
                "Print",
                '{"level":"debug","level_name":"debug"}\n',
                lambda lgr: (log.hook(level_name_hook), log.print("")),
            ),
            TestCase(
                "Error",
                '{"level":"error","level_name":"error"}\n',
                lambda lgr: (log.hook(level_name_hook), log.error().msg("")),
            ),
            TestCase(
                "Copy/1",
                '{"copy_has_level":false,"copy_msg":""}\n',
                lambda lgr: (log.hook(copy_hook), log.log().msg("")),
            ),
            TestCase(
                "Copy/2",
                (
                    '{"level":"info","copy_has_level":true,"copy_level":"info",'
                    '"copy_msg":"a message","message":"a message"}\n'
                ),
                lambda lgr: (log.hook(copy_hook), log.info().msg("a message")),
            ),
            TestCase(
                "Multi",
                '{"level":"error","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    log.hook(level_name_hook).hook(simple_hook),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Multi/Message",
                '{"level":"error","level_name":"error","has_level":true,"test":"logged","message":"a message"}\n',
                lambda lgr: (
                    log.hook(level_name_hook).hook(simple_hook),
                    log.error().msg("a message"),
                ),
            ),
            TestCase(
                "Output/single/pre",
                '{"level":"error","level_name":"error"}\n',
                lambda lgr: (
                    ignored := io.BytesIO(),
                    log := zerolog.new(ignored).hook(level_name_hook).output(lgr._w),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Output/single/post",
                '{"level":"error","level_name":"error"}\n',
                lambda lgr: (
                    ignored := io.BytesIO(),
                    log := zerolog.new(ignored).output(lgr._w).hook(level_name_hook),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Output/multi/pre",
                '{"level":"error","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    ignored := io.BytesIO(),
                    log := zerolog.new(ignored).hook(level_name_hook).hook(simple_hook).output(lgr._w),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Output/multi/post",
                '{"level":"error","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    ignored := io.BytesIO(),
                    log := zerolog.new(ignored).output(lgr._w).hook(level_name_hook).hook(simple_hook),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Output/mixed",
                '{"level":"error","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    ignored := io.BytesIO(),
                    log := zerolog.new(ignored).hook(level_name_hook).output(lgr._w).hook(simple_hook),
                    log.error().msg(""),
                ),
            ),
            TestCase(
                "Ctx/single/pre",
                '{"level":"error","ctx":"pre","level_name":"error"}\n',
                lambda lgr: (
                    logger := log.hook(level_name_hook).ctx().str("ctx", "pre").logger(),
                    logger.error().msg(""),
                ),
            ),
            TestCase(
                "Ctx/single/post",
                '{"level":"error","ctx":"post","level_name":"error"}\n',
                lambda lgr: (
                    logger := log.ctx().str("ctx", "post").logger().hook(level_name_hook),
                    logger.error().msg(""),
                ),
            ),
            TestCase(
                "Ctx/multi/pre",
                '{"level":"error","ctx":"pre","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    logger := log.hook(level_name_hook).hook(simple_hook).ctx().str("ctx", "pre").logger(),
                    logger.error().msg(""),
                ),
            ),
            TestCase(
                "Ctx/multi/post",
                '{"level":"error","ctx":"pre","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    logger := log.ctx().str("ctx", "pre").logger().hook(level_name_hook).hook(simple_hook),
                    logger.error().msg(""),
                ),
            ),
            TestCase(
                "Ctx/mixed",
                '{"level":"error","ctx":"mixed","level_name":"error","has_level":true,"test":"logged"}\n',
                lambda lgr: (
                    logger := log.hook(level_name_hook).ctx().str("ctx", "mixed").logger().hook(simple_hook),
                    logger.error().msg(""),
                ),
            ),
            TestCase(
                "Discard",
                "",
                lambda lgr: (log.hook(discard_hook), log.log().msg("test message")),
            ),
            TestCase(
                "None",
                '{"level":"error"}\n',
                lambda lgr: log.error().msg(""),
            ),
        ]

        for t in tests:
            out = io.BytesIO()
            log = zerolog.new(out)
            t.test(log)
            got = decode_if_binary_to_string(out.getvalue())
            self.assertEqual(t.want, got)
