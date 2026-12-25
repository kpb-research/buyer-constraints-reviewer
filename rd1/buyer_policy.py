"""Explicit buyer policy spans. Do not turn seller prices into personal willingness to pay."""
import re

from .amounts import PRICE, policy_decimal
from .utterance import supported

# A number belongs to its own clause. Preserve the original quote including currency.
LABELS = {
    'budget': ('Anggaran pembelian', 'IDR', r'anggaran pembelian(?: saya)?|(?:my )?purchase budget'),
    'incremental_preference_wtp': ('Tambahan untuk preferensi', 'IDR',
        r'saya (?:bersedia|mau) (?:membayar|bayar) (?:tambahan|ekstra)|I (?:am willing to pay|will pay) (?:an )?extra'),
    'minimum_new_equivalent_discount': ('Diskon minimum dari barang baru setara', 'fraction',
        r'diskon (?:minimum|minimal) dari (?:barang|produk) baru (?:yang )?setara|minimum new equivalent discount'),
    'max_comparable_age_days': ('Umur maksimum pembanding', 'days',
        r'(?:umur|usia) (?:harga )?pembanding (?:maksimal|maksimum)|maximum comparable age'),
}
VALUE={'IDR':PRICE,'days':re.compile(r'\d{1,8}\s*(?:hari|days?)\b',re.I),
       'fraction':re.compile(r'\d{1,3}(?:[.,]\d{1,9})?\s*%')}
END=re.compile(r'\s*(?:$|[.;!,](?!\d)|\b(?:dan|and)\s+(?=saya\b|I\b|harga\b|RAM\b))',re.I)
ASK='Sebutkan satu nilai per batas pembelian. Sertakan rupiah, persen atau hari sesuai kebutuhan.'


def extract(text, words):
    spans, rows, ask = list(words), [], None
    for field,(label,unit,pattern) in LABELS.items():
        hits=list(re.finditer(r'\b(?:'+pattern+r')\b\s*(?:(?:adalah|is|sebesar|maksimal|menjadi)\s+|[:=]\s*)?', words,re.I))
        if not hits:continue
        numbers=[VALUE[unit].match(words,m.end()) for m in hits]
        for m in numbers:
            if m:spans[m.start():m.end()]=' '*(m.end()-m.start())
        m=numbers[0]
        if (len(hits)!=1 or not m or not END.match(words,m.end()) or text.count(m[0])!=1
                or not supported(text,m[0])):
            ask=ASK
            continue
        try:n=policy_decimal(field,unit,m[0])
        except ValueError:n=None
        if (n is None or n>=10**15 or n==0 and field in ('budget','max_comparable_age_days')
                or unit=='fraction' and n>=1):
            ask=ASK
            continue
        rows.append((field,label,float(n) if unit=='fraction' else int(n),m[0],unit))
    return ''.join(spans),rows,ask
