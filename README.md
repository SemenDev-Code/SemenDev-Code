![SemenDev](assets/banner.jpg)

# SemenDev | GitHub

Software engineering · Python & TypeScript

I build backend services in Python and web interfaces in TypeScript. The part I enjoy most is deciding what a system should do when two requests race, a client disconnects, or a retry arrives after a write has already committed.

**Backend**　`Python`　`FastAPI`　`PostgreSQL`  
**Interfaces**　`TypeScript`　`React`  
**Engineering interests**　Concurrency · Transaction boundaries · API design

## Engineering note · one read, many callers

A hundred callers request the same uncached record. One upstream read should serve them all. If the first caller disconnects, the other ninety-nine should still receive their results.

This Python 3.12+ implementation shares a task **only while a read is in flight**. Each instance belongs to a single event loop.

<!-- example:singleflight -->
```python
import asyncio
from collections.abc import Callable, Coroutine, Hashable
from functools import partial
from typing import Any


class SingleFlight[K: Hashable, V]:
    def __init__(self) -> None:
        self._active: dict[K, asyncio.Task[V]] = {}

    async def run(self, key: K, load: Callable[[], Coroutine[Any, Any, V]]) -> V:
        task = self._active.get(key)
        if task is None or task.done():
            task = asyncio.create_task(load())
            self._active[key] = task
            task.add_done_callback(partial(self._retire, key))

        return await asyncio.shield(task)

    def _retire(self, key: K, task: asyncio.Task[V]) -> None:
        if self._active.get(key) is task:
            del self._active[key]
        if not task.cancelled():
            task.exception()  # Observe failures even if every caller has left.
```
<!-- /example:singleflight -->

**Why the identity check?** A task can finish before its cleanup callback runs. A new caller may already have registered its replacement. The older callback may remove only its own entry.

<details>
<summary><strong>Design boundaries</strong></summary>

- The key identifies equivalent reads, including tenant or authorization scope when results depend on the caller.
- A departing caller cancels its own wait. The producer runs to completion, including when the last caller leaves. Bound upstream I/O with a deadline.
- Different keys can run concurrently. The service that owns the upstream connection sets its concurrency budget.
- A completed value has no retention period. The next request starts a new read.

</details>

## Verification

Eight standard-library tests load the Python block directly from this README. The matrix runs them on CPython 3.12 and 3.13. They exercise overlapping callers, independent keys, cancellation, failure recovery and cleanup ordering. Events control the interleavings, so the assertions do not depend on wall-clock delays.

```sh
python -m unittest discover -s checks -v
```

[Read the tests](checks/test_singleflight.py) · [Inspect the CI configuration](.github/workflows/checks.yml) · [Python's cancellation semantics](https://docs.python.org/3/library/asyncio-task.html#shielding-from-cancellation)
