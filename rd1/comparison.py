"""New public bridge for order_cost.assess. Only synthetic, single-unit IDR offers.

This module does not validate live listings. The public input reader checks the
specific unit, source, seller, quote and freshness before calling the assessor.
"""
from datetime import date


def _ask_basis(offer, requirements):
    if (offer.get("origin") != "PUBLIC_SYNTHETIC_QUOTE"
            or offer.get("currency") != "IDR" or type(offer.get("quantity")) is not int or offer["quantity"] != 1
            or offer.get("in_stock") is not True or offer.get("unconditional") is not True
            or not all(isinstance(offer.get(k), str) and offer[k].strip()
                       for k in ("offer_id", "variant", "source", "seller", "listing_id", "day"))
            or offer["offer_id"] not in requirements):
        return None
    price = offer.get("price")
    if not isinstance(price, str) or not price.isascii() or not price.isdigit() or not 0 < len(price) <= 13 or int(price) <= 0:
        return None
    try:
        return {"day": date.fromisoformat(offer["day"]).isoformat()}
    except ValueError:
        return None
