# Route latency

Read a JSON Lines export and group requests by the route template recorded by the app, such as `/items/:id`. Each row has a `route`, an integer duration in `ms` and an HTTP `status`.

```sh
python -m examples.route_latency.report examples/route_latency/sample.jsonl
```

The sample puts `/items/:id` at 420 ms p95 with one server error. Blank lines are ignored and malformed records increment the rejected count. The script keeps durations in memory to compute the exact nearest-rank percentile, which suits a local export.
