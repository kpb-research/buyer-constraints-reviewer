"""A documented one-item quote at a destination, distinct from the market asking price."""
from decimal import Decimal
import re

COMPONENTS = ('harga barang', 'ongkir', 'pajak tambahan', 'biaya wajib lain')
LABELS = frozenset((*COMPONENTS, 'jumlah', 'tujuan', 'total'))
_MONEY = re.compile(r'(?:Rp\.?|IDR)\s*([0-9]{1,13}|[1-9][0-9]{0,2}(?:\.[0-9]{3}){1,4})', re.I)


def _idr(value):
    if value is None:
        return None
    m = _MONEY.fullmatch(value)
    if not m:
        raise ValueError('Tulis biaya dalam rupiah utuh. Hapus baris biaya yang belum diketahui.')
    return int(m[1].replace('.', ''))


def parse(rows, offer):
    if not LABELS.intersection(rows):
        return None
    values = {field:_idr(rows.get(field)) for field in (*COMPONENTS, 'total')}
    price = values['harga barang']
    if price is not None and (offer.get('currency') != 'IDR' or not offer.get('price')
                              or Decimal(offer['price']) != price):
        raise ValueError('Harga barang harus sama dengan harga rupiah pada penawaran terpilih.')
    if rows.get('jumlah','1') != '1':
        raise ValueError('Periksa biaya untuk satu perangkat saja.')
    # Keep declared total and admitted total distinct. Never infer free shipping
    # or a zero mandatory charge from a missing line, even with a stated total.
    missing = [key for key in (*COMPONENTS,'total','jumlah','tujuan') if key not in rows]
    known = sum(values[key] for key in COMPONENTS if values[key] is not None)
    if values['total'] is not None and (known > values['total']
            or all(key in rows for key in COMPONENTS) and known != values['total']):
        raise ValueError('Jumlah komponen berbeda dari total. Periksa harga, ongkir, pajak dan biaya wajib lain.')
    destination = rows.get('tujuan')
    if destination and not re.fullmatch(r'[A-Za-z][A-Za-z -]{0,50}',destination):
        raise ValueError('Gunakan nama kota tujuan saja, tanpa alamat atau data pribadi.')
    return dict(currency='IDR', destination=destination, quantity=1 if 'jumlah' in rows else None,
                item=price, shipping=values['ongkir'], additional_tax=values['pajak tambahan'],
                other_required=values['biaya wajib lain'], quoted_total=values['total'], missing=missing)


def destination(rules):
    rows = [r for r in rules if r.get('active') and r['field']=='destination']
    if len(rows)==1:
        r = rows[0]
        if r['origin']=='stated' and r['subject']=='buyer' and isinstance(r['value'],str):
            return ' '.join(r['value'].split())
    return None


def assess(offer, rules, report):
    """Preserve missing components even when the supplied total looks plausible."""
    from .comparison import _ask_basis
    quote = report.get('quote')
    selected = destination(rules)
    basis = _ask_basis(offer, {offer['offer_id']:rules})
    if not quote:
        reason = 'Minta rincian total untuk satu unit, termasuk ongkir, pajak dan biaya wajib lain.'
    elif not basis:
        reason = 'Periksa harga tanpa syarat, SKU dan stok di toko untuk satu unit ini.'
    elif not selected:
        reason = 'Sebutkan kota tujuan, misalnya “Kirim ke Bandung”.'
    elif report['day_wib'] != basis['day']:
        reason = 'Minta rincian biaya pada tanggal pengamatan penawaran yang sama (WIB).'
    elif quote['missing']:
        reason = 'Minta rincian yang belum ada untuk '+selected+' ('+', '.join(quote['missing'])+').'
    elif ' '.join(quote['destination'].split()).casefold() != selected.casefold():
        reason = 'Periksa kembali rincian pengiriman ke '+selected+'.'
    else:
        return dict(basis='REPORTED_DELIVERED', currency='IDR', total=quote['quoted_total'],
                    destination=selected, day_wib=report['day_wib'], reason=None)
    return dict(basis='UNKNOWN', total=None, reason=reason)
