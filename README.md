# Buying useful capability

Which laptop delivers the most useful work for the money, and should this particular unit advance to inspection? This local reviewer keeps the two questions separate. It combines nine unchanged public source files from a frozen PoC-1 candidate with a new, synthetic comparison under Kukuh Pujo Basuki's product direction.

## Try the comparison

Run from the repository root with Python 3.10 or later. In-memory mode uses only the standard library.

```sh
python3 -B -m examples.reviewer_exercise --serve
```

Open [the comparison](http://127.0.0.1:8765/compare). The example has two used units of the same variant and a new reference. **Change A's repair estimate from 100000 to 600000 and press Enter.** A's delivered quote stays Rp7,500,000. B now yields more tested output per rupiah. Its two price screens disagree, so the unit review abstains. No purchase is authorized.

Download editable inputs, change a synthetic observation and open the file again. Try a different goal or leave a required charge blank. [Comparison guide and signed replay](examples/buying/README.md) · [Scoped RAM exercise](http://127.0.0.1:8765/) · [RAM guide](examples/README.md). Stop the server with Ctrl+C.

## What the evidence supports

| Question | Review path |
|---|---|
| Which actual unit fits, costs least or does most within budget? | [Evidence checks](examples/buying/evidence.py) and [goal selection](examples/buying/decisions.py) |
| What happens at equivalent cost or equivalent measured output? | [Exact comparisons and price boundaries](checks/test_value.py) |
| Does the buyer's wording justify changing this offer? | [Source guards](rd1/) and [adapter tests](tests/test_reviewer_exercise.py) |
| What did the buyer actually review and download? | [Receipt checks](checks/test_receipts.py) and [cold browser replay](checks/browser_review.py) |
| Which parts are original? | [Owner intent and lineage](PROVENANCE.md) and [evidence boundaries](EVIDENCE_BOUNDARIES.md) |

## Verify locally

```sh
sha256sum -c SHA256SUMS
sha256sum -c EVIDENCE_BOUNDARIES.sha256
sha256sum -c examples/SHA256SUMS
sha256sum -c examples/buying/SHA256SUMS
python3 -B -m unittest discover -s tests -v
python3 -B -m unittest discover -s checks -v
```

On macOS use `shasum -a 256 -c`. Signing tests require `cryptography>=40`. With Playwright, Chromium and that library available, run both browser checks. Set `CHROMIUM` to an existing browser path if necessary.

```sh
python3 -B -m examples.browser_check
python3 -B -m checks.browser_review
```

All inputs are fictional. The comparison exercises local evidence rules, conditional screens and revision replay. It supplies no verified market data, seller verification, provider, authenticated native host, private test oracle or transaction capability. The original full application remains separate.

[Portfolio showcase](https://github.com/kpb-research/showcase) · [Engineering provenance](PROVENANCE.md)

Source is available for inspection. No additional redistribution license is granted here.
