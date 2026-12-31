"""Tiny shared HTTP helpers for the pipeline services.

Standard library only, deliberately: every pipeline container builds
offline from python:3.12-slim with no package installs, so the stack
comes up on machines with no network access at all.
"""

from __future__ import annotations

import json
import os
import pathlib
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BROKER_URL = os.environ.get("ANTARES_CE_BROKER_URL", "http://localhost:1026").rstrip("/")
CONTEXT_NAME = "antares-ce-context.jsonld"


def _context_file() -> pathlib.Path:
    override = os.environ.get("ANTARES_CE_CONTEXT_FILE")
    if override:
        return pathlib.Path(override)
    here = pathlib.Path(__file__).resolve().parent
    candidates = [here / CONTEXT_NAME, here / "public" / "context" / CONTEXT_NAME]
    candidates += [p / "web" / "public" / "context" / CONTEXT_NAME for p in here.parents]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"JSON-LD context file not found: {CONTEXT_NAME}")


CONTEXT = json.loads(_context_file().read_text())["@context"]
_context_lock = threading.Lock()
_read_links: dict[str, str] = {}


def inline_context(entity: dict) -> dict:
    """Return the subset of the bundled context needed by one entity.

    Every NGSI-LD write carries its context inline, so the broker never
    fetches a context document from another service.
    """
    used: set[str] = set()

    def visit(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "@context":
                    continue
                used.add(key)
                visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, str) and value in CONTEXT:
            used.add(value)

    visit(entity)
    result = {key: value for key, value in CONTEXT.items() if key in used}
    # Include prefixes used by the selected definitions and by compact IRIs.
    for value in list(result.values()) + list(used):
        mapping = value.get("@id") if isinstance(value, dict) else value
        if isinstance(mapping, str) and ":" in mapping:
            prefix = mapping.split(":", 1)[0]
            if prefix in CONTEXT:
                result[prefix] = CONTEXT[prefix]
    return result


def with_context(entity: dict) -> dict:
    result = {key: value for key, value in entity.items() if key != "@context"}
    result["@context"] = inline_context(result)
    return result


def _raw(method: str, url: str, body=None, headers=None, timeout: float = 30.0):
    data = None
    hdrs = dict(headers or {})
    if body is not None:
        data = json.dumps(body, separators=(",", ":")).encode()
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw.strip() else None), resp.headers
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            parsed = json.loads(raw) if raw.strip() else None
        except json.JSONDecodeError:
            parsed = {"error": raw.decode(errors="replace")}
        return err.code, parsed, err.headers


def read_link(broker: str | None = None) -> str:
    """Return a Link header for GET requests, which have no JSON body.

    GET requests cannot carry an inline context. Register the same context
    through the broker's /jsonldContexts API and reuse that stored document.
    The broker resolves its own stored contexts without outbound requests.
    """
    base = (broker or BROKER_URL).rstrip("/")
    with _context_lock:
        if base in _read_links:
            return _read_links[base]
        endpoint = f"{base}/ngsi-ld/v1/jsonldContexts"
        status, entries, _ = _raw("GET", endpoint + "?kind=Hosted&details=true")
        if status != 200 or not isinstance(entries, list):
            raise RuntimeError(f"could not list broker contexts: {status} {entries}")
        location = None
        for entry in entries:
            local_id = entry.get("localId") if isinstance(entry, dict) else None
            if not local_id:
                continue
            path = "/ngsi-ld/v1/jsonldContexts/" + urllib.parse.quote(local_id, safe=":")
            code, doc, _ = _raw("GET", base + path)
            if code == 200 and isinstance(doc, dict) and doc.get("@context") == CONTEXT:
                location = path
                break
        if location is None:
            status, body, headers = _raw(
                "POST", endpoint, {"@context": CONTEXT},
                {"Content-Type": "application/ld+json"},
            )
            if status != 201 or not headers.get("Location"):
                raise RuntimeError(f"could not register broker context: {status} {body}")
            location = headers["Location"]
            if location.startswith(("http://", "https://")):
                parsed = urllib.parse.urlparse(location)
                location = parsed.path
        link = (
            f'<{base}{location}>; rel="http://www.w3.org/ns/json-ld#context"; '
            'type="application/ld+json"'
        )
        _read_links[base] = link
        return link


def reset_read_link(broker: str | None = None) -> None:
    with _context_lock:
        _read_links.pop((broker or BROKER_URL).rstrip("/"), None)


def _missing_context(status: int, body) -> bool:
    if status < 400:
        return False
    text = json.dumps(body) if body is not None else ""
    return "LdContextNotAvailable" in text or "context" in text.lower()


def request(
    method: str,
    url: str,
    body: dict | list | None = None,
    headers: dict | None = None,
    timeout: float = 30.0,
) -> tuple[int, object]:
    hdrs = dict(headers or {})
    broker_api = url.startswith(BROKER_URL + "/ngsi-ld/v1/")
    contextual_read = broker_api and method == "GET" and "/jsonldContexts" not in url
    if contextual_read and "Link" not in hdrs:
        hdrs["Link"] = read_link()
    if broker_api and body is not None and "/jsonldContexts" not in url:
        if isinstance(body, dict) and "@context" not in body:
            body = {**body, "@context": CONTEXT}
        elif isinstance(body, list):
            body = [with_context(item) if isinstance(item, dict) and "@context" not in item else item
                    for item in body]
        hdrs.setdefault("Content-Type", "application/ld+json")
    status, parsed, _ = _raw(method, url, body, hdrs, timeout)
    if contextual_read and _missing_context(status, parsed):
        reset_read_link()
        hdrs["Link"] = read_link()
        status, parsed, _ = _raw(method, url, body, hdrs, timeout)
    return status, parsed


def broker_get_entities(entity_type: str, query: str | None = None, limit: int = 1000):
    """Read entities of one type from the broker, compacted with our context."""
    url = (
        f"{BROKER_URL}/ngsi-ld/v1/entities?type={urllib.parse.quote(entity_type, safe='')}"
        f"&limit={limit}"
    )
    if query:
        url += f"&q={urllib.parse.quote(query, safe='')}"
    status, body = request("GET", url, headers={"Accept": "application/json"})
    if status != 200:
        raise RuntimeError(f"broker query for {entity_type} failed: {status} {body}")
    return body or []


def broker_upsert(entities: list[dict], provenance: dict | None = None):
    """Batch-upsert NGSI-LD entities with an inline @context on each entity.

    Optional provenance dict stamps source/loader/time on all entities:
    {"source": "origin-identifier", "loader": "service-name", "time": "ISO8601"}

    If provenance is provided, dataSource/dataLoader/loadedAt Properties are
    attached to every entity before upsert.
    """
    prepared = []
    for ent in entities:
        ent_copy = {key: value for key, value in ent.items() if key != "@context"}
        if provenance:
            ent_copy["dataSource"] = prop(provenance["source"])
            ent_copy["dataLoader"] = prop(provenance["loader"])
            ent_copy["loadedAt"] = prop(provenance["time"])
        prepared.append(with_context(ent_copy))

    if not prepared:
        return 204

    # Keep each request well below the broker's default 32 MiB body limit.
    batches: list[list[dict]] = []
    current: list[dict] = []
    size = 0
    for ent in prepared:
        length = len(json.dumps(ent, separators=(",", ":")).encode())
        if current and size + length > 4 * 1024 * 1024:
            batches.append(current)
            current, size = [], 0
        current.append(ent)
        size += length
    if current:
        batches.append(current)

    status = 204
    for batch in batches:
        status, body = request(
            "POST",
            f"{BROKER_URL}/ngsi-ld/v1/entityOperations/upsert?options=update",
            body=batch,
            headers={"Content-Type": "application/ld+json"},
        )
        if status not in (200, 201, 204):
            raise RuntimeError(f"broker upsert failed: {status} {body}")
    return status


def wait_for_broker(max_wait: float = 300.0) -> bool:
    deadline = time.time() + max_wait
    while time.time() < deadline:
        try:
            status, body = request("GET", f"{BROKER_URL}/health", timeout=5)
            if status == 200 and isinstance(body, dict) and body.get("status") == "UP":
                return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(2)
    return False


def prop(value, observed_at: str | None = None) -> dict:
    p = {"type": "Property", "value": value}
    if observed_at:
        p["observedAt"] = observed_at
    return p


def rel(target: str) -> dict:
    return {"type": "Relationship", "object": target}


class JsonHandler(BaseHTTPRequestHandler):
    """Route table driven JSON request handler.

    Subclasses define ROUTES = {("POST", "/load"): method_name, ...} and
    methods receiving (self, body) and returning (status, jsonable).
    """

    ROUTES: dict = {}
    server_version = "antares-ce/1.0"

    def _dispatch(self, method: str):
        handler_name = self.ROUTES.get((method, self.path.split("?")[0]))
        if handler_name is None:
            self._send(404, {"error": f"no route {method} {self.path}"})
            return
        body = None
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw) if raw.strip() else None
            except json.JSONDecodeError:
                self._send(400, {"error": "request body is not valid JSON"})
                return
        try:
            status, result = getattr(self, handler_name)(body)
        except Exception as err:  # surface the failure to the caller
            self.log_message("handler error: %r", err)
            status, result = 500, {"error": str(err)}
        self._send(status, result)

    def _send(self, status: int, payload):
        data = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.split("?")[0] == "/health":
            self._send(200, {"ok": True, "service": type(self).__name__})
            return
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def log_message(self, fmt, *args):
        print(f"[{type(self).__name__}] {fmt % args}", flush=True)


def serve(handler_cls, port: int, startup=None):
    """Run the HTTP server; optionally run a startup callable in a thread."""
    if startup is not None:
        threading.Thread(target=startup, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", port), handler_cls)
    print(f"[{handler_cls.__name__}] listening on :{port}", flush=True)
    server.serve_forever()
