# Executable reviewer exercise: a correction must stay scoped

This small browser exercise puts the already published source guards behind an editable, local Python interface. It demonstrates the critical distinction between **what a buyer said**, **what a typed interpretation proposes**, and **which offer that proposal is permitted to change**.

## Try it

Python 3.10+ and a browser. No packages, API key, account, or network service.

From the repository root on this draft branch:

```sh
python3 -B -m examples.reviewer_exercise --serve
```

Open **http://127.0.0.1:8765**. Press Ctrl+C in the terminal to stop. The server binds only to loopback. Every evaluation starts from the same two fictional offers.

| Case | Expected |
|---|---|
| Minimum RAM changed from 8 to 20 GB for offer A | A (12 GB) no longer fits; B (24 GB) remains unchanged |
| Seller states the same requirement | HOLD, neither offer changes |
| Proposal flips the comparison | HOLD, neither offer changes |
| Proposal targets a different offer | HOLD, neither offer changes |
| Typed amount contradicts the buyer's words | HOLD, neither offer changes |

Try a new input: select B as both the offer and target, enter “I need RAM at least 26 GB”, quote “RAM at least 26 GB”, and type 26. Only B's threshold changes and B no longer fits. You can also use the CLI without a browser:

```sh
python3 -B -m examples.reviewer_exercise
python3 -B -m unittest discover -s tests -v
sha256sum -c SHA256SUMS
sha256sum -c examples/SHA256SUMS
```

On macOS use `shasum -a 256 -c` in place of `sha256sum -c`.

## Verification and scope

The original six source files and 12 public controls are byte-identical to the initial public commit. Five additional test methods exercise the demo, including nine negative variants, a new B-only correction, the actual HTTP response, and rejection of invalid request structure. All 17 test methods passed on Python 3.12 in a cloud environment. The original manifest also passed. The separate cloud browser environment could not connect to the loopback server. A Chromium desktop/mobile smoke check is provided in `examples/browser_check.py`; see the pull request checks for its actual run status. The optional browser test uses Playwright, not a runtime dependency.

This is **a newly written reviewer adapter**, not the original PoC browser application. It uses the actual published source modules for attribution, comparator and quantity validation, typed equality and rule-slot identity. It is deterministic, intentionally limited to explicitly typed RAM constraints, does not call a model, and does not implement saved revisions, signed approval, purchase recommendations or general language understanding. The complete application's scoped receiver result remains separate.
