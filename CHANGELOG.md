# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-23

### Added

- Full type hints across the public API, enforced with mypy's `disallow_untyped_defs`.
- Tests for encoder edge cases, sampler zero counts, print arguments, caller frame skipping, console quoting, and level parsing.
- uv, hatchling, ruff, coverage configuration, and pre-commit hooks.
- GitHub Actions workflows for tests, linting, pre-commit, CodeQL, and dependency auditing.
- Dependabot configuration for uv, GitHub Actions, and pre-commit.
- A PyPI trusted publishing workflow triggered by version tags.

### Changed

- Minimum supported Python version remains 3.11.
- Migrated from pipenv, setuptools, and black to uv, hatchling, and ruff.
- Moved `types-python-dateutil` from runtime dependencies to the development dependency group.
- Updated python-dateutil to 4.0.0.

### Fixed

- `CallerHook` now uses its own skip frame count instead of the global caller hook value.
- Sampling is now applied when a sampler is configured; the disabled-sampling check previously compared a function object instead of calling it.
- `Context.exc()` now handles string, `Exception`, and `None` marshaler results consistently with `Event.exc()`.
- `BasicSampler(0)` now returns `False` instead of raising `ZeroDivisionError`.
- `RandomSampler(n)` now samples 1 in `n` events instead of 1 in `n + 1`.
- Events and `ConsoleWriter` no longer seek the output stream to zero after writing, so multiple events are not overwritten and non-seekable streams work correctly.
- `Logger.print()` and `log.print()` now handle multiple arguments consistently.
- JSON string encoding now escapes control characters that follow non-ASCII text.
- `ConsoleWriter` uses proper error formatting instead of the Go-style `%v` placeholder.
- `parse_level()` now raises `ValueError` instead of a generic `Exception`.
- The default `TimestampFunc` now computes the current local timezone on each call.

### Security

- `ConsoleWriter` quotes and escapes strings that need it, preventing log injection through control characters and newlines.
- The JSON encoder correctly escapes control characters after multibyte text.
- Type stub packages are no longer installed as runtime dependencies.

[0.2.0]: https://github.com/alexferl/zerolog/compare/v0.1.0...v0.2.0
