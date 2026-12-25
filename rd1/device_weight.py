"""A buyer's laptop weight limit is a product constraint, never a preference weight."""
import re
from decimal import Decimal

from .typed import equal
from .utterance import assertion_text, outside_condition_pair

FIELD = 'device_weight'
_LABELS = {'berat perangkat', 'berat laptop', 'bobot perangkat', 'bobot laptop',
           'device weight', 'laptop weight', 'notebook weight'}
_NUMBER = r'[0-9]{1,7}(?:[.,][0-9]{1,3})?'
_MASS = rf'{_NUMBER}\s*(?:kg|kilogram|g|gram)\b'
_AMOUNT = re.compile(rf'(?<![\w.,+-]){_MASS}', re.I)
_UPPER = re.compile(
    r'(?<!\w)(?:(?:berat|bobot|weight)(?:nya|\s+(?:laptop|perangkat))?\s*[:=]?\s*)?'
    r'(?:maksimal|maksimum|maks\.?|maximum|max\.?|paling berat|paling banyak|at most|≤|<=)'
    rf'\s*(?P<amount>{_MASS})', re.I)
_OTHER = re.compile(
    r'\b(?:paket|pengiriman|kirim(?! ke\b)|bungkus|kemasan|ongkir|shipping|packag\w*|boxed|'
    r'pengisi daya|charger|adaptor|adapter|baterai cadangan|tas|bag|monitor|aksesori|total berat)\b', re.I)
_SPLIT = re.compile(r'[,;!?]|\.(?=\s|$)|\b(?:dan|and)\b', re.I)


def grams(value):
    """Convert exact device measurements only. Indonesian 1.001 g denotes 1001 g."""
    if not isinstance(value, str):
        return None
    match = re.fullmatch(rf'\s*({_NUMBER})\s*(kg|kilogram|g|gram)\s*', value, re.I)
    if not match:
        return None
    digits, unit = match.groups()
    if unit.casefold().startswith('k'):
        amount = Decimal(digits.replace(',', '.')) * 1000
    elif re.fullmatch(r'[1-9][0-9]{0,2}\.[0-9]{3}', digits):
        amount = int(digits.replace('.', ''))
    elif digits.isascii() and digits.isdigit():
        amount = int(digits)
    else:
        return None
    return int(amount) if amount > 0 else None


def limit(words):
    """Return one bound and its source span, or request clarification without guessing."""
    words = outside_condition_pair(words)
    masses = list(_AMOUNT.finditer(words))
    bounds = list(_UPPER.finditer(words))
    if not bounds and not masses:
        return None, None
    if len(bounds) == 1 and len(masses) <= 1:
        match = bounds[0]
        before = _SPLIT.split(words[:match.start()])[-1]
        after = _SPLIT.split(words[match.end():], maxsplit=1)[0]
        value = grams(match['amount'])
        if (value and (not masses or masses[0].span() == match.span('amount'))
                and not _OTHER.search(before + ' ' + after)
                and not re.search(r'\b(?:atau|or|sekitar|kurang lebih)\b|±', before + ' ' + after, re.I)):
            return (value, match[0]), None
    return None, 'Berapa batas berat perangkat saja, tanpa kemasan dan aksesori? Misalnya, berat maksimal 1 kg.'


def validate(rule, turn):
    if (rule['subject'] != 'product' or rule['unit'] != 'g' or rule['protocol'] is not None
            or rule['predicate'] != 'lte' or type(rule['value']) is not int or rule['value'] <= 0):
        raise ValueError('Gunakan batas berat perangkat dalam gram bulat.')
    quote = rule['quote'].strip()
    edited = re.search(r'\slte\s+([0-9]+)\s+g$', quote)
    bound, _ = limit(quote)
    expected = int(edited[1]) if edited else bound[0] if bound else None
    if not equal(expected, rule['value']):
        raise ValueError('Batas berat berbeda dari kutipan pembeli.')
    if edited:
        if quote != turn.strip() or not re.fullmatch(
                r'(?:Untuk [^\n]+, )?(?:Berat perangkat|Bobot laptop|Berat laptop|Berat) lte [0-9]+ g',quote,re.I):
            raise ValueError('Periksa perubahan batas berat perangkat.')
    else:
        # A well-typed substring can be taken from a shipping constraint.
        context = re.sub(r'https?://\S+', ' ', assertion_text(turn))
        full, _ = limit(context)
        if not full or full[0] != expected or full[1] not in turn or turn.count(quote) != 1:
            raise ValueError('Kutip batas berat perangkat yang pasti, tanpa kemasan atau aksesori.')


def seller(offer):
    """A family minimum and a shipping parcel never supply an exact SKU measurement."""
    fields = offer['fields']
    if not (offer.get('context_category') == 'laptop' and (fields.get('sku') or '').strip()
            and offer.get('origin') == 'BACKEND_API_CAPTURE'):
        return [], False
    exact = [g for key, text in fields.items()
             if key.startswith('attribute.') and key[10:].casefold().strip() in _LABELS
             if (g := grams(text)) is not None]
    ambiguous = any(k in _LABELS for k in fields.get('attribute_conflicts', {}))
    return exact, ambiguous or len(set(exact)) > 1

def listing_clue(offer):
    """Quote a bounded catalogue hint. Never pass a generic/approximate figure to fit."""
    if offer.get('context_category')!='laptop' or offer.get('origin')!='BACKEND_API_CAPTURE':
        return None
    readings=[]
    for key,value in offer['fields'].items():
        if not key.startswith('attribute.') or not isinstance(value,str):
            continue
        label=key[10:].strip().casefold()
        if label not in _LABELS | {'berat','weight','bobot'}:
            continue
        if re.fullmatch(rf'(?:(?:±|~|sekitar|approx\.?|mulai dari|starting (?:at|from))\s*)?{_MASS}',value,re.I):
            readings.append(value)
    if len(readings)==1:
        return readings[0]
