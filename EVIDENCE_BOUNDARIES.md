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

## Limits

This is a **source review, not a full application release**. The `order_cost.parse` and destination functions are dependency-free; the original `assess` function also requires the larger application's comparison module and is not executable in this slice. Its end-to-end admission decision is not tested here. The compact projection is an output-shape control, not a general-purpose personal-data scrubber or proof of system-wide privacy. A platform-native app, provider, signed revision store and independent receiver are outside this public bundle.

No real buyer, seller, customer, broker, attachment, protected source corpus, hidden test oracle, credential or raw private repository history is included. Source is available for inspection; the original project remains separate.
