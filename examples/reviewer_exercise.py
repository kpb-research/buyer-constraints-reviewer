"""Public synthetic reviewer exercise, using unchanged rd1 constraint guards.

This is a thin, newly authored teaching adapter, not the frozen product UI.
"""
from copy import deepcopy
import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from rd1 import amounts, ram, typed, utterance

OFFERS = {"A": 12, "B": 24}
BASE = {
    offer: dict(id=f"ram-{offer}", field="ram", subject="offer",
                unit="GB", protocol=None, predicate="gte", applies_to=offer,
                value=8, active=True)
    for offer in OFFERS
}


def exercise(*, offer, text, quote, value, predicate, target):
    """A typed proposal is not an instruction until its evidence and slot agree."""
    rules = deepcopy(BASE)
    reason = ""
    if offer not in rules or target not in rules:
        reason = "Unknown offer"
    elif type(value) is not int or not 1 <= value <= 999:
        reason = "Use a positive whole GB amount"
    elif predicate not in ram.WORDS:
        reason = "Unknown comparison direction"
    elif not isinstance(text, str) or not isinstance(quote, str):
        reason = "Supply buyer words and a source quote"
    else:
        active = rules[offer]
        proposal = dict(active, value=value, predicate=predicate,
                        applies_to=target, quote=quote)
        if not utterance.supported(text, quote):
            reason = "Quote is not an asserted buyer requirement"
        else:
            try:
                amounts.validate_number(proposal, text)
            except ValueError:
                reason = "Typed amount or comparator contradicts the source quote"
            # The source recognizer is deliberately narrow. No numbers or
            # comparator means the typed proposal must stay unresolved.
            if not reason:
                match = ram.RAM.fullmatch(quote.strip())
                observed = (match[1] or match[2]) if match else None
                if (observed is None or not typed.equal(int(observed), value)
                        or ram.directions(quote) != {predicate}):
                    reason = "Require one explicit RAM amount and comparator"
                elif not ram.same_slot(active, proposal):
                    reason = "Change of scope or direction needs separate confirmation"
                else:
                    rules[offer] = proposal
    return {
        "status": "HELD" if reason else "APPLIED",
        "reason": reason or "Only this offer's operand changed",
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
    args = parser.parse_args()
    if args.serve:
        with HTTPServer(("127.0.0.1", args.port), Handler) as server:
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
