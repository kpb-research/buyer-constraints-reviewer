"""Separate public screens for synthetic electronics. All comparisons use exact ratios."""
from fractions import Fraction
from math import ceil
from .evidence import bound, market, read_offer
from .model import PROTOCOLS, SLOTS, normalize
from examples.reviewer_exercise import minimum_issue


def _ratio(a, b):
    return Fraction(a, b) if a is not None and b else None


def _scaled(amount, ratio):
    return amount * ratio if amount is not None and ratio is not None else None


def _economics(row, new):
    # A failed or uninspected reference cannot establish new-equivalent value.
    reference_ok = not new["failures"] and not new["inspection_gaps"]
    performance = _ratio(row["capacity"], new["capacity"]) if reference_ok else None
    value = _scaled(performance, _ratio(new["all_in"], row["all_in"]))
    return dict(output_ratio=performance, relative_value=value,
                cost_at_new_output=_ratio(row["all_in"], performance),
                output_at_new_cost=_scaled(new["capacity"], value),
                new_sticker_at_output=_scaled(new["price"], performance),
                cost_per_output=_ratio(row["all_in"], row["capacity"]))


def _preference(case, slot):
    row = case["offers"][slot]
    pref = row["preference"]
    if (bound(case, row, "preference") and pref["driver"] == case["buyer"]["driver"]
            and pref["driver"] and pref["tier"] and pref["reason"]):
        return dict(tier=pref["tier"], reason=pref["reason"], source=pref["source"])
    return None


def _stress(value, bps):
    """Simultaneously stress both measurements, reference price and effective cost."""
    if value is None or bps is None:
        return None
    shock = Fraction(bps, 10000)
    return value * (1 - shock)**2 / (1 + shock)**2


def _d141(case, slot, row, new):
    band = market(case, case["offers"][slot], strict=True)
    price, repair = row["price"], row["repair"]
    cost = price + repair if price is not None and repair is not None else None
    performance = row["economics"]["output_ratio"]
    value = _scaled(performance, _ratio(new["price"], cost))
    downside = _stress(value, case["buyer"]["stress_bps"])
    if row["failures"]:
        status, why = "SKIP", row["failures"][0]
    elif row["inspection_gaps"]:
        status, why = "ABSTAIN", row["inspection_gaps"][0]
    elif value is None or case["buyer"]["minimum_output"] is None:
        status, why = "ABSTAIN", "Need comparable tests, prices and a stated need."
    elif band["median"] is None:
        status, why = "ABSTAIN", "Need seven current matched listings, seven sellers and no invalid cohort rows."
    elif performance < Fraction(55, 100):
        status, why = "SKIP", "Less than 55% of reference performance."
    elif value < 1:
        status, why = "SKIP", "Less useful output per effective asking-price unit than new."
    elif cost > band["median"]:
        status, why = "SKIP", "Effective ask exceeds the trimmed median."
    elif cost > band["p25"]:
        status, why = "NEGOTIATE", "Effective ask exceeds the lower quartile."
    else:
        status, why = "BUY_ELIGIBLE", "Value passes at or below the lower quartile."
    base = status
    if status in ("BUY_ELIGIBLE", "NEGOTIATE") and (downside is None or downside < 1):
        status = "ABSTAIN"
        why = "Set an explicit stress scenario." if downside is None else "Value falls below parity under stress."
    return dict(scope="Quant only", market=band, effective_ask=cost, relative_value=value,
                stressed_value=downside, before_stress=base, status=status, reason=why)


def _ceiling_result(row, cap, missing):
    cost = row["all_in"]
    gap = None
    if row["failures"]:
        status, reason = "SKIP", row["failures"][0]
    elif missing or cap is None or cost is None:
        status, reason = "ABSTAIN", missing or "Complete the quote, market, benchmark and buyer limits."
    elif cap < 1:
        status, reason = "SKIP", "No positive whole-currency ceiling."
    elif cost <= cap:
        status, reason = "BUY_ELIGIBLE", "All-in cost is within the ceiling."
        gap = 0
    else:
        status, reason = "NEGOTIATE", "Reduce all-in cost to the ceiling or walk away."
        gap = ceil(cost - cap)
    return dict(status=status, reason=reason, ceiling=cap, reduction=gap)


def _d142(case, slot, row):
    buyer, premium = case["buyer"], case["premium"][slot]
    band = market(case, case["offers"][slot], strict=False)
    budget, discount = buyer["budget"], buyer["discount_bps"]
    hurdle = None if discount is None else _scaled(row["economics"]["new_sticker_at_output"],
                                                     Fraction(10000 - discount, 10000))
    median = band["median"]

    def cap(extra):
        if None in (budget, median, hurdle, extra):
            return None
        return min(budget, median + extra, hurdle + extra)

    missing = row["inspection_gaps"] + row["evidence_gaps"]
    if median is None:
        missing.append("Need three current matched listings from two sources.")
    gap = missing[0] if missing else None
    objective = _ceiling_result(row, cap(0), gap)
    personal = None
    wtp = None
    if buyer["mode"] == "Integrated":
        if premium["unit"] == row["unit"] and row["preference"]:
            wtp = premium["amount"]
        why = "Confirm this unit’s preference evidence and explicit premium, including zero."
        personal = _ceiling_result(row, cap(wtp), gap if wtp is not None else why)
    return dict(market=band, hurdle_ceiling=hurdle, objective=objective, personal=personal,
                wtp=wtp, relies_on_premium=bool(personal and personal["status"] == "BUY_ELIGIBLE"
                                               and objective["status"] != "BUY_ELIGIBLE"))


def _inspection(row, mode):
    """Only order further review. No combination of screens authorizes a purchase."""
    if row["failures"]:
        return "SKIP", row["failures"][0]
    if mode == "Qualt":
        return "ABSTAIN", "Preference alone cannot validate the price or unit."
    left = row["d141"]
    right = row["d142"]["personal"] or row["d142"]["objective"]
    if "ABSTAIN" in (left["status"], right["status"]):
        return "ABSTAIN", (left if left["status"] == "ABSTAIN" else right)["reason"]
    if left["status"] != right["status"]:
        return "ABSTAIN", "The screens disagree. Check the price bases and limits separately."
    if left["status"] == "BUY_ELIGIBLE":
        return "INSPECT", "Both screens pass conditionally. Verify the exact unit and terms in person."
    return right["status"], right["reason"]


def _best(rows, slots, score, *, high=False):
    if not slots:
        return []
    target = (max if high else min)(score(rows[k]) for k in slots)
    return [k for k in slots if score(rows[k]) == target]


def _sensitivity(rows, feasible, leaders, bps):
    """Find the exact all-in price at which the measured leader loses its edge."""
    if len(leaders) != 1 or len(feasible) < 2:
        return None
    leader = leaders[0]
    others = [s for s in feasible if s != leader]
    runners = _best(rows, others, lambda r: r["economics"]["cost_per_output"])
    row = rows[leader]
    at_tie = row["capacity"] * rows[runners[0]]["economics"]["cost_per_output"]
    downside = _stress(at_tie / row["all_in"], bps)
    return dict(leader=leader, runners=runners, break_even_all_in=at_tie,
                first_losing_all_in=int(at_tie) + 1, stressed_ratio=downside,
                robust=downside > 1 if downside is not None else None)


def _answer(rows, buyer):
    mode = buyer["mode"]
    feasible = [s for s in SLOTS if rows[s]["fit"] == "PASS" and rows[s]["affordable"] is True]
    quant = _best(rows, feasible, lambda r: r["economics"]["cost_per_output"])
    preferences = [s for s in SLOTS if rows[s]["preference"] and not rows[s]["failures"]]
    ordinal = _best(rows, preferences, lambda r: r["preference"]["tier"])
    selected = quant
    basis = "Lowest all-in cost per unit of tested output among qualifying offers."
    if mode == "Qualt":
        selected = ordinal
        basis = "Best supported preference tier, independent of price approval."
    elif mode == "Integrated" and len(quant) > 1 and set(quant) <= set(preferences):
        selected = _best(rows, quant, lambda r: r["preference"]["tier"])
        basis = "Preference refines only an exact economic tie."
    sensitivity = _sensitivity(rows, feasible, quant, buyer["stress_bps"]) if mode != "Qualt" else None
    if not selected:
        status, next_step = "ABSTAIN", "Resolve missing evidence or revise the stated requirements."
    elif mode == "Qualt":
        status, next_step = "PREFERENCE_ONLY", "Verify fit, delivered cost and condition separately."
    elif len(selected) > 1:
        status, next_step = "TIE", "The measured values tie. Compare supported preferences or terms."
    elif sensitivity and sensitivity["robust"] is not True:
        status, next_step = "PROVISIONAL", "Verify the leading unit’s repair estimate and repeat the matched tests."
    else:
        status, next_step = "LEAD", "Review the unit checks and independent price screens before inspection."
    return dict(mode=mode, selected=selected, basis=basis, quant=quant, preference=ordinal,
                status=status, next=next_step, sensitivity=sensitivity,
                least_spend=_best(rows, feasible, lambda r: r["all_in"]),
                most_output=_best(rows, feasible, lambda r: r["capacity"], high=True),
                pending=[s for s in SLOTS if rows[s]["fit"] == "UNKNOWN" or rows[s]["affordable"] is None],
                purchase_authorized=False)


def _public(obj):
    if isinstance(obj, Fraction):
        return str(obj)  # canonical exact ratios, even where the display is rounded
    if isinstance(obj, dict):
        return {k: _public(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_public(v) for v in obj]
    return obj


def evaluate(case):
    """Recompute from the editable case only, never from a previous result."""
    case = normalize(case)
    buyer = case["buyer"]
    mode = buyer["mode"]
    minima = dict.fromkeys(SLOTS, buyer["minimum_ram_gb"])
    proposal = case["ram_edit"]
    edit = {"status": "NONE", "reason": "No local RAM change."}
    if proposal:
        reason = minimum_issue(buyer["minimum_ram_gb"], **proposal)
        if not reason:
            minima[proposal["offer"]] = proposal["value"]
        edit = dict(status="HELD" if reason else "APPLIED",
                    reason=reason or f"Only {proposal['offer']} now requires {proposal['value']} GB.")
    rows = {k: read_offer(case, k, minima[k]) for k in SLOTS}
    for slot, row in rows.items():
        row["economics"] = _economics(row, rows["N"])
        row["preference"] = _preference(case, slot)
        row["fit"] = ("FAIL" if row["failures"] else "UNKNOWN" if
                      row["inspection_gaps"] or row["capacity"] is None
                      or buyer["minimum_output"] is None else "PASS")
        if slot == "N":
            continue
        row["d141"] = row["d142"] = None
        if mode != "Qualt":
            row["d141"] = _d141(case, slot, row, rows["N"])
            row["d142"] = _d142(case, slot, row)
        row["review"], row["next"] = _inspection(row, mode)
    return _public(dict(schema="buyer-result/1", evidence="SYNTHETIC",
                        output_unit=PROTOCOLS[buyer["protocol"]][1],
                        answer=_answer(rows, buyer), ram_edit=edit, offers=rows))
