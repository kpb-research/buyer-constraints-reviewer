"""Keep proposals separate from acts of the buyer.

The host supplies a typed interpretation. These guards limit *who* may change
a fact and *which span* supports it. They do not require a vocabulary of
approved product attributes. Uncertain interpretations stay open to the buyer.
"""
import re


# Ignore punctuation inside quotations, grouped amounts and product numbers.
# A new first-person clause can establish a choice after an unrelated question.
_BOUNDARY = re.compile(
    r"[;!?\n]+|\.(?=\s|$)(?<!\bRp\.)(?<!\bmin\.)(?<!\bmax\.)(?<!\bmaks\.)|"
    r"\b(?:but|tetapi|tapi|namun|sedangkan)\b|(?<=\s)(?=tanpa\s)|(?:,|\b(?:and|dan)\b)\s+"
    r"(?=(?:I|saya|aku|please|tolong|tidak boleh|dilarang|must not)\b)", re.I)
_ATTRIBUTION = re.compile(
    r"\b(?:kata|menurut|dari|by|according to)\s+(?:the\s+)?(?:seller|penjual|toko|iklan|vendor|listing|advert|ad)\b|"
    r"\b(?:seller|toko|penjual|vendor|iklan|advertisement|advert|ad|teman saya|my (?:colleague|friend))"
    r"(?:\s+(?:bilang|menyebut|minta|mengatakan|menulis|menawarkan|mengutamakan|mengklaim|says?|claims?|states?|"
    r"asks?|reports?|wrote|recommends?|prefers?|wants?)\b|\s*[:\-])|"
    r"\b(?:di iklan|tertulis|described as|sudah termasuk|comes? with|installed on|"
    r"(?:saran|usulan|rekomendasi) (?:penjual|toko|vendor)|(?:seller|shop)(?:'s|’s)? suggestion|"
    r"dulu|sebelumnya|tadinya|awalnya|previously|originally|used to)\b", re.I)
_UNRESOLVED = re.compile(
    r"\b(?:what if|kalau|jika|seandainya|andaikan|if|whether|belum|ragu|mungkin|batal|"
    r"haven['’]t|unsure|undecided|considering|might|maybe|would|should|could|"
    r"kecuali|except|excluding|selain|apakah|bagaimana|does (?:it|this|the)|can (?:it|this|the)|verify|"
    r"tolong (?:cek|periksa) (?:ram|ssd|penyimpanan|harga)|teliti|telusuri|cari tahu|riset|selidiki|"
    r"research|investigate|look into|look up|find out|want to know)\b", re.I)
_NEGATIVE = re.compile(
    r"\b(?:bukan|tidak|jangan|tanpa|no longer|not|never|don['’]t|doesn['’]t|isn['’]t|instead of)\b", re.I)
_EXCLUDE = re.compile(r"\b(?:tidak boleh|dilarang|tanpa|exclude|jangan|without|must not|no)\b", re.I)
_WITHDRAW = re.compile(
    r"^[,.;!\s]*(?:(?:but|tetapi|tapi|namun)\s+)?(?:I(?:['’]m| am)? |saya )?"
    r"(?:belum (?:yakin|memutuskan|memilih|setuju)|masih ragu|not (?:yet )?sure|unsure|"
    r"haven['’]t (?:decided|chosen)|changed my mind|belum jadi|tidak wajib)\b"
    r"(?!\s+(?:about|tentang|soal)\b)", re.I)
_ACK = re.compile(
    r"\s*(?:baik|oke|ok(?:ay)?|ya|yes|terima kasih|thank you|thanks|tetap|tetap seperti itu|"
    r"baik,?\s+tetap seperti itu|setuju|tidak ada perubahan|keep (?:it|as is)|no change)[.! ]*", re.I)
ALL_OFFERS = re.compile(r"\b(?:semua(?: penawaran)?|seluruh penawaran|umum|all(?: offers)?)\b", re.I)


_CONDITION_PAIR = re.compile(
    r"\b(?:(?:bandingkan\s+)?laptop\s+(?:baru\s+(?:atau|dan)\s+bekas|bekas\s+(?:atau|dan)\s+baru)"
    r"|(?:compare\s+)?(?:new\s+(?:or|and)\s+used|used\s+(?:or|and)\s+new)\s+laptops?)\b", re.I)


def outside_condition_pair(clause):
    """Scope 'or' to the two laptop conditions, retaining offsets and all other choices."""
    return _CONDITION_PAIR.sub(lambda m: ' '*len(m[0]), clause)


def scope_reply(text):
    return bool(re.fullmatch(r"(?:untuk )?semua(?: penawaran)?|all(?: offers)?", text.strip(" .!"), re.I))


def acknowledgement(text):
    return bool(_ACK.fullmatch(text))


def withdrawn(text, quote):
    return bool(_WITHDRAW.match(text.partition(quote)[2]))


def _unquoted(text):
    """Preserve offsets. A quote may contain several sentences or be unfinished."""
    mask = list(text)
    closing = None
    for i, char in enumerate(text):
        if closing:
            mask[i] = ' '
            if char == closing:
                closing = None
        elif char in '“«‘' or char in "\"'" and (not i or not text[i-1].isalnum()):
            closing = {'“':'”', '‘':'’', '«':'»'}.get(char, char)
            mask[i] = ' '
    return ''.join(mask)


def clauses(text):
    masked = _unquoted(text)
    start = 0
    for end in _BOUNDARY.finditer(masked):
        yield start, end.end(), masked[start:end.end()]
        start = end.end()
    if start < len(text):
        yield start, len(text), masked[start:]


def _asserted(part, exclusion=False):
    if '?' in part or _ATTRIBUTION.search(part) or _UNRESOLVED.search(part):
        return False
    if _NEGATIVE.search(part):
        return bool(exclusion and _EXCLUDE.search(part))
    return True


def assertion_text(text):
    """Offset-preserving view for the limited standalone interpreter."""
    return ''.join(part if _asserted(part) else ' ' * len(part) for _, _, part in clauses(text))


def supported(text, quote, *, exclusion=False):
    """A claim in the wrong voice must not overwrite a previously stated fact."""
    if not quote.strip() or quote not in text or withdrawn(text,quote):
        return False
    # Structured edits quote the complete proposed predicate verbatim. Quoted
    # string values in a structured array are literals, not another speaker.
    if quote == text and re.search(r'\s(?:eq|lte|gte|exists|in|not_in|range|research|qualitative)\s',text):
        return _asserted(_unquoted(text), exclusion)
    if quote in assertion_text(text) and not exclusion:
        return True
    return any(quote in part and _asserted(part,exclusion) for _,_,part in clauses(text))
