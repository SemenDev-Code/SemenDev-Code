# Stock holds

A checkout can reserve a quantity for a fixed number of seconds. Two connections to the same SQLite database may try to reserve the last item, so the availability check and the insert run in one write transaction.

```sh
python -m examples.stock_holds.holds
```

The demo holds both lamps until time 130. A second request returns `None` at 129 and succeeds at 130. A retry with an ID that already succeeded returns its original receipt, even after expiry. The receipt's `expires_at` tells the caller whether the hold is still active. Reusing that ID with a different SKU or quantity raises an error. The demo keeps old receipts to preserve this behavior.
