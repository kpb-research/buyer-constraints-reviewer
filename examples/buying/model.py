"""The editable input contract. A null observation is not a free charge or a pass."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import re
import unicodedata

SCHEMA = "buyer-lab/1"
SLOTS = ("N", "A", "B")
PROTOCOLS = {
    "encode-hour-v1": ("Validated encodes per hour", "jobs/h", "Identical clips, encoder, quality, AC power and thermal setup for 60 minutes."),
    "encode-time-v1": ("Seconds per validated job", "jobs/h", "Same timed job, preset and power setup. Convert seconds to jobs per hour."),
    "cpu-multi-v6": ("CPU suite v6 · multi-core", "points", "Same suite build, multi-core workload and power profile."),
    "cpu-single-v6": ("CPU suite v6 · single-core", "points", "Same suite build, single-core workload and power profile."),
}
MODES = ("Quant", "Qualt", "Integrated")
GOALS = ("Output per cost", "Least spend", "Most output")
DRIVERS = ("Serviceability", "Design", "Resale", "Recognition")
GRADES = ("new", "used-good", "used-fair")
CHECKS = ("ownership", "authenticity", "activation_clear", "functional", "safety",
          "seller_proof", "transaction_protection")
CURRENCIES = ("IDR", "USD")
# Browser and server share field types. Money is whole currency units throughout.
BOUND = dict(unit="text", variant="text", source="text", day="date")
GROUPS = {
    "listing": dict(BOUND, seller="text", listing_id="text", grade=GRADES,
                    currency=CURRENCIES, price="positive", in_stock="flag", unconditional="flag"),
    "delivery": dict(BOUND, seller="text", listing_id="text", currency=CURRENCIES,
                     destination="city", quantity="positive", item="positive", shipping="money",
                     tax="money", fees="money", total="positive"),
    "test": dict(BOUND, protocol="text", value="positive", basis=("tested", "reported")),
    "inspection": dict(BOUND, seller="text", grade=GRADES, ram_gb="positive", ssd_gb="positive",
                       battery_pct="percent", wear="text", repair="money", cost_currency=CURRENCIES,
                       support_months="money", risk=("low", "medium", "high"),
                       depreciation_note="text", depreciation_pct="percent", residual_value="money",
                       **{check: "flag" for check in CHECKS}),
    "preference": dict(BOUND, driver=DRIVERS, tier=("A", "B", "C"), reason="text"),
}
BUYER = dict(task="text", mode=MODES, goal=GOALS, protocol=tuple(PROTOCOLS), destination="city",
             budget="positive", budget_currency=CURRENCIES, minimum_output="positive",
             minimum_output_unit=("jobs/h", "points"), minimum_ram_gb="positive",
             minimum_ssd_gb="positive", minimum_battery_pct="percent",
             discount_bps="rate", max_age_days="age", stress_bps="rate", driver=DRIVERS)
PEER = dict(venue="text", listing_id="text", seller="text", day="date",
            variant="text", grade=GRADES, currency=CURRENCIES, ask="positive")
PROPOSAL = dict(offer=("A", "B"), target=("A", "B"), text="words", quote="words",
                value="positive", predicate=("gte", "lte", "eq"))
IDENTITY = dict(unit="text", variant="text", grade=GRADES)
PREMIUM = dict(unit="text", currency=CURRENCIES, amount="money")
LIMITS = {"money": (0, 10**12), "positive": (1, 10**12), "percent": (0, 100),
          "rate": (0, 9999), "age": (1, 365)}
MAX_BYTES = 192 * 1024


def template():
    return json.loads(Path(__file__).with_name("sample.json").read_text(encoding="utf-8"))


def key(s):
    return " ".join(unicodedata.normalize("NFKC", s or "").casefold().split())


def _object(obj, keys, path):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{path} needs exactly the documented fields. Use null for unknown evidence.")


def _valid(value, kind):
    if value is None:
        return True
    if isinstance(kind, tuple):
        return value in kind
    if kind == "flag":
        return type(value) is bool
    if kind in LIMITS:
        low, high = LIMITS[kind]
        return type(value) is int and low <= value <= high
    if not isinstance(value, str) or not value.strip() or len(value) > (1000 if kind == "words" else 160):
        return False
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs") and not (kind == "words" and c == "\n") for c in value):
        return False
    if kind == "date":
        try:
            return date.fromisoformat(value).isoformat() == value
        except ValueError:
            return False
    if kind == "city":
        return bool(re.fullmatch(r"[a-zA-Z][a-zA-Z -]{0,50}", value))
    return True


def _fields(obj, kinds, path, *, required=()):
    _object(obj, kinds, path)
    for name, kind in kinds.items():
        if (name in required and obj[name] is None) or not _valid(obj[name], kind):
            raise ValueError(f"Check {path}.{name}. Expected {kind}.")


def normalize(raw):
    """An omitted observation is as unknown as an explicit null. Never fill prices."""
    case = deepcopy(raw)
    if isinstance(case, dict) and isinstance(case.get("offers"), dict):
        for row in case["offers"].values():
            if isinstance(row, dict):
                for group, kinds in GROUPS.items():
                    record = row.setdefault(group, {})
                    if isinstance(record, dict):
                        for field in kinds:
                            record.setdefault(field, None)
    validate(case)
    return case


def validate(case):
    _object(case, ("schema", "evidence", "as_of", "currency", "buyer", "premium",
                   "offers", "peers", "ram_edit"), "Document")
    if case["schema"] != SCHEMA or case["evidence"] != "SYNTHETIC":
        raise ValueError("Use the synthetic buyer-lab/1 document. Real evidence is unsupported.")
    if not case["as_of"] or not _valid(case["as_of"], "date") or case["currency"] not in CURRENCIES:
        raise ValueError("Choose a calendar date and one supported currency.")
    _fields(case["buyer"], BUYER, "buyer", required=("task", "mode", "goal", "protocol", "minimum_ram_gb"))
    _object(case["offers"], SLOTS, "offers")
    _object(case["premium"], ("A", "B"), "premium")
    for slot, premium in case["premium"].items():
        _fields(premium, PREMIUM, f"premium.{slot}")
    for slot, row in case["offers"].items():
        _object(row, (*IDENTITY, *GROUPS), slot)
        _fields({k: row[k] for k in IDENTITY}, IDENTITY, slot, required=IDENTITY)
        if (row["grade"] == "new") != (slot == "N"):
            raise ValueError("N must be new. A and B must be used.")
        for group, kinds in GROUPS.items():
            _fields(row[group], kinds, f"{slot}.{group}")
    if len({key(row["unit"]) for row in case["offers"].values()}) != len(SLOTS):
        raise ValueError("Use a distinct physical unit ID for each offer.")
    ids = [key(r["listing"]["listing_id"]) for r in case["offers"].values() if r["listing"]["listing_id"]]
    if len(set(ids)) != len(ids):
        raise ValueError("The same listing cannot describe multiple units.")
    if not isinstance(case["peers"], list) or len(case["peers"]) > 100:
        raise ValueError("Supply up to 100 observations.")
    for i, peer in enumerate(case["peers"]):
        _fields(peer, PEER, f"peers[{i}]")
    if case["ram_edit"] is not None:
        _fields(case["ram_edit"], PROPOSAL, "ram_edit")
