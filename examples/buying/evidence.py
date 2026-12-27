"""Admit each piece of synthetic evidence independently before doing arithmetic."""
from collections import Counter
from datetime import date
from fractions import Fraction

from rd1 import order_cost
from .model import CHECKS, PROTOCOLS, key


def budget_for(case):
    buyer = case["buyer"]
    return buyer["budget"] if buyer["budget_currency"] == case["currency"] else None


def output_floor(buyer):
    unit = PROTOCOLS[buyer["protocol"]][1]
    return buyer["minimum_output"] if buyer["minimum_output_unit"] == unit else None


def current(day, as_of, window):
    if not day or window is None:
        return False
    age = (date.fromisoformat(as_of) - date.fromisoformat(day)).days
    return 0 <= age <= window


def bound(case, row, group):
    """Do not implicitly follow edits to identity, seller, grade or currency."""
    record = row[group]
    if not record["source"] or not current(record["day"], case["as_of"], case["buyer"]["max_age_days"]):
        return False
    expected = {k: row[k] for k in ("unit", "variant", "grade")}
    expected.update(currency=case["currency"], seller=row["listing"]["seller"],
                    listing_id=row["listing"]["listing_id"])
    return all(record[k] == v and v is not None for k, v in expected.items() if k in record)


def _delivery(case, row, price):
    """A printed amount cannot substitute for an unknown line or a different unit."""
    delivery, listing = row["delivery"], row["listing"]
    city = case["buyer"]["destination"]
    if price is None or not bound(case, row, "delivery") or delivery["day"] != listing["day"]:
        return None, "Recheck quote source, unit, seller, listing, currency and date."
    if (not city or key(delivery["destination"]) != key(city)
            or delivery["quantity"] != 1 or delivery["item"] != price):
        return None, "Confirm one unit, the listing price and the buyer’s destination."
    charges = ("shipping", "tax", "fees", "total")
    missing = [name for name in charges if delivery[name] is None]
    if case["currency"] == "IDR":
        offer = dict(listing, origin="PUBLIC_SYNTHETIC_QUOTE", offer_id=row["unit"],
                     price=str(price), quantity=1)
        fields = dict(item="harga barang", shipping="ongkir", tax="pajak tambahan",
                      fees="biaya wajib lain", total="total")
        # A present null must be omitted before calling the frozen parser.
        lines = {label: "Rp" + str(delivery[k]) for k, label in fields.items()
                 if delivery[k] is not None}
        lines.update(tujuan=delivery["destination"], jumlah="1")
        try:
            quote = order_cost.parse(lines, offer)
        except ValueError:
            return None, "The printed total conflicts with the one-unit charges."
        rules = [dict(active=True, field="destination", subject="buyer", origin="stated", value=city)]
        result = order_cost.assess(offer, rules, dict(day_wib=delivery["day"], quote=quote))
        if result["basis"] != "REPORTED_DELIVERED":
            return None, ("Missing " + ", ".join(missing) if missing else "Recheck the IDR quote.")
        return result["total"], None
    # USD is a separate whole-dollar synthetic exercise. Never relabel dollars as rupiah.
    if missing:
        return None, "Missing " + ", ".join(missing)
    if price + sum(delivery[k] for k in charges[:-1]) != delivery["total"]:
        return None, "The printed total conflicts with the one-unit charges."
    return delivery["total"], None


def read_offer(case, slot, minimum_ram):
    row = case["offers"][slot]
    buyer = case["buyer"]
    listing, test, report = row["listing"], row["test"], row["inspection"]
    gaps, fails = [], []
    price = listing["price"]
    if (not bound(case, row, "listing") or listing["in_stock"] is not True
            or listing["unconditional"] is not True or price is None):
        price = None
        gaps.append("Confirm a current unconditional price and availability for this exact unit.")
    delivered, reason = _delivery(case, row, price)
    if reason:
        gaps.append(reason)
    output = None
    if (bound(case, row, "test") and test["basis"] == "tested"
            and test["protocol"] == buyer["protocol"] and test["value"] is not None):
        output = (Fraction(3600, test["value"]) if buyer["protocol"] == "encode-time-v1"
                  else Fraction(test["value"]))
    else:
        gaps.append("Obtain a current measured result for this unit on the selected protocol.")

    inspected = bound(case, row, "inspection")
    costs_match = inspected and report["cost_currency"] == case["currency"]
    repair = report["repair"] if costs_match else None
    unit_gaps = []
    if not inspected:
        unit_gaps.append("Recheck the inspection date, unit, variant, grade, seller and source.")
    else:
        for check in CHECKS:
            if report[check] is False:
                fails.append("Failed " + check.replace("_", " ") + " check.")
            elif report[check] is None:
                unit_gaps.append("Verify " + check.replace("_", " ") + ".")
        for field, floor in (("ram_gb", minimum_ram), ("ssd_gb", buyer["minimum_ssd_gb"]),
                             ("battery_pct", buyer["minimum_battery_pct"])):
            if report[field] is None or floor is None:
                unit_gaps.append("Confirm " + field.replace("_", " ") + " and its minimum.")
            elif report[field] < floor:
                fails.append(f"{field.replace('_', ' ')} is below {floor}.")
        if not report["wear"] or report["risk"] is None:
            unit_gaps.append("Record physical condition and a residual risk review.")
        if report["risk"] == "high":
            unit_gaps.append("High residual risk needs review.")
        if report["support_months"] is None or report["support_months"] <= 12:
            unit_gaps.append("Confirm more than 12 months of useful support.")
        if slot != "N" and not report["depreciation_note"]:
            unit_gaps.append("Review depreciation and remaining life without guessing a rate.")
    if repair is None:
        unit_gaps.append(f"Confirm repair in {case['currency']}, including an explicit zero if none.")
    minimum = output_floor(buyer)
    if minimum is None:
        gaps.append(f"Specify the minimum output in {PROTOCOLS[buyer['protocol']][1]}.")
    elif output is not None and output < minimum:
        fails.append("Measured output falls below the buyer’s minimum.")
    total = delivered + repair if delivered is not None and repair is not None else None
    budget = budget_for(case)
    if budget is None:
        gaps.append(f"Confirm the buyer’s budget in {case['currency']}.")
    return dict(unit=row["unit"], minimum_ram_gb=minimum_ram, price=price, delivered=delivered,
                repair=repair, all_in=total, capacity=output, failures=fails, inspection_gaps=unit_gaps,
                evidence_gaps=gaps, affordable=total <= budget if total is not None and budget else None,
                condition_note=report["wear"] if inspected else None,
                residual_value=report["residual_value"] if costs_match else None,
                depreciation_pct=report["depreciation_pct"] if inspected else None)


def _quantile(prices, q):
    index = Fraction((len(prices) - 1) * q, 4)
    lo = int(index)
    return prices[lo] + (index - lo) * (prices[min(lo + 1, len(prices) - 1)] - prices[lo])


def market(case, row, *, strict):
    """Use the candidate's cohort only. Remove all copies of a duplicated listing."""
    offers = case["offers"].values()
    listed = {key(o["listing"]["listing_id"]) for o in offers}
    sellers = {key(o["listing"]["seller"]) for o in offers}
    ids = Counter(key(p["listing_id"]) for p in case["peers"])
    age = case["buyer"]["max_age_days"]
    if strict and age is not None:
        age = min(30, age)
    accepted, excluded = [], []
    for p in case["peers"]:
        if p["variant"] != row["variant"] or p["grade"] != row["grade"]:
            continue
        listing = key(p["listing_id"])
        if (not all(p.values()) or p["currency"] != case["currency"]
                or listing in listed or key(p["seller"]) in sellers or ids[listing] != 1
                or not current(p["day"], case["as_of"], age)):
            excluded.append(p["listing_id"])
        else:
            accepted.append(p)
    prices = sorted(p["ask"] for p in accepted)
    n = len(prices)
    distinct = len({key(p["seller"]) for p in accepted})
    sources = len({key(p["venue"]) for p in accepted})
    sufficient = (n >= 7 and distinct >= 7 and not excluded) if strict else (n >= 3 and sources >= 2)
    sample = prices[1:-1] if strict else prices
    return dict(count=n, sellers=distinct, sources=sources, excluded=excluded,
                listings=[p["listing_id"] for p in accepted],
                p25=_quantile(sample, 1) if sufficient and strict else None,
                median=_quantile(sample, 2) if sufficient else None,
                p75=_quantile(sample, 3) if sufficient and strict else None)
