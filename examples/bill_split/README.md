# Split a bill

A small browser form for splitting a US dollar bill. Try `24.50` across three people. Two shares are `$8.17` and one is `$8.16`.

From the repository root:

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory examples/bill_split
```

Open [the local calculator](http://127.0.0.1:8000/). The first people in the list each get one of the leftover cents, so the shares always add back up to the bill.
