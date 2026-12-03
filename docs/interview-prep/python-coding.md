# Python coding interview preparation

A practical coding drill bank for a Senior Principal Engineer / platform engineering interview. The emphasis is on readable, testable Python and operational problem-solving—not puzzle tricks.

## How to approach a live coding question

1. **Clarify the contract:** input shape, empty input, duplicates, invalid values, ordering, and expected output.
2. **State a simple approach first:** explain the data structure and why it fits.
3. **Write a small example:** include a normal case and an edge case.
4. **Implement in small functions:** meaningful names, type hints where useful, no unnecessary abstraction.
5. **Test boundaries:** empty input, one item, duplicate values, malformed data, and failure paths.
6. **Discuss complexity:** time and space in Big-O.
7. **Connect to production:** logging, timeouts, retries, idempotency, bounded memory, and observability.

## Priority 1 — core Python and data structures

| # | Exercise | Expected skill |
|---|---|---|
| 1 | Return the top K most frequent error messages from logs | Counter, hash maps, sorting |
| 2 | Parse log lines and count errors by service | String parsing, dictionaries |
| 3 | Find duplicate values in a list | Sets, one-pass iteration |
| 4 | Find the first non-repeating character | Frequency map, ordered scan |
| 5 | Merge overlapping time intervals | Sorting, interval invariants |
| 6 | Find missing integers in a bounded sequence | Sets, range validation |
| 7 | Check whether two strings are anagrams | Frequency counting |

## Priority 2 — platform / SRE scenarios

| # | Exercise | Expected skill |
|---|---|---|
| 8 | Return Kubernetes pods whose phase is not Running | Nested data, filtering |
| 9 | Find services whose CPU usage exceeds a threshold | Aggregation, comparisons |
| 10 | Implement retries with exponential backoff | Exceptions, injected dependencies |
| 11 | Implement a per-key fixed-window rate limiter | deque, timestamps, state |
| 12 | Detect a cycle in a service dependency graph | DFS, recursion state |
| 13 | Find the longest consecutive service-failure streak | Linear scan |
| 14 | Build a concurrent endpoint health checker | HTTP timeouts, concurrent.futures, exception handling |

## Five exercises to solve first

### 1. Top K frequent errors

Input is a list of log message strings and an integer K. Return (message, count) pairs, highest frequency first. Define how ties are handled before coding.

Example: ["db timeout", "5xx", "db timeout", "db timeout", "5xx"], K=2.

Expected discussion: one pass to count, then select K. A full sort is approximately O(n log n) over distinct messages; a heap can help when K is much smaller than the number of unique messages.

### 2. Unhealthy Kubernetes pods

Given a list of pod dictionaries, return pods whose status is not Running. Explain how you would adapt the solution to real Kubernetes API objects, where readiness, phase, container state, and restart count are distinct signals.

### 3. Retry with exponential backoff

Retry a callable up to five attempts. Start at one second and double the delay after each failure. Return immediately on success; re-raise the final exception after the last attempt. Make sleeping injectable so tests do not actually wait.

Production follow-ups: jitter, retryable versus non-retryable exceptions, deadlines, cancellation, idempotency, and retry budgets.

### 4. Merge overlapping intervals

Input: [[1, 3], [2, 6], [8, 10], [9, 12]]. Output: [[1, 6], [8, 12]].

Explain why sorting by start time allows a single pass. Complexity: O(n log n) time for sorting and O(n) output space.

### 5. Dependency cycle detection

Given {"api": ["auth"], "auth": ["database"], "database": []}, return false. Add a dependency from database to api; now return true.

Explain the DFS states: unvisited, visiting, and visited. A back-edge to a visiting node indicates a cycle.

## Additional follow-up prompts

- How would you parse malformed log lines without terminating the whole batch?
- How would you process a 20 GB log file without loading it into memory?
- How would you prevent a retry storm across thousands of clients?
- How would you make a rate limiter safe across multiple processes or pods?
- How would you represent unknown dependencies and avoid recursion-depth issues?
- How would you bound concurrency and apply per-endpoint timeouts in a health checker?

## Runnable practice lab

The companion lab contains standard-library-only reference implementations and unit tests:

- [Lab README](https://github.com/NirupamDebnath/sre-handbook/blob/main/labs/interview-prep-python/README.md)
- [Solutions](https://github.com/NirupamDebnath/sre-handbook/blob/main/labs/interview-prep-python/solutions.py)
- [Unit tests](https://github.com/NirupamDebnath/sre-handbook/blob/main/labs/interview-prep-python/test_solutions.py)

Run it from the repository root:

```bash
python -m unittest discover -s labs/interview-prep-python -p 'test_*.py' -v
```

**Interview rule:** first solve the problem yourself in a blank editor. Use the reference implementation only to compare edge cases and discuss trade-offs.
