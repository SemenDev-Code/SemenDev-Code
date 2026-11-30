import asyncio
import gc
import unittest
from pathlib import Path


def load_published_example():
    readme = Path(__file__).resolve().parents[1] / "README.md"
    text = readme.read_text(encoding="utf-8")
    start = "<!-- example:singleflight -->\n```python\n"
    end = "\n```\n<!-- /example:singleflight -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("Expected exactly one marked Python example in README.md")
    source = text.split(start, 1)[1].split(end, 1)[0]
    namespace = {"__name__": "published_example"}
    exec(compile(source, str(readme), "exec"), namespace)
    return namespace["SingleFlight"]


SingleFlight = load_published_example()


class SingleFlightTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.flight = SingleFlight()

    async def joined_caller(self, key, load):
        """Return after the caller has reached its first suspension point."""
        entered = asyncio.Event()

        async def call():
            entered.set()
            return await self.flight.run(key, load)

        caller = asyncio.create_task(call())
        await asyncio.wait_for(entered.wait(), timeout=3)
        return caller

    async def test_one_hundred_overlapping_reads_use_one_producer(self):
        release = asyncio.Event()
        calls = 0
        record = object()

        async def read():
            nonlocal calls
            calls += 1
            await release.wait()
            return record

        callers = [await self.joined_caller("record", read) for _ in range(100)]
        release.set()
        values = await asyncio.wait_for(asyncio.gather(*callers), timeout=3)
        self.assertEqual(calls, 1)
        self.assertTrue(all(value is record for value in values))

    async def test_distinct_keys_make_progress_independently(self):
        release = asyncio.Event()

        async def blocked_read():
            await release.wait()
            return "first"

        async def ready_read():
            return "second"

        blocked = await self.joined_caller("a", blocked_read)
        self.assertEqual(
            await asyncio.wait_for(self.flight.run("b", ready_read), timeout=3),
            "second",
        )
        self.assertFalse(blocked.done())
        release.set()
        self.assertEqual(await blocked, "first")

    async def test_cancelling_first_caller_preserves_shared_work(self):
        release = asyncio.Event()
        calls = 0

        async def read():
            nonlocal calls
            calls += 1
            await release.wait()
            return 42

        first = await self.joined_caller("record", read)
        second = await self.joined_caller("record", read)
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        release.set()
        self.assertEqual(await second, 42)
        self.assertEqual(calls, 1)

    async def test_failure_is_shared_and_the_next_read_retries(self):
        release = asyncio.Event()
        calls = 0

        async def read():
            nonlocal calls
            calls += 1
            if calls == 1:
                await release.wait()
                raise LookupError("upstream unavailable")
            return 17

        callers = [await self.joined_caller("k", read) for _ in range(2)]
        release.set()
        errors = await asyncio.gather(*callers, return_exceptions=True)
        self.assertTrue(all(isinstance(err, LookupError) for err in errors))
        self.assertEqual(calls, 1)
        self.assertEqual(await self.flight.run("k", read), 17)
        self.assertEqual(calls, 2)

    async def test_upstream_cancellation_allows_a_retry(self):
        async def cancelled_read():
            raise asyncio.CancelledError()

        async def recovered_read():
            return "recovered"

        with self.assertRaises(asyncio.CancelledError):
            await self.flight.run("k", cancelled_read)
        self.assertEqual(await self.flight.run("k", recovered_read), "recovered")

    async def test_completed_value_is_not_cached(self):
        values = iter([11, 29])

        async def read():
            return next(values)

        self.assertEqual(await self.flight.run("k", read), 11)
        self.assertEqual(await self.flight.run("k", read), 29)

    async def test_stale_cleanup_cannot_remove_a_replacement(self):
        start_replacement = asyncio.Event()
        replacement_entered = asyncio.Event()
        release = asyncio.Event()
        calls = 0

        async def first_read():
            # Wake the next caller before the task schedules its done callbacks.
            start_replacement.set()
            return "first"

        async def second_read():
            nonlocal calls
            calls += 1
            replacement_entered.set()
            await release.wait()
            return "second"

        async def replace():
            await start_replacement.wait()
            return await self.flight.run("k", second_read)

        replacement = asyncio.create_task(replace())
        self.assertEqual(await self.flight.run("k", first_read), "first")
        await asyncio.wait_for(replacement_entered.wait(), timeout=3)
        follower = await self.joined_caller("k", second_read)
        release.set()
        self.assertEqual(await asyncio.gather(replacement, follower), ["second"] * 2)
        self.assertEqual(calls, 1)

    async def test_abandoned_producer_failure_is_observed(self):
        loop = asyncio.get_running_loop()
        previous = loop.get_exception_handler()
        unhandled = []
        loop.set_exception_handler(lambda _loop, context: unhandled.append(context))
        self.addCleanup(loop.set_exception_handler, previous)

        release = asyncio.Event()
        settled = asyncio.Event()

        async def read():
            await release.wait()
            # This signal runs on the next turn, after the read has raised.
            loop.call_soon(settled.set)
            raise RuntimeError("upstream failed after the only caller left")

        only = await self.joined_caller("k", read)
        only.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await only
        release.set()
        await asyncio.wait_for(settled.wait(), timeout=3)
        gc.collect()
        self.assertFalse(unhandled, [item.get("message") for item in unhandled])


if __name__ == "__main__":
    unittest.main()
