import re
import traceback
from typing import Any

_STACK_LINE = re.compile(r'"(?P<source>[^"]+)", line (?P<line>\d+), in (?P<func>.+)')


# marshal_stack implements stack trace marshaling.
#
# zerolog.ExceptionStackMarshaler = marshal_stack
def marshal_stack(e: Exception) -> list[dict[str, Any]]:
    stack: list[dict[str, Any]] = []
    for line in traceback.format_exception(e):
        if line.startswith("  File"):
            match = _STACK_LINE.search(line)
            if match:
                stack.append(match.groupdict())
    return stack
