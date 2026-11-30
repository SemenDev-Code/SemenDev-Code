![SemenDev](assets/banner.jpg)

# SemenDev | GitHub

Software engineering · Python & TypeScript

I build backend services in Python and web interfaces in TypeScript. The part I enjoy most is deciding what a system should do when two requests race, a client disconnects, or a retry arrives after a write has already committed.

**Backend**　`Python`　`FastAPI`　`PostgreSQL`  
**Interfaces**　`TypeScript`　`React`  
**Engineering interests**　Concurrency · Transaction boundaries · API design

## Selected projects

- [Telegram Inbox MCP](https://github.com/SemenDev-Code/telegram-inbox-mcp) — Collects messages from an allowlisted Telegram bot and makes them searchable through a local MCP server.
- [Webhook Relay](https://github.com/SemenDev-Code/webhook-relay) — Queues events in SQLite, retries transient failures, and records each delivery attempt.
- [Desk Queue](https://github.com/SemenDev-Code/desk-queue) — A React support desk with shareable filters and case changes that survive a restart.
- [OpenAPI Contract Check](https://github.com/SemenDev-Code/openapi-contract-check) — Compares API contracts and exits with a failure when an existing client would lose a supported operation or need a new input.

## Code samples

Ten small demos with sample inputs. The Python examples use the standard library. The TypeScript examples run with Node 24.

| | Sample | What it does |
| --- | --- | --- |
| 01 | [One read, many callers](#engineering-note--one-read-many-callers) | Shares one in-flight read across concurrent callers. |
| 02 | [Payout reconciliation](examples/payout_reconcile/) | Compares expected payouts with a processor's CSV export. |
| 03 | [Stock holds](examples/stock_holds/) | Reserves stock in SQLite and returns the same receipt on retry. |
| 04 | [Route latency](examples/route_latency/) | Reports p95 and server errors from JSON Lines logs. |
| 05 | [Conditional JSON feed](examples/cached_feed/) | Revalidates a cached feed with an ETag. |
| 06 | [Support deadline](examples/support_deadline/) | Counts working minutes across weekends and office holidays. |
| 07 | [Booking slots](examples/booking_slots/) | Finds available start times around overlapping appointments. |
| 08 | [Filter links](examples/filter_links/) | Saves search filters in a shareable URL. |
| 09 | [Search response ordering](examples/search_state/) | Keeps late replies from overwriting a newer search. |
| 10 | [Split a bill](examples/bill_split/) | Divides a bill in the browser and accounts for every cent. |

Run the checks from the repository root:

```sh
python -m unittest discover -s checks -v
node --test checks/portfolio.test.mjs
```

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
