# Python interview practice lab

Standard-library-only reference implementations for the Python exercises in [the interview preparation guide](../../docs/interview-prep/python-coding.md).

## Run tests

From the repository root:

```bash
python -m unittest discover -s labs/interview-prep-python -p 'test_*.py' -v
```

No third-party packages or network access are required.

## Suggested drill

1. Hide the solutions file and solve one exercise from the guide in a blank file.
2. Run the tests and add at least two edge cases of your own.
3. Explain complexity and production trade-offs aloud.
4. Compare your implementation with the reference.

The reference code is a learning aid, not production-ready infrastructure. In particular, the fixed-window limiter is process-local; a distributed deployment needs shared state and atomic updates.
