import hashlib
import json
import re
from wsgiref.simple_server import make_server


ENTITY_TAG = re.compile(r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"')


def matches(header, tag):
    if header.strip() == "*":
        return True
    found = False
    while header := header.lstrip(" \t,"):
        candidate = ENTITY_TAG.match(header)
        if candidate is None:
            return False
        header = header[candidate.end():].lstrip(" \t")
        if header and not header.startswith(","):
            return False
        found |= candidate[0].removeprefix("W/") == tag
    return found


def make_feed(items):
    body = json.dumps(items, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
    tag = '"' + hashlib.sha256(body).hexdigest() + '"'

    def app(environ, start_response):
        if environ["PATH_INFO"] != "/feed":
            start_response("404 Not Found", [("Content-Length", "0")])
            return []
        method = environ["REQUEST_METHOD"]
        if method not in ("GET", "HEAD"):
            start_response("405 Method Not Allowed", [("Allow", "GET, HEAD"), ("Content-Length", "0")])
            return []

        headers = [("ETag", tag), ("Cache-Control", "no-cache")]
        if matches(environ.get("HTTP_IF_NONE_MATCH", ""), tag):
            start_response("304 Not Modified", headers)
            return []

        headers.extend([("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
        start_response("200 OK", headers)
        return [body] if method == "GET" else []

    return app


if __name__ == "__main__":
    feed = make_feed([{"id": 17, "title": "Workshop"}, {"id": 18, "title": "Office hours"}])
    with make_server("127.0.0.1", 8000, feed) as server:
        print("http://127.0.0.1:8000/feed", flush=True)
        server.serve_forever()
