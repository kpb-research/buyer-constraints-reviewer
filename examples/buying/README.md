# Comparing one new reference with two used units

Run the [local server](../../README.md) and open `/compare`. Use synthetic observations only. N is a buyer-selected reference, with no claim to market leadership. A and B may be the same variant but must identify different physical units and listings. The date and source IDs describe fictional records.

## A reproducible decision

The buyer needs at least 75 quality-checked encodes per hour on AC power, 16 GB RAM, 512 GB storage and 80% battery health. The all-in budget is Rp9,000,000. The reference can anchor a price comparison even though it exceeds this budget.

| Input or result | N | A initially | A after repair revision | B throughout |
|---|---:|---:|---:|---:|
| Tested jobs/h | 100 | 80 | 80 | 88 |
| Delivered IDR | 12,120,000 | 7,500,000 | 7,500,000 | 8,450,000 |
| Repair IDR | 0 | 100,000 | 600,000 | 0 |
| All-in IDR | 12,120,000 | 7,600,000 | 8,100,000 | 8,450,000 |
| IDR at N's output | 12,120,000 | 9,500,000 | 10,125,000 | 9,602,272.73 |
| Jobs/h at N's cost | 100 | 127.579 | 119.704 | 126.220 |

With tested output fixed, A ties B at 80 × 8,450,000 ÷ 88 rupiah all-in. The lead changes between repair estimates of Rp181,818 and Rp181,819. Try those two edits. At Rp600,000, A remains the cheapest fit and B delivers the most output within budget. B's sticker plus repair exceeds the lower quartile by Rp500,000. Its all-in cost exceeds the objective ceiling by Rp100,000. Its declared personal premium makes the personal ceiling pass, but the screens disagree. The next step is to check the prices and evidence before any in-person inspection.

## Change the question or evidence

- **Brief** selects the date, currency, destination, task note, test, minimums, budget currency, evidence age, preference driver, unit premiums, discount and stress. The typed fields govern. Free-text notes are context only. One hundred basis points equals one percent.
- **N, A, B** each hold an identity, listing, one-unit quote, test, inspection and preference record. Match the unit, variant, sources and applicable seller, listing, grade, date, destination and currency. Identity edits never relabel old reports. Use only city names. All costs use whole IDR or whole USD, with no currency conversion.
- **Market** edits dated asking prices for the exact variant and condition. Use independent listing, venue and seller IDs. Candidate listings and sellers, duplicate listing IDs, missing fields, stale or future observations and wrong currencies cannot qualify. Unmatched variants and grades stay out of that cohort. These are asking prices, with no claim of a sale.
- **RAM** tests one local correction against the current minimum. The selected offer, proposed target and whole active instruction must agree. Withheld or withdrawn edits retain both original minima. Every evaluation starts from the document's brief.
- **Download editable inputs** produces the complete [buyer-lab/1](sample.json) document. Edit it or use the visible fields. **Open JSON** recomputes from the inputs. Clear or omit a charge and keep the printed total to see why the amount cannot be admitted. Enter zero only for an expressly known zero. Blank observations are unknown. The schema, brief, identities, premium records and case structure are required. A file is limited to 192 KiB and 100 market rows.

## Interpreting the result

**Quant** picks the stated measured goal from units with a passing inspection, comparable output, all required costs and a known affordable total. Output per cost, least spend and most output are separate questions. Only tests using the selected protocol count. The two encoding protocols are separate observations. Timed jobs convert to 3,600 divided by seconds per job. The single-core and multi-core protocols cannot substitute for one another. A result described only as reported stays out. The test is one measure of utility.

For output Q and all-in cost C, cost at new output is C × Qnew / Q. Output at new cost is Q × Cnew / C. Relative value is (Q / Qnew) × (Cnew / C). These are linear indices. The physical machine keeps its actual speed and price. The receipt records exact ratios as strings. The page rounds for readability.

**Qualt** orders supported A, B and C tiers on the chosen criterion. A is highest. Missing evidence stays visible. Failed hard checks exclude a unit. A preference can be considered even when cost remains unknown, with no price approval. **Integrated** may use preference to resolve an exact tie on the chosen measured goal. A separate personal ceiling uses the explicit premium for that unit and currency. Preference never supplies missing facts, forgives a hard failure or changes the objective price. No weights, training, automatic depreciation or resale credits are inferred.

The public screens are independent, bounded implementations. They do not call a private engine.

| Screen | Basis and rule |
|---|---|
| D141 Quant | Compare tested output relative to N with sticker plus repair relative to N's sticker. Require at least 55% of N's output, parity in value, at least seven listings and seven sellers, and no invalid rows in the cohort. The peer window is capped at 30 days. Trim one low and one high price. Use linear quartiles on the remaining prices. At or below Q1 is conditionally eligible, through the median is negotiate, above the median is skip. |
| D142 objective | At least three comparable observations from at least two venues within the brief's age window. Compare delivered cost plus repair against the lowest of the budget, untrimmed median and the new sticker scaled to this output after the discount hurdle. Round the required reduction up to whole currency. |
| D142 personal | In Integrated mode only, add the explicit unit premium to the median and output-based ceilings. The budget stays fixed. A premium is willingness to pay, never savings. |

Known safety, ownership, authenticity, lock, function, seller-proof, protection or hard fit failures stop a unit. Missing evidence, high residual risk or at most 12 months of support require review. The latter threshold is a guard for this exercise. A depreciation review is required for a used unit. Numeric depreciation and residual value can stay unknown. A printed total cannot replace a missing charge. D141 can still describe asking-price value when the delivered quote is incomplete, while D142 and the combined review abstain.

For stress s, adverse output and price moves multiply a value ratio by ((1 − s) / (1 + s))². This is a scenario, with no estimated probability. It can withdraw a favorable D141 result. A fragile leading ratio is provisional even if both unit screens pass. In a disagreement, compare the two price bases independently. An INSPECT result only invites a human check. No result authorizes a purchase.

## Replay a reviewed file

The standard-library server keeps up to 64 unsigned revisions in memory. Restarting clears them. For persistence, use an empty private directory **outside** the checkout, on a local filesystem supporting hard links and Unix permissions. Use one writer. This mode requires `cryptography>=40`.

```sh
python3 -B -m examples.reviewer_exercise --serve --review-store "$HOME/.poc1-synthetic-reviews"
```

Save the revision URL, receipt, editable inputs and public verification key. Stop, restart with the same store and reopen the saved URL. The download addresses the requested revision, even after newer changes. Signed receipts open in the original store. To review a case in a different store, open the editable inputs. To verify the signed download offline from the repository root, supply the trusted public key separately.

```sh
python3 -B -m examples.buying.snapshots --key /path/to/verify.pub /path/to/receipt.json
```

The revision hashes canonical UTF-8 JSON containing the case, result and calculation-source digest. Verification recomputes the result with this edition. The Ed25519 signature identifies a local store. It cannot authenticate a seller or establish human approval. Pin the public key through a trusted channel. Keep the private signing key in the local store. A new key cannot continue the old signing identity.

[Browser replay](../../checks/browser_review.py) uses a disposable store, two server processes and fresh browser contexts. Pass `--out /path/to/new-directory` to retain only synthetic downloads, the verification key and screenshots.
