"""One vocabulary for RAM rules, buyer statements and scoped approvals."""
import re

MINIMUM = r"minimal|minimum|min\.?|setidaknya|paling sedikit|at least"
MAXIMUM = r"maksimal|maksimum|maks\.?|maximum|max\.?|paling banyak|paling mahal|at most|up to"
WORDS = {'gte': 'minimal', 'lte': 'maksimal', 'eq': 'tepat'}
DIRECTIONS = {
    'gte': rf'{MINIMUM}|gte|>=|≥',
    'lte': rf'{MAXIMUM}|lte|<=|≤',
    'eq': r'tepat|persis|exactly|exact|eq|=',
}
_BOUND = '(?:' + '|'.join(DIRECTIONS.values()) + ')'
RAM = re.compile(rf"\b(?:{_BOUND}\s*)?(?:RAM\s*(?:{_BOUND}\s*)?(\d{{1,3}})\s*GB|(\d{{1,3}})\s*GB\s*RAM)\b", re.I)
ASK_LIMIT = 'Berapa RAM yang Anda maksud dalam GB? Pilih satu batas, misalnya minimal 16 GB, maksimal 16 GB, atau tepat 16 GB.'


def directions(quote):
    tokens = re.findall(rf">=|<=|≥|≤|=|(?<!\w){_BOUND}(?![a-z])", quote, re.I)
    return {p for p, pattern in DIRECTIONS.items() if any(re.fullmatch(pattern, v, re.I) for v in tokens)}


def label(rule):
    return f"RAM {WORDS[rule['predicate']]} {rule['value']} GB"


def numeric(rule):
    return (rule['field']=='ram' and rule.get('unit')=='GB' and
            rule['predicate'] in WORDS and type(rule['value']) in (float, int))


def same_slot(active, proposal):
    """A card edit can change the operand only, never the rule's meaning."""
    return (active.get('active') and active['subject'] in ('product', 'offer')
            and all(active.get(k)==proposal.get(k) for k in
                    ('id','field','subject','unit','protocol','predicate','applies_to')))


def local_question(proposal):
    return (f"{label(proposal)} tidak cocok dengan aturan aktif pada kartu ini. "
            "Terapkan ke semua atau tulis ulang usul RAM? Belum ada perubahan.")
