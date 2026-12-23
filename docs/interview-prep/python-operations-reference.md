# Python operations and coding interview reference

A practical reference for common Python operations in coding challenges and SRE automation. Focus on choosing the right structure, understanding edge cases and explaining complexity—not memorizing every method.

## 1. Strings

Strings are immutable; transformations return new strings.

| Operation | Example | Purpose |
|---|---|---|
| Length | len(s) | Character count |
| Trim | s.strip(), lstrip(), rstrip() | Remove surrounding whitespace |
| Case | s.lower(), upper(), casefold() | Normalize text |
| Split / join | s.split(","); ",".join(parts) | Parse and assemble fields |
| Replace | s.replace("old", "new") | Replace substring |
| Prefix / suffix | s.startswith("GET"), s.endswith(".log") | Boundary checks |
| Search | "timeout" in s; s.find("timeout") | Membership or index (-1 if absent) |
| Count | s.count("ERROR") | Count non-overlapping occurrences |
| Slice | s[1:5], s[::-1] | Extract or reverse |

    line = "api,503,upstream timeout"
    service, status, message = line.split(",", 2)

Use split with maxsplit when the remaining field may contain the delimiter.

## 2. Lists and sequences

| Operation | Example | Notes |
|---|---|---|
| Add one | items.append(x) | Amortized O(1) |
| Add iterable | items.extend(other) | Appends each element |
| Insert | items.insert(i, x) | O(n) shifting |
| Remove value | items.remove(x) | First match; ValueError if absent |
| Remove index | items.pop(i) | Returns removed item; default last |
| Sort in place | items.sort(key=..., reverse=True) | Mutates list |
| Sorted copy | sorted(items, key=...) | Returns new list |
| Reverse | items.reverse() | In-place |
| Copy | items.copy() | Shallow copy |
| Slice | items[a:b] | Shallow copy |
| Comprehension | [x*x for x in nums if x > 0] | Transform/filter |

Remember: list.sort() returns None. Use sorted() when you need a new list.

## 3. Dictionaries

Dictionaries are hash maps. Lookup, insertion and deletion are average O(1).

    counts = {}
    for service in services:
        counts[service] = counts.get(service, 0) + 1

    status = response.get("status", "unknown")
    for service, count in counts.items():
        print(service, count)

    # Python 3.9+: right-hand values win
    combined = defaults | overrides

Useful methods: get, setdefault, update, pop, keys, values and items. Use key in mapping for membership.

## 4. Sets

Sets store unique hashable values and provide average O(1) membership.

    seen = set()
    duplicates = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)

Operations: a | b (union), a & b (intersection), a - b (difference), a ^ b (symmetric difference). discard does not raise KeyError; remove does.

## 5. Sorting

    # Severity descending, then service ascending
    alerts = sorted(alerts, key=lambda a: (-a["severity"], a["service"]))
    pods.sort(key=lambda pod: pod.name)

Prefer key= over custom comparators. Sorting is O(n log n) time. Python sorting is stable: equal-key items preserve their relative order.

## 6. Built-ins to know

| Function | Typical use |
|---|---|
| enumerate(xs, start=1) | Index and value |
| zip(a, b) | Pair elements; stops at shortest input |
| any(predicate(x) for x in xs) | At least one match |
| all(predicate(x) for x in xs) | Every item matches |
| map(fn, xs), filter(fn, xs) | Lazy transformation/filtering |
| range(start, stop, step) | Integer sequence |
| reversed(xs) | Reverse iterator |
| sorted(xs) | Sorted list |
| sum, min, max, len | Aggregation |
| isinstance(x, T) | Type check |

Prefer comprehensions when they are clearer than nested map/filter calls.

## 7. Standard-library data structures

### Counter

    from collections import Counter
    counts = Counter(error_messages)
    top_five = counts.most_common(5)

### defaultdict

    from collections import defaultdict
    by_service = defaultdict(list)
    for pod in pods:
        by_service[pod["service"]].append(pod["name"])

### deque

    from collections import deque
    queue = deque(["api"])
    queue.append("worker")
    next_item = queue.popleft()  # O(1), unlike list.pop(0)

Use deque for queues and sliding windows. Other useful tools:
- heapq: heapify, heappush, heappop, nlargest.
- bisect: binary search/insertion in sorted lists.
- itertools: chain, combinations, groupby, islice. groupby groups adjacent keys, so sort first when needed.
- dataclasses.dataclass: readable data containers.
- functools.lru_cache: memoization for suitable pure functions.

## 8. Files, JSON, paths and subprocesses

    from pathlib import Path
    import json

    # Stream large files; don't load all lines into memory.
    with Path("service.log").open(encoding="utf-8") as handle:
        for line in handle:
            if "ERROR" in line:
                process(line.rstrip())

    payload = json.loads('{"service": "api", "status": 503}')
    encoded = json.dumps(payload, separators=(",", ":"))

    import subprocess
    result = subprocess.run(
        ["kubectl", "get", "pods", "-A", "-o", "json"],
        check=True, capture_output=True, text=True, timeout=15,
    )

Prefer argument lists and checked execution. Avoid shell=True with untrusted input. Handle timeouts, non-zero exit codes, malformed JSON and missing executables.

## 9. Regex essentials

    import re
    match = re.search(r"status=(\d{3})", line)
    codes = re.findall(r"\b5\d{2}\b", text)
    clean = re.sub(r"\s+", " ", text).strip()
    fields = re.split(r"[,\s]+", line)

Use ordinary string methods for simple delimiters. Regex is powerful but can be harder to read and poorly designed patterns can be expensive.

## 10. Algorithm patterns

| Pattern | Use it when | Typical complexity |
|---|---|---|
| Hash map / set | Lookup, counting, duplicates | O(n) scan |
| Two pointers | Sorted arrays, pair search, compaction | O(n) |
| Sliding window | Contiguous subarray/substring constraints | Often O(n) |
| Stack | Brackets, monotonic next-greater problems | O(n) |
| Queue + BFS | Unweighted shortest path, level traversal | O(V + E) |
| DFS | Reachability, components, cycle detection | O(V + E) |
| Binary search | Sorted data or monotonic predicate | O(log n) |
| Heap | Top K, streaming min/max | O(n log k) for bounded top K |
| Prefix sum | Repeated range-sum queries | O(n) build |
| Sort + scan | Intervals, ordering, grouping | O(n log n) |

State the invariant before coding. For a sliding window, explain what the current window guarantees. For binary search, explain why one half can be discarded.

## 11. SRE-focused coding drills

1. Parse structured and malformed logs; count HTTP 5xx responses by service.
2. Return top K services by error count using Counter or a heap.
3. Calculate error ratio safely when total requests can be zero.
4. Find duplicate Pod names and group Pods by namespace or node.
5. Filter containers whose CPU or memory crosses a threshold.
6. Implement retry with exponential backoff, jitter, a deadline and retryable exceptions.
7. Detect N consecutive failed health checks.
8. Process a multi-gigabyte log without loading it into memory.
9. Build a bounded-concurrency endpoint checker with per-request timeouts.
10. Build a per-key rate limiter and explain why an in-memory implementation is not globally consistent across replicas.

    def error_ratio(errors: int, requests: int) -> float:
        if requests <= 0:
            return 0.0
        return errors / requests

    from collections import Counter
    errors_by_service = Counter()
    for event in events:
        status = int(event.get("status", 0))
        if 500 <= status <= 599:
            errors_by_service[event.get("service", "unknown")] += 1

## 12. Coding interview checklist

- Clarify input/output, ordering, duplicates, invalid values and empty input.
- State a straightforward approach and its time/space complexity.
- Test empty, single-element, duplicate, boundary and malformed cases.
- Explain why the chosen data structure fits the operations.
- Avoid mutating input unless allowed; call out shallow-copy behavior.
- For production problems, discuss bounded memory/concurrency, timeouts, retries, idempotency and observability.
- Prefer readable names and small functions over clever one-liners.

**Practice method:** solve first without notes, then use this page to review missed operations. Explain the solution aloud as if pairing with an interviewer.
