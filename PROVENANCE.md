# How this source review was built

## Owner intent

Kukuh Pujo Basuki's buying question was not simply which product had the largest specification. It was which offer supplied useful capability for the money, under the buyer's actual requirements and evidence boundaries. Product fit, evidence quality, delivery cost, and permission to transact needed to remain separate.

The owner corrected interpretations, specified what must survive an offer edit, and required the first downloaded artifact to match its approved revision. AI coding agents implemented and tested the resulting constraints, evidence binding and revision machinery.

## Selected engineering lineage

| Checkpoint | Decision or engineering change |
| --- | --- |
| 2 Dec 2026 | Bind buyer evidence and replay to the selected offer and revision, rather than treating a reported fact as universal. |
| 15 Dec | Preserve clarified criteria, exact bounds and click-time exports with their original evidence. |
| 17 Dec | Enforce hard device weight in exact grams. Check the complete buyer statement so shipping weight cannot masquerade as device fit; approximate catalogue figures do not establish a measurement. |
| 23 Dec | Bind RAM responses to the active comparison direction. A proposed operand edit must not silently change the scope, comparator or meaning of the rule. Ambiguous choices remain unresolved. |
| 24 Dec | Independent synthetic local receiver observed a requirement change affecting just one offer, stale protection and first signed export after restart. Recovery during an instrument interruption required a replacement signer, so uninterrupted original-store continuity is not established. |
| 26 Dec | Extracted six original, unchanged source files into a new public review repository. Added twelve fresh, explicitly synthetic controls and independently reproduced the public clone. |

The earlier full browser implementation, private PRs, test oracles and original Git history remain separate. This public repository presents one inspectable implementation component, not a claim that the full earlier system has been released here.

## Trace from intent to code

| Intended property | Inspectable code | Public controls |
| --- | --- | --- |
| Exact quantities rather than implicit rounding or boolean/number coercion | `rd1/amounts.py`, `rd1/typed.py` | Exact amount and typed-value mismatch |
| Only a device measurement can satisfy a hard device-weight limit | `rd1/device_weight.py` | Exact mass, approximate mass, shipping and direct buyer bound |
| Change an operand without changing a rule, comparator or target | `rd1/ram.py`, `rd1/amounts.py` | Scope-preserving edit, comparator mismatch and numeric mismatch |
| Treat a seller's claim or uncertain statement differently from the buyer's choice | `rd1/utterance.py` | Buyer attribution and explicit scope confirmation |

The six implementation files match the original frozen source byte-for-byte. The separate public test file was written for this reviewer edition and does not reproduce the hidden receiver oracle. The committed `SHA256SUMS` lists the released bytes; the origin snapshot and source mapping are retained in private custody.

## Reproduce

```sh
git clone https://github.com/kpb-research/buyer-constraints-reviewer.git
cd buyer-constraints-reviewer
shasum -a 256 -c SHA256SUMS
python3 -B -m unittest discover -s tests -v
```

The initial source release was verified from a fresh public clone: eight manifest entries matched and twelve tests passed. No paid tools, network calls during the checks, private inputs or external dependencies were needed. These checks exercise the deterministic source slice. They do not establish end-to-end browser, signed-store, human, native or market acceptance.

Follow the [portfolio evidence and release gates](https://github.com/kpb-research/showcase) for the wider work.
