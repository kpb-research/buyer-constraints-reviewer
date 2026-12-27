"""Public synthetic reviewer exercise, using unchanged rd1 constraint guards.

This is a thin, newly authored teaching adapter, not the frozen product UI.
"""
from copy import deepcopy
import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from rd1 import amounts, ram, typed, utterance

OFFERS = {"A": 12, "B": 24}
BASE = {
    offer: dict(id=f"ram-{offer}", field="ram", subject="offer",
                unit="GB", protocol=None, predicate="gte", applies_to=offer,
                value=8, active=True)
    for offer in OFFERS
}

# The source can support a span even when the rest of the turn changes
# its meaning. Admit just one complete request and one optional scope.
_REQUEST = re.compile(
    r"(?:for\s+(?:offer\s+)?(?P<first>[AB])(?:\s+only)?,?\s+)?"
    r"(?:(?:I\s+(?:need|require|want)(?:\s+offer\s+(?P<subject>[AB])\s+to\s+require)?"
    r"|saya\s+(?:butuh|perlu))\s+"
    rf"(?P<limit>{ram.RAM.pattern}|RAM\s+of\s+at least\s+[0-9]{{1,3}}\s*GB)"
    r"|(?:please\s+)?(?P<change>set|raise)\s+the\s+"
    r"(?P<edit>minimum\s+RAM\s+to\s+[0-9]{1,3}\s*GB))"
    r"(?:\s+for\s+(?P<last>this offer|(?:offer\s+)?[AB])(?:\s+only)?)?[.!]?",
    re.I | re.ASCII,
)


def _instruction_issue(text, active, proposal):
    if not ram.same_slot(active, proposal):
        return "Confirm the same offer and minimum comparison before editing."
    quote = proposal["quote"]
    match = _REQUEST.fullmatch(text.strip())
    if not match or not utterance.supported(text, quote):
        return "Which single RAM minimum should apply? State it as your own request."
    scopes = [s for s in match.group("first", "subject", "last") if s]
    if len(scopes) > 1:
        return "Please specify the offer only once."
    if scopes and scopes[0].lower() != "this offer":
        named = scopes[0].split()[-1].upper()
        if named != proposal["applies_to"]:
            return f"Your words name offer {named}. Which offer should change?"
    if quote != (match["limit"] or match["edit"]) or "GB" not in quote:
        return "Quote the complete RAM limit verbatim in GB."
    if ram.directions(quote) != {proposal["predicate"]}:
        return "Please specify the same comparison in the quote and proposal."
    try:
        amounts.validate_number(proposal, text)
    except ValueError:
        return "Typed amount or comparator contradicts the source quote."
    # Each admitted form contains one whole number with the GB unit.
    if not typed.equal(int(re.search(r"[0-9]+", quote)[0]), proposal["value"]):
        return "Please use the quoted RAM amount."
    if (match["change"] or "").lower() == "raise" and proposal["value"] <= active["value"]:
        return "Please specify a higher minimum to raise the requirement."
    return ""


def minimum_issue(minimum, *, offer, text, quote, value, predicate, target):
    """Apply the same admission rule to the demo and to a buyer's current minimum."""
    if offer not in BASE or target not in BASE:
        return "Unknown offer"
    if type(value) is not int or not 1 <= value <= 999:
        return "Use a positive whole GB amount"
    if predicate not in ram.WORDS:
        return "Unknown comparison direction"
    if not isinstance(text, str) or not isinstance(quote, str):
        return "Supply buyer words and a source quote"
    active = dict(BASE[offer], value=minimum)
    proposal = dict(active, value=value, predicate=predicate, applies_to=target, quote=quote)
    return _instruction_issue(text, active, proposal)


def exercise(*, offer, text, quote, value, predicate, target):
    """A typed proposal is not an instruction until its evidence and slot agree."""
    rules = deepcopy(BASE)
    reason = minimum_issue(BASE.get(offer, {}).get("value"), offer=offer, text=text, quote=quote,
                           value=value, predicate=predicate, target=target)
    if not reason:
        rules[offer]["value"] = value
    return {
        "status": "HELD" if reason else "APPLIED",
        "reason": reason or (
            f"Offer {offer} requires at least {value} GB. "
            f"It {'still fits' if OFFERS[offer] >= value else 'no longer fits'}."
        ),
        "offers": [
            {"offer": key, "reported_ram_gb": OFFERS[key],
             "minimum_ram_gb_before": BASE[key]["value"],
             "minimum_ram_gb_after": rule["value"],
             "eligible_before": OFFERS[key] >= BASE[key]["value"],
             "eligible_after": OFFERS[key] >= rule["value"]}
            for key, rule in rules.items()
        ],
    }


DEFAULT = dict(offer="A", text="I need RAM at least 20 GB",
               quote="RAM at least 20 GB", value=20, predicate="gte", target="A")


def cases():
    yield "Offer-local correction", DEFAULT
    yield "Seller statement", dict(DEFAULT, text="Seller says RAM at least 20 GB")
    yield "Wrong direction", dict(DEFAULT, predicate="lte")
    yield "Wrong scope", dict(DEFAULT, target="B")
    yield "Invented quantity", dict(DEFAULT, value=22)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/compare" or self.path.startswith(("/compare/", "/compare?")):
            from examples.buying.http import route
            return route(self)
        if self.path != "/":
            self.send_error(404)
            return
        content = Path(__file__).with_name("reviewer.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if self.path == "/compare" or self.path.startswith(("/compare/", "/compare?")):
            from examples.buying.http import route
            return route(self)
        if self.path != "/evaluate":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError("Invalid length")
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or body.keys() != DEFAULT.keys():
                raise ValueError("Invalid proposal shape")
            result = exercise(**body)
        except (ValueError, TypeError, KeyError):
            self.send_error(400, "Invalid proposal")
            return
        content = json.dumps(result, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="Open loopback reviewer UI")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--review-store", type=Path,
                        help="Private directory for durable signed synthetic comparison receipts")
    args = parser.parse_args()
    if args.serve:
        from examples.buying.snapshots import Store
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            try:
                server.review_store = Store(args.review_store)
            except ImportError:
                parser.error("Signed mode requires cryptography >= 40. Omit --review-store for in-memory review.")
            except (OSError, ValueError) as error:
                parser.error(str(error))
            print(f"Open http://127.0.0.1:{server.server_port} (Ctrl+C to stop)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    else:
        for name, proposal in cases():
            print(name)
            print(json.dumps(exercise(**proposal), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
