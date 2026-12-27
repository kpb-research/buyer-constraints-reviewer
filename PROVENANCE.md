# How this source review was built

## Owner origin: before the engineering repository

Kukuh Pujo Basuki's buying question was not simply which product had the largest specification. It was which offer supplied useful capability for the money, under the buyer's actual requirements and evidence boundaries. Product fit, evidence quality, delivery cost, and permission to transact needed to remain separate.

The recovered owner-decision register locates an original correction dated 9 January 2026: qualitative criteria, optional learning and used-unit risk had distinct roles; missing depreciation or residual-value evidence was not to become an invented number. That is an early dated source locator, not a claim that the project began on that date. Earlier buying practice motivates the project; the original transaction records and private conversations are not published here.

As the implementation developed, the owner repeatedly corrected interpretations, specified what must survive an offer edit, and required the first downloaded artifact to match its approved revision. AI coding agents implemented and tested the resulting constraints, evidence binding and revision machinery.

## From origin to the latest engineering milestone

Dates in this table are from recovered dated source, private pull-request metadata and the public release record. Private review milestones are summarized; they are not additional public implementation or independently rerun results.

| Date | Decision or verified engineering milestone |
| --- | --- |
| 9 Jan 2026 | Earliest dated owner correction identified in the recovered steering register: preserve distinct qualitative, learning and used-risk concepts and distinguish unknown from zero. |
| 1–2 Dec | Imported frozen runnable candidate; synthetic case saved a revision and artifact was read back. Established Git handoff and review continuity. |
| 11 Dec | Bound buyer intent to source-checked offers and stable revisions. Missing or contradictory evidence cannot establish transaction permission. |
| 15–17 Dec | Clarify exact bounds, scope and click-time export. Correct evidence per unit and compare delivered costs rather than sticker price alone. Hard device weight must be measured as device weight, not shipping weight. |
| 19–21 Dec | Compare useful capability per unit of cost; preserve explicit buyer mode, source identity and historical replay. Distinguish observed Excel work from an unverified report; missing comparable measurement withdraws the comparison. Private plugin/service review remains separate from native acceptance. |
| 23 Dec | Resolve equal-value comparison and latest buyer criterion; preserve unrelated offers and avoid stale approval. Scope a proposed quantity edit to the active comparator and its selected offer. |
| 24–25 Dec | Independent synthetic local receiver observed a correction affecting just one offer, stale protection and first signed export after restart. Recovery during an instrument interruption required a replacement signer, so uninterrupted original-store continuity is not established. The frozen candidate and its two final private review increments are preserved. |
| 26 Dec | Six unchanged source files were initially extracted into a public source review. Three public PRs then documented owner steering, added an executable stateless browser exercise, and exposed three more unchanged source files covering buyer policy, cost parsing and compact review. Integrated CI passed 28 test methods, checksums and desktop/mobile Chromium controls. |

The actual full implementation, private code review stack, test oracles and original Git history remain separate. This repository presents inspectable components and a new synthetic exercise rather than a claim that the original complete application has been released.

## Trace from owner decisions to reviewable behavior

| Owner requirement | Inspectable code or reviewer evidence |
| --- | --- |
| Exact quantities, rather than implicit rounding or boolean/number coercion | `rd1/amounts.py`, `rd1/typed.py`. Exact amount and typed-value mismatch controls. |
| Only a device measurement satisfies a hard device-weight limit | `rd1/device_weight.py`. Exact mass, approximate mass, shipping and direct buyer bound controls. |
| Change a quantity without silently changing the rule, comparator or target | `rd1/ram.py`, `rd1/amounts.py`. Scope-preserving edit, comparator mismatch and numeric mismatch controls. |
| Distinguish seller statements and uncertain language from buyer intent | `rd1/utterance.py`, `rd1/buyer_policy.py`. Attribution and explicit scope controls. |
| Do not treat an unreported charge as zero; do not accept an unsupported total | `rd1/order_cost.py`. Original parsing and assessment with a [new synthetic bridge](rd1/comparison.py). The original full dependency remains private. |
| Keep the approved revision distinct from its compact display | `rd1/chat_view.py`. Projection preserves the revision digest without mutating the original record. |
| Let an unfamiliar reviewer produce a new scoped correction | [Executable exercise](examples/README.md), with original source guards invoked by the separate reviewer adapter. |

Nine implementation files match the original frozen candidate byte-for-byte. Public tests and the stateless reviewer interface are newly authored for this edition and do not reproduce the private receiver oracle. The released-byte manifests and separate source-boundary guide distinguish original source from new reviewer glue.

## Local comparison candidate

The [comparison](examples/buying/README.md) extends the scope of the published [whole-request correction](https://github.com/kpb-research/buyer-constraints-reviewer/pull/4). It implements a new public comparison, price checks, local signing and editable inputs on fictional records. The two economic indices, hard evidence boundaries, unit-specific repair and independent price questions follow the buying purpose. The registered synthetic protocols, sample amounts, safeguards, interaction design and local receipt format are implementation choices for this review. These local additions carry no release or private-application acceptance claim.

## Public release evidence

- [PR 1: Trace buyer intent to tested constraint machinery](https://github.com/kpb-research/buyer-constraints-reviewer/pull/1)
- [PR 2: Make scoped buyer corrections executable](https://github.com/kpb-research/buyer-constraints-reviewer/pull/2)
- [PR 3: Expose cost, buyer intent and compact-review source boundaries](https://github.com/kpb-research/buyer-constraints-reviewer/pull/3)
- [Integrated CI: 28 tests and desktop/mobile Chromium checks](https://github.com/kpb-research/buyer-constraints-reviewer/actions/runs/51866495351)

From a clean clone, run the verification commands in [README.md](README.md). The original integrated application, authenticated native host, market acceptance and human acceptance remain outside this published scope. The public exercise establishes bounded behavior, not general product acceptance.

Follow the [portfolio showcase](https://github.com/kpb-research/showcase) for the wider work.
