# Conditional JSON feed

Run a local server from the repository root:

```sh
python -m examples.cached_feed.feed
```

In another terminal, fetch the feed and then ask the server to revalidate it:

```sh
curl -i http://127.0.0.1:8000/feed
curl -i -H "If-None-Match: *" http://127.0.0.1:8000/feed
```

The first request returns JSON and an `ETag`. The second returns `304` with no body because the feed exists. A client can also send the exact tag it received to check whether the payload changed. The app hashes the bytes it actually serves and supports `HEAD`. The demo builds its feed once at startup. See [RFC 9110 on If-None-Match](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2) for the comparison rules.
