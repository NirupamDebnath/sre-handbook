"""Reference solutions for SRE/platform-engineering Python interview drills."""
from __future__ import annotations

from collections import Counter, defaultdict
import time
from typing import Callable, Iterable, Mapping, Sequence, TypeVar

T = TypeVar("T")


def top_k_frequent(items: Iterable[str], k: int) -> list[tuple[str, int]]:
    if k <= 0:
        return []
    return Counter(items).most_common(k)


def count_errors_by_service(lines: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for line in lines:
        fields = dict(token.split("=", 1) for token in line.split() if "=" in token)
        if fields.get("level", "").upper() == "ERROR" and "service" in fields:
            counts[fields["service"]] += 1
    return dict(counts)


def find_duplicates(items: Iterable[T]) -> set[T]:
    seen: set[T] = set()
    duplicates: set[T] = set()
    for item in items:
        if item in seen:
            duplicates.add(item)
        seen.add(item)
    return duplicates


def first_non_repeating_char(value: str) -> str | None:
    counts = Counter(value)
    return next((char for char in value if counts[char] == 1), None)


def merge_intervals(intervals: Iterable[Sequence[int]]) -> list[list[int]]:
    ordered = sorted((start, end) for start, end in intervals)
    merged: list[list[int]] = []
    for start, end in ordered:
        if start > end:
            raise ValueError("interval start must not exceed end")
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)
    return merged


def missing_numbers(values: Iterable[int], start: int, end: int) -> list[int]:
    if start > end:
        return []
    present = set(values)
    return [number for number in range(start, end + 1) if number not in present]


def are_anagrams(left: str, right: str) -> bool:
    return Counter(left) == Counter(right)


def unhealthy_pods(pods: Iterable[Mapping[str, str]]) -> list[Mapping[str, str]]:
    return [pod for pod in pods if pod.get("status") != "Running"]


def services_above_threshold(cpu_by_service: Mapping[str, float], threshold: float) -> dict[str, float]:
    return {service: usage for service, usage in cpu_by_service.items() if usage > threshold}


def retry_with_backoff(
    operation: Callable[[], T],
    max_attempts: int = 5,
    initial_delay: float = 1.0,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if initial_delay < 0:
        raise ValueError("initial_delay must not be negative")
    delay = initial_delay
    for attempt in range(max_attempts):
        try:
            return operation()
        except Exception:
            if attempt == max_attempts - 1:
                raise
            sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


class SlidingWindowRateLimiter:
    """Process-local sliding-window log limiter; not distributed or thread-safe."""

    def __init__(self, limit: int, window_seconds: float) -> None:
        if limit < 1 or window_seconds <= 0:
            raise ValueError("limit and window_seconds must be positive")
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now: float) -> bool:
        events = self._events[key]
        cutoff = now - self.window_seconds
        while events and events[0] <= cutoff:
            events.popleft()
        if len(events) >= self.limit:
            return False
        events.append(now)
        return True


def has_dependency_cycle(graph: Mapping[str, Iterable[str]]) -> bool:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visiting:
            return True
        if node in visited:
            return False
        visiting.add(node)
        for dependency in graph.get(node, ()):
            if visit(dependency):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in graph)


def longest_failure_streak(failures: Iterable[bool]) -> int:
    longest = current = 0
    for failed in failures:
        if failed:
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest
