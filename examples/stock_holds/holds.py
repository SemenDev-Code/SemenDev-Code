import sqlite3
from contextlib import closing
from dataclasses import dataclass


SCHEMA = """
CREATE TABLE IF NOT EXISTS stock (
    sku TEXT PRIMARY KEY,
    quantity INTEGER NOT NULL CHECK (quantity >= 0)
);
CREATE TABLE IF NOT EXISTS holds (
    request_id TEXT PRIMARY KEY,
    sku TEXT NOT NULL REFERENCES stock(sku),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS holds_by_sku ON holds (sku, expires_at);
"""


@dataclass(frozen=True)
class Hold:
    sku: str
    quantity: int
    expires_at: int


def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=5)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


def hold(db, request_id, sku, quantity, *, now, ttl=900):
    if not request_id or not sku or type(quantity) is not int or quantity <= 0:
        raise ValueError("a request ID, SKU and positive whole quantity are required")
    if type(now) is not int or type(ttl) is not int or ttl <= 0:
        raise ValueError("now and ttl must be whole seconds, with ttl greater than zero")

    # Take the write lock before reading available stock.
    db.execute("BEGIN IMMEDIATE")
    with db:
        saved = db.execute(
            "SELECT sku, quantity, expires_at FROM holds WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if saved is not None:
            if saved[:2] != (sku, quantity):
                raise ValueError("request ID was already used for a different hold")
            return Hold(*saved)

        stock = db.execute("SELECT quantity FROM stock WHERE sku = ?", (sku,)).fetchone()
        if stock is None:
            raise KeyError(sku)
        (held,) = db.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM holds WHERE sku = ? AND expires_at > ?",
            (sku, now),
        ).fetchone()
        if stock[0] - held < quantity:
            return None

        expires_at = now + ttl
        db.execute(
            "INSERT INTO holds (request_id, sku, quantity, expires_at) VALUES (?, ?, ?, ?)",
            (request_id, sku, quantity, expires_at),
        )
        return Hold(sku, quantity, expires_at)


if __name__ == "__main__":
    with closing(connect(":memory:")) as db:
        db.execute("INSERT INTO stock VALUES ('lamp', 2)")
        print(hold(db, "request-1", "lamp", 2, now=100, ttl=30))
        print(hold(db, "request-2", "lamp", 1, now=129))
        print(hold(db, "request-2", "lamp", 1, now=130))
