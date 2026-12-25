# Buying decisions | executable source review

An AI-assisted buying-decision implementation under Kukuh Pujo Basuki's product direction. This public reviewer edition exposes **nine unchanged source files from a frozen candidate**, together with newly constructed controls and a small executable reviewer interface.

The central idea is simple: a correction to the buyer's words must change only the intended offer and quantity, without quietly changing the comparison, inventing evidence, or reviving a stale decision.

## Try the reviewer

Python 3.10+; standard library only. From the repository root:

```sh
python3 -B -m examples.reviewer_exercise --serve
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Select a correct or contradictory proposal, then try your own input. The interface calls the original source guards; it is a new, stateless reviewer adapter, not the original application. [Exercise guide](examples/README.md).

## Engineering proof

| Focus | Reproducible evidence |
|---|---|
| Buyer intent, quantities and offer scope | [Original source and tests](rd1/) |
| Why the implementation changed | [Owner intent and engineering lineage](PROVENANCE.md) |
| Editable reviewer exercise | [PR #2](https://github.com/kpb-research/buyer-constraints-reviewer/pull/2) and [Chromium CI](https://github.com/kpb-research/buyer-constraints-reviewer/actions/runs/51866001873) |
| Evidence boundaries: unknown fees and compact revision output | [Source review guide](EVIDENCE_BOUNDARIES.md) and [PR #3](https://github.com/kpb-research/buyer-constraints-reviewer/pull/3) |

```sh
python3 -B -m unittest discover -s tests -v
sha256sum -c SHA256SUMS
sha256sum -c examples/SHA256SUMS
sha256sum -c EVIDENCE_BOUNDARIES.sha256
```

On macOS, use `shasum -a 256 -c` instead of `sha256sum -c`. All 28 combined test methods passed before integrating the three public PRs. The prior executable reviewer branch also passed desktop and mobile Chromium checks.

## Scope

The public tests are newly authored and synthetic. No broker, applicant, seller, user record, private test oracle, credential, or live provider is included. The nine source files remain byte-identical to their frozen candidate. The review is deliberately bounded to the published machinery; it is not the complete original browser application, signed revision store, full source-grounding engine, purchase decision, provider integration, or human/native acceptance. The unreleased integrated dependency of `order_cost.assess` is documented in the evidence-boundary guide.

[Portfolio showcase](https://github.com/kpb-research/showcase) · [Engineering provenance](PROVENANCE.md) · [Reviewer exercise](examples/README.md)

Source is available for inspection; no additional redistribution license is granted here.
