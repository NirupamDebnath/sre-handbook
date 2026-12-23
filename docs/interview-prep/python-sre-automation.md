# Python and automation for SRE

## Safe automation principles

A production automation tool should be idempotent, bounded, observable and reversible. Include explicit scope, dry-run, input validation, timeouts, retry budgets, concurrency limits, least-privilege credentials, audit output and tests.

## Concurrent endpoint checker

```python
import asyncio
import time
from dataclasses import dataclass
from typing import Iterable

import aiohttp


@dataclass
class Result:
    url: str
    status: int | None
    elapsed_ms: float
    error: str | None


async def check(session: aiohttp.ClientSession, url: str) -> Result:
    started = time.perf_counter()
    try:
        timeout = aiohttp.ClientTimeout(total=4)
        async with session.get(url, timeout=timeout) as response:
            await response.read()
            return Result(url, response.status,
                          (time.perf_counter() - started) * 1000, None)
    except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
        return Result(url, None, (time.perf_counter() - started) * 1000,
                      type(exc).__name__)


async def main(urls: Iterable[str]) -> None:
    connector = aiohttp.TCPConnector(limit=20)
    async with aiohttp.ClientSession(connector=connector) as session:
        results = await asyncio.gather(*(check(session, u) for u in urls))
    for result in results:
        print(result)


if __name__ == "__main__":
    asyncio.run(main(["https://example.com/health"]))
```

Bounded connections prevent unbounded fan-out; timeout bounds resource usage; structured results make failures measurable. Add retry only for safe/idempotent operations, exponential backoff with jitter, auth handling and JSON output.

## Common coding exercises

1. Parse logs and count 5xx by service and minute.
2. Check many HTTP endpoints concurrently with bounded concurrency.
3. Implement exponential backoff with jitter and maximum attempts.
4. Parse Kubernetes events and group warning reasons.
5. Compare deployment inventories and identify drift.
6. Calculate rolling error rate and SLO burn rate.
7. Detect threshold breach without paging on one noisy sample.
8. Stream a large file line-by-line.

## Retry helper

```python
import random
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def retry(operation: Callable[[], T], attempts: int = 4,
          base_delay: float = 0.2, max_delay: float = 3.0) -> T:
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(attempts):
        try:
            return operation()
        except (TimeoutError, ConnectionError):
            if attempt == attempts - 1:
                raise
            cap = min(max_delay, base_delay * (2 ** attempt))
            time.sleep(random.uniform(0, cap))
    raise RuntimeError("unreachable")
```

Only known transient errors are retried; the operation must be safe to repeat. A production helper should accept deadline, cancellation, metrics and retry budget.

## Python topics

- `asyncio` for I/O concurrency; threads for blocking I/O integration; processes for CPU-bound parallelism.
- Generators/iterators stream large inputs.
- Context managers ensure cleanup.
- Catch expected exceptions, preserve traceback and avoid silent pass.
- Type hints and dataclasses clarify interfaces.
- Test boundaries, timeouts, malformed input and partial failure.
- Never hardcode secrets; use workload identity or approved secret stores.

## References
- [Python asyncio](https://docs.python.org/3/library/asyncio.html)
- [Python logging](https://docs.python.org/3/library/logging.html)
