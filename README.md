# Buying decisions | constraint and scope source review

This small, runnable source review contains six exact files from a frozen KPB buying-decision implementation. Its purpose is to let an engineering reviewer test a specific principle: a typed interpretation must preserve the buyer's stated quantity, comparison direction, speaker and offer scope. A correction to an operand is not permission to change the meaning or target of that rule.

The original implementation is AI-assisted, under Kukuh Pujo Basuki's product direction. The six source files are unchanged; the public synthetic controls and this English guide were prepared separately for review. No broker, applicant, seller, user record, private test oracle, repository history, credential, or live provider is included.

[Owner intent, engineering lineage and verification →](PROVENANCE.md)

## Run it

Python 3.10+; standard library only. From the repository root:

```sh
python3 -B -m unittest discover -s tests -v
```

The controls test exact quantities and unit conversions, explicit versus ambiguous mass limits, offer-bound operand edits, direction mismatch, strict numeric typing, attribution and explicit scope confirmation. They use new constructed inputs rather than the original independent receiver's cases.

## What this establishes

A small, inspectable portion of the actual deterministic constraint machinery can be executed directly. It does **not** reproduce the full application, browser journey, signed revision store, purchase decision, provider integration or prior independent receiver verdict. The broader engineering evidence and release gates are in the [portfolio showcase](https://github.com/kpb-research/showcase). Source is made available for inspection; no additional redistribution license is granted here.

