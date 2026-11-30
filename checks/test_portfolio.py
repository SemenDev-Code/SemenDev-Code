import json
import unittest
from contextlib import closing
from datetime import date, datetime
from io import StringIO
from tempfile import TemporaryDirectory
from wsgiref.util import setup_testing_defaults


class PayoutsTest(unittest.TestCase):
    def test_split_settlement_and_zero_missing_are_handled_separately(self):
        from examples.payout_reconcile.reconcile import reconcile

        expected = StringIO("payout_id,amount\nP-41,19.99\nP-42,0.00\n")
        settled = StringIO("payout_id,amount\nP-41,20.50\nP-41,-0.51\nP-43,1.25\n")
        self.assertEqual(reconcile(expected, settled), [
            ("P-42", 0, None),
            ("P-43", None, 125),
        ])

    def test_sub_cent_amount_is_rejected(self):
        from examples.payout_reconcile.reconcile import reconcile

        with self.assertRaisesRegex(ValueError, "line 2"):
            reconcile(StringIO("payout_id,amount\nP-41,1.005\n"), StringIO(""))


class StockHoldsTest(unittest.TestCase):
    def test_retry_keeps_the_receipt_and_expired_stock_can_be_held_again(self):
        from examples.stock_holds.holds import connect, hold

        with TemporaryDirectory() as temp:
            db_path = temp + "/shop.db"
            with closing(connect(db_path)) as db:
                db.execute("INSERT INTO stock VALUES ('lamp', 2)")
                original = hold(db, "req-1", "lamp", 2, now=100, ttl=30)
                self.assertEqual(original.expires_at, 130)
            with closing(connect(db_path)) as db:
                self.assertIsNone(hold(db, "req-2", "lamp", 1, now=129))
                self.assertEqual(hold(db, "req-1", "lamp", 2, now=130), original)
                new_hold = hold(db, "req-2", "lamp", 2, now=130)
                self.assertEqual(new_hold.quantity, 2)
                with self.assertRaisesRegex(ValueError, "request ID"):
                    hold(db, "req-1", "lamp", 1, now=131)

    def test_two_writers_cannot_take_the_last_unit(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from examples.stock_holds.holds import connect, hold

        with TemporaryDirectory() as temp:
            db_path = temp + "/shop.db"
            with closing(connect(db_path)) as db:
                db.execute("INSERT INTO stock VALUES ('lamp', 1)")
            start = Barrier(2, timeout=3)

            def try_hold(request):
                with closing(connect(db_path)) as db:
                    start.wait()
                    return hold(db, request, "lamp", 1, now=100)

            with ThreadPoolExecutor(max_workers=2) as workers:
                results = list(workers.map(try_hold, ["req-a", "req-b"]))
            self.assertEqual(sum(result is not None for result in results), 1)


class RouteReportTest(unittest.TestCase):
    def test_p95_uses_nearest_rank_per_route_and_counts_bad_lines(self):
        from examples.route_latency.report import summarize

        rows = [json.dumps({"route": "/items", "ms": n, "status": 200})
                for n in range(19, 0, -1)]
        rows.extend([
            '{"route":"/items","ms":500,"status":503}',
            '{"route":"/checkout","ms":71,"status":400}',
            '{"route":"/items","ms":true,"status":200}',
            'broken json',
        ])
        report, rejected = summarize(rows)
        self.assertEqual(rejected, 2)
        self.assertEqual(report, {"/checkout": (1, 0, 71), "/items": (20, 1, 19)})


class CachedFeedTest(unittest.TestCase):
    def request(self, app, method="GET", match=None, path="/feed"):
        environ = {}
        setup_testing_defaults(environ)
        environ.update(REQUEST_METHOD=method, PATH_INFO=path)
        if match is not None:
            environ["HTTP_IF_NONE_MATCH"] = match
        response = []
        body = b"".join(app(environ, lambda status, headers: response.extend(
            [status, dict(headers)]
        )))
        status, headers = response
        return status, headers, body

    def test_weak_etag_revalidates_without_sending_bytes(self):
        from examples.cached_feed.feed import make_feed

        app = make_feed([{"title": "Workshop"}])
        status, headers, body = self.request(app)
        self.assertEqual(status, "200 OK")
        self.assertEqual(json.loads(body), [{"title": "Workshop"}])
        status, current, body = self.request(app, match='"older,tag", W/' + headers["ETag"])
        self.assertEqual(status, "304 Not Modified")
        self.assertEqual(current["ETag"], headers["ETag"])
        self.assertEqual(body, b"")

    def test_head_and_changed_feed(self):
        from examples.cached_feed.feed import make_feed

        before = make_feed([{"title": "Workshop"}])
        after = make_feed([{"title": "Office hours"}])
        tag = self.request(before)[1]["ETag"]
        status, headers, body = self.request(after, "HEAD", tag)
        self.assertEqual(status, "200 OK")
        self.assertNotEqual(headers["ETag"], tag)
        self.assertGreater(int(headers["Content-Length"]), 0)
        self.assertEqual(body, b"")
        self.assertEqual(self.request(after, match="*")[0], "304 Not Modified")
        self.assertEqual(self.request(after, "POST", "*")[0], "405 Method Not Allowed")


class SupportDeadlineTest(unittest.TestCase):
    def test_consumes_only_working_time_across_weekend_and_holiday(self):
        from examples.support_deadline.deadline import deadline

        received = datetime(2026, 6, 12, 16, 30)
        self.assertEqual(deadline(received, 90, {date(2026, 6, 15)}),
                         datetime(2026, 6, 16, 10, 0))

    def test_exact_close_is_a_valid_deadline(self):
        from examples.support_deadline.deadline import deadline

        self.assertEqual(deadline(datetime(2026, 6, 12, 16, 30), 30),
                         datetime(2026, 6, 12, 17, 0))
