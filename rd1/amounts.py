"""Lossless quantities from a buyer's exact words. No FX, implicit unit or float rounding."""
from decimal import Decimal
import re

from .typed import equal, is_number

PRICE = re.compile(
    r"(?<!\w)(?:(?:Rp\.?\s*|IDR\s*)(\d+(?:[.,]\d+)*)(?:\s*(juta|jt|ribu|rb|million|thousand)\b)?"
    r"|(?<!\d[.,])(\d+(?:[.,]\d+)*)\s*(juta|jt|ribu|rb|IDR)\b)(?!\w|[.,]\d)", re.I)


def amount(match, *, allow_zero=False):
    digits = match[1] or match[3]
    suffix = (match[2] or match[4] or "").lower()
    if len(digits) > 24:
        return None
    if suffix and suffix != "idr":
        if not re.fullmatch(r"\d+(?:[.,]\d{1,2})?", digits):
            return None
        scale = 1_000_000 if suffix in ("juta", "jt", "million") else 1_000
        value = Decimal(digits.replace(",", ".")) * scale
    else:
        if not re.fullmatch(r"\d+|\d{1,3}(?:[.]\d{3})+|\d{1,3}(?:[,]\d{3})+", digits):
            return None
        value = Decimal(re.sub(r"[.,]", "", digits))
    if (0 if allow_zero else 1) <= value <= 10**15 and value == value.to_integral_value():
        return int(value)
    return None


def policy_decimal(field, unit, quote):
    """Recognize a single documented decimal, or an exact structured editor rendering."""
    text = quote.strip()
    typed = re.fullmatch(r".+\s(?:eq|lte|qualitative)\s(\d+(?:\.\d+)?)\s([A-Za-z]+)", text)
    if typed and typed[2] == unit:
        return Decimal(typed[1])
    if unit == 'IDR':
        match = PRICE.fullmatch(text)
        if match:
            value = amount(match, allow_zero=True)
            if value is None:
                raise ValueError("Nominal rupiah tidak jelas. Gunakan rupiah utuh.")
            return Decimal(value)
    if field == 'max_comparable_age_days' and unit == 'days':
        match = re.fullmatch(r"(\d+)\s*(?:hari|days?)", text, re.I)
        if match:
            return Decimal(match[1])
    if field == 'minimum_new_equivalent_discount' and unit == 'fraction':
        match = re.fullmatch(r"(\d+(?:[.,]\d{1,9})?)\s*%", text)
        if match:
            return Decimal(match[1].replace(',', '.')) / 100
    return None


def validate_number(rule, turn):
    """Reject a contradictory typed numeric limit when a directly checkable amount is stated.

    Structured requirements also support free-form words, ranges and unrelated units.
    Do not reinterpret product codes, a second dimension or a different clause as this limit.
    """
    value, quote = rule['value'], rule['quote']
    field, unit = rule['field'], rule['unit']
    if field == 'device_weight':
        from .device_weight import validate
        validate(rule, turn)
        return
    if not is_number(value) or rule['predicate'] not in ('gte', 'lte', 'eq'):
        return
    if field in ('item_price', 'landed_cost') and unit == 'IDR':
        amounts = [amount(m, allow_zero=True) for m in PRICE.finditer(quote)]
    elif field in ('ram','storage_capacity','ssd_capacity') and unit == 'GB':
        amounts = [Decimal(d.replace(',','.')) for d in
                   re.findall(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*GB\b", quote, re.I)]
        # A structured local edit may also include the SKU's display name.
        typed = re.search(r"\s(?:eq|gte|lte)\s(\d+(?:\.\d+)?)\sGB\s*$", quote)
        if typed:
            amounts = [Decimal(typed[1])]
        if field=='ram':
            from . import ram
            # A cropped number must not hide the comparator in the buyer's clause.
            span = ram.RAM.search(turn)
            source = span[0] if span and quote in span[0] else quote
            bounds = ram.directions(typed[0] if typed else source)
            if bounds and bounds!={rule['predicate']}:
                raise ValueError("Batas RAM berbeda dari kutipan. " + ram.ASK_LIMIT)
    else:
        return
    if len(amounts)==1 and (amounts[0] is None or not equal(value, amounts[0])):
        raise ValueError("Nilai batas berbeda dari kutipan pembeli. Periksa angka dan satuannya.")
