"""Same-origin HTTP boundary for the standalone synthetic comparison."""
from pathlib import Path
import re
from urllib.parse import urlsplit

from . import model
from .snapshots import FORMAT, Store, decode, editable, encode

STATIC = {"": ("compare.html", "text/html"), "compare.css": ("compare.css", "text/css"),
          "compare.js": ("compare.js", "text/javascript")}
FILE = re.compile(r"(snapshot|receipt|inputs)/([a-f0-9]{64})[.]json")


def send(h, data, mime="application/json", *, code=200, attachment=None):
    h.send_response(code)
    h.send_header("Cache-Control", "no-store")
    h.send_header("Content-Type", mime + "; charset=utf-8")
    h.send_header("Content-Length", str(len(data)))
    h.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
    h.send_header("X-Content-Type-Options", "nosniff")
    if attachment:
        h.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
    h.end_headers()
    h.wfile.write(data)


def _get(h, path, store):
    if path in STATIC:
        name, mime = STATIC[path]
        return send(h, Path(__file__).with_name(name).read_bytes(), mime)
    if path == "config":
        return send(h, encode(dict(sample=model.template(), protocols=model.PROTOCOLS,
                                   buyer=model.BUYER, groups=model.GROUPS, peer=model.PEER,
                                   edit=model.PROPOSAL, identity=model.IDENTITY, premium=model.PREMIUM,
                                   signed=bool(store.public))))
    if path == "verify.pub" and store.public:
        return send(h, store.public, "application/octet-stream", attachment="verify.pub")
    m = FILE.fullmatch(path)
    if not m:
        raise KeyError(path)
    kind, rev = m.groups()
    doc = store.read(rev)
    if kind == "inputs":
        return send(h, editable(doc["payload"]["case"]),
                    attachment=f"inputs-{rev}.json")
    send(h, encode(doc), attachment=f"receipt-{rev}.json" if kind == "receipt" else None)


def route(h):
    host = h.headers.get("Host", "")
    origin = h.headers.get("Origin")
    allowed = {f"{name}:{h.server.server_port}" for name in ("127.0.0.1", "localhost")}
    if host not in allowed or (origin and origin != "http://" + host):
        return send(h, encode(dict(error="Loopback requests only.")), code=403)
    if not hasattr(h.server, "review_store"):
        h.server.review_store = Store()
    store = h.server.review_store
    try:
        path = urlsplit(h.path).path.removeprefix("/compare").lstrip("/")
        if h.command == "GET":
            return _get(h, path, store)
        if path not in ("evaluate", "open"):
            raise KeyError(path)
        length = int(h.headers.get("Content-Length", "0"))
        if h.headers.get_content_type() != "application/json" or not 0 < length <= model.MAX_BYTES:
            raise ValueError("Send a JSON input file of at most 192 KiB.")
        data = h.rfile.read(length)
        raw = decode(data)
        if path == "open" and isinstance(raw, dict) and raw.get("format") == FORMAT:
            doc = store.open_receipt(data)
        else:
            doc = store.review(raw)
        send(h, encode(doc))
    except KeyError:
        send(h, encode(dict(error="Revision or resource not found in this store.")), code=404)
    except (ValueError, TypeError, RecursionError) as error:
        reason = str(error) if isinstance(error, ValueError) and not isinstance(error, UnicodeError) else "Invalid input."
        send(h, encode(dict(error=reason)), code=400)
    except OSError:
        send(h, encode(dict(error="Cannot read or save this revision.")), code=500)
