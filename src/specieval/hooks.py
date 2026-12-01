"""Stop the run as soon as a sample fails in a way retrying cannot fix."""

import logging
import os
import re
import signal

from inspect_ai.hooks import Hooks, SampleEnd, hooks

logger = logging.getLogger(__name__)

# Errors that eval-set's retries cannot clear, each with the reason to log.
_UNRECOVERABLE = [
    # OpenRouter answers 402 when the balance cannot cover the request.
    # Message formats: OpenAI SDK ("Error code: 402"), OpenRouter error body
    # inside a 200 ("Error 402 - ..."), httpx via the decisions provider
    # ("402 Payment Required").
    (
        re.compile(r"\bError(?: code:)? 402\b|\b402 Payment Required\b"),
        "Out of credits (HTTP 402)",
    ),
    # Decision models are rejected by the chat/completions endpoint.
    (
        re.compile(r"is a decisions model"),
        "Decision model on the chat endpoint; "
        "rerun with --model openrouter-decisions/<model>",
    ),
]

_interrupted = False


def unrecoverable_reason(message: str) -> str | None:
    """Return why the error cannot be retried away, or None if it might."""
    # Only the first line: later lines can echo the request, prompts included.
    first_line = message.split("\n", 1)[0]
    for pattern, reason in _UNRECOVERABLE:
        if pattern.search(first_line):
            return reason
    return None


@hooks(
    name="specieval/stop_on_unrecoverable",
    description="Interrupt the run when a sample fails with an unrecoverable error.",
)
class StopOnUnrecoverable(Hooks):
    async def on_sample_end(self, data: SampleEnd) -> None:
        global _interrupted
        error = data.sample.error
        if error is None or _interrupted:
            return
        reason = unrecoverable_reason(error.message)
        if reason is not None:
            # Concurrent samples fail together; a second SIGINT could cut a
            # log flush short.
            _interrupted = True
            logger.error("%s; interrupting run.", reason)
            # Hook exceptions are swallowed by Inspect, so signal ourselves:
            # SIGINT takes the same path as Ctrl-C and flushes the logs.
            os.kill(os.getpid(), signal.SIGINT)
