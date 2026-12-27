# Executable reviewer exercise: a correction must stay scoped

This small browser exercise puts the already published source guards behind an editable, local Python interface. It demonstrates the critical distinction between **what a buyer said**, **what a typed interpretation proposes**, and **which offer that proposal is permitted to change**.

For actual cost, useful output, exact-unit evidence and saved reviews, open the [new comparison](buying/README.md) at `/compare` on the same server. The instructions below cover the original two-row exercise at `/`.

## Try it

Python 3.10+ and a browser. No packages, API key, account, or network service.

From the repository root:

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

Select B as both the offer and target. Enter “I need RAM at least 26 GB”, quote “RAM at least 26 GB”, and type 26. Only B's threshold changes and B no longer fits. Now append “. Cancel that.” to the buyer words. Submit again. Both minima must stay at 8 GB.

The adapter accepts one direct request for a whole-number minimum in GB. An unnamed request uses the selected offer. You can name it once, as in “For offer B only, I need RAM at least 26 GB.” Select A in both fields without changing those words and the edit must be held. Quote the complete limit verbatim, including the comparison and unit. For “Raise the minimum RAM to 16 GB for this offer.” quote “minimum RAM to 16 GB”. Questions, quoted speech, multiple instructions and unsupported wording require clarification.

You can also use the CLI without a browser:

```sh
python3 -B -m examples.reviewer_exercise
python3 -B -m unittest discover -s tests -v
sha256sum -c SHA256SUMS
sha256sum -c examples/SHA256SUMS
```

On macOS use `shasum -a 256 -c` in place of `sha256sum -c`.

## Verification and scope

The standard-library tests include requests to the actual HTTP handler. With Playwright and Chromium available, run `python3 -B -m examples.browser_check` to check desktop and mobile viewports, including keyboard withdrawal. To use an existing system Chromium, set `CHROMIUM` to its executable path.

The RAM route is a newly written, stateless adapter to the published attribution, comparator, quantity, equality and slot guards. It tests one explicit minimum at a time. The comparison route reuses the same admission rule against the current brief and provides its own optional synthetic receipt store. Neither route calls a model or establishes human acceptance.
