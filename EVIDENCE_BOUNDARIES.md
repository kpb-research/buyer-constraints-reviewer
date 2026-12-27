# Evidence boundaries: cost, buyer intent and conversation projection

The earliest public source slice shows quantities and offer scope. The next three exact implementation files show a complementary design problem: **use only what the buyer actually stated, preserve unknown costs, and return a compact view tied to the stored revision**.

These files are byte-identical to the same frozen private candidate, `80356307`. They were selected for public inspection rather than repackaging the private application or its review corpus.

| Original file | Capability inspected | New synthetic control |
|---|---|---|
| `rd1/buyer_policy.py` | Bind an explicitly stated purchase budget or policy to its own words | Rp3.25m is admitted; seller-attributed or conflicting amounts are not |
| `rd1/order_cost.py` | Parse the components of a one-unit delivered quote | A missing mandatory cost stays unknown even when a total is printed; wrong totals or quantities are rejected |
| `rd1/chat_view.py` | Create a compact conversation response with its saved revision identity | Retain case/revision/digest and selected result fields; omit raw attached documents and original buyer turns |

## Reproduce

```sh
python3 -B -m unittest discover -s tests -v
sha256sum -c EVIDENCE_BOUNDARIES.sha256
```

23 test methods passed in the cloud on Python 3.12 (the existing 12, plus 11 new test methods). The new inputs are fictional. The three original blobs are unchanged, and the original six-file source slice remains unchanged.

## Public comparison extension

The original public extraction omitted the larger comparison module imported by `order_cost.assess`. That omission prevented the call on the extracted slice. The original implementation and private evidence store remain separate.

The new [public bridge](rd1/comparison.py) only supplies an asking-price basis for a marked synthetic, one-item IDR record. The [input reader](examples/buying/evidence.py) checks the selected unit, exact variant, unconditional listing, stock, seller, source, dates, amount, destination and currency. It runs the unchanged parser and assessor. For nullable inputs it omits unknown charge lines first. The frozen parser tracks key presence, so callers passing a present null directly to the parser cannot rely on the missing list alone. Use the comparison path for the complete checks. Whole-dollar USD controls use explicit separate arithmetic.

The [synthetic tests](checks/test_value.py) cover both absent and null charges, explicit zeros, inconsistent totals and crossed identities. Download and replay checks are in [the browser suite](checks/browser_review.py). Public signatures bind this local edition's synthetic cases. They do not reproduce private signer history or verify a merchant. The conversation projection remains a bounded shape check. It gives no general privacy guarantee.

No real buyer or seller data, attachments, private records, hidden oracle, signing secrets or private repository history are included.
