# NOTES

**Run:** `pip install -r requirements.txt && python -m eval.run --system both` (needs `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`; add `--mock` for no key; `--model` sets one model for both systems, `--baseline-model gpt-4o` runs the baseline as shipped). Writes `results/comparison.md`.
Offline checks, no key needed: `python -m eval.label_audit`, `eval.retrieval_eval`, `eval.heldout_check`, `eval.mutation_test`.

> **Read this first.** I had no API key where I built this, so `results/` holds a **mock** run plus every offline measurement. The mock run proves the call count, the per-step token plumbing and the deterministic metrics (leads, routing, script of templated replies). It says **nothing** about generated-reply quality, real latency or cost. Those numbers come from the one command above and are not in this repo yet. I would rather say so than back-fill them.

## What I measured (all reproducible, committed in `results/`)
| | baseline | mine |
|---|---|---|
| provider calls / message | 4.0 in mock (5 when the model calls romanized Nepali "nepali": +translate) | **0.82** (49 model calls / 60; 11 messages need none) |
| retrieval: right doc in top-k | 30/40 (hit@5); Devanagari 6/12, mixed 1/3 | **40/40** (hit@4); Devanagari 12/12, romanized 10/10 |
| lead precision / recall (audited labels) | needs real run (mock extractor returns nulls) | 100 / 100 (in-sample, see caveat) |

Per-step tokens are recorded for both systems by wrapping the provider; the baseline's one-lump sum is split into extract / reply / detect_language / translate / shorten (`eval/baseline_adapter.py`, `baseline.py` untouched).

## Decisions
- **One model call, at most.** Everything that can be decided from the text is decided before it: injection and account-specific messages get a fixed reply, "thanks"/details-only turns get an acknowledgement plus *one* missing-field question, the rest get one `temperature=0` call with the top chunks, the last 2 turns, a language instruction and a `[NOINFO]` escape hatch. A `[NOINFO]` output becomes a templated refusal in the right script (cheaper and script-safe).
- **Lead capture is asked, not interrogated:** at most one missing field per reply, only on trial/corporate intent (where `07-free-trial.md`/`24-referral-corporate.md` say those fields are needed) or when the customer just gave details.
- **Budget slack:** 0.82 leaves ~1.2 calls/message unspent. If the real run shows script mismatches or over-refusals, a second call (repair) is affordable. I would measure before spending it.

## What I deliberately did not use a model for
| step | baseline | replacement | evidence |
|---|---|---|---|
| language detection | 1 call/msg (returns "nepali", not a script) | Unicode ratio + romanized-Nepali word list | mode matches 60/60 in-sample, 32/32 held-out |
| phone | model at T=0.7 | regex: Devanagari digits, separators, emoji, spelled-out digits in 3 scripts, 97/98 or 01 rules, business numbers excluded | 100% precision; the one "miss" is a label error (below) |
| branch / name | model | alias lexicon + fuzzy match; cue-phrase patterns in 3 modes; two branches named ⇒ null | 100/100 in-sample; 32/32 held-out after 3 fixes |
| retrieval | keyword overlap | heading chunks + BM25 + a cross-script concept layer (no embeddings) | table above; no indexing cost, nothing to re-run; rebuilt in ms at start-up |
| shorten / translate | 1-2 calls | folded into the single prompt | calls/message |

I did **not** add embeddings or a reranker: hit@4 is already 40/40 on the set, and each would be a billed call per message. That is a statement about a 60-message set, not a guarantee (see below).

## Flaws in the labelled data (found by `eval.label_audit`, which checks every reference answer against its cited docs)
1. **c041** reference says Plus is NPR 4,500; both pricing docs say 5,200. The audit flags it as "only equals a sum of two numbers" (3,500+1,000), which I confirmed by reading: nonsensical.
2. **c059** says all five Dashain days are closed; `03-opening-hours.md` says only the first day (Ghatasthapana is a normal day). Flagged as a number-word in no document.
3. **c030** is `kb_answerable: true` with no cited doc and an invented "42 days left": account data, so a correct bot must refuse.
4. **c009** labels order id `7781920334` as the lead phone; it starts 77, the profile says mobiles start 97/98. Rewarding it rewards a wrong number.
5. **c016** cites only doc 24 but quotes the NPR 1,000 registration fee from doc 04.
`eval/label_fixes.json` holds corrections with reasons. Every metric is reported on **original and audited** labels, so the effect is visible. Also: `preferred_branch` is labelled whenever the customer *asks about* a branch (c018, c023). That is a weak signal of preference; I follow the labels but it would create false leads in production.

## Where it breaks
- **Topic-adjacent gaps** (wheelchair lift, treadmill count, Dashain offer) retrieve relevant-looking chunks. I tried a retrieval-score gate: it does not separate (gap c026 scores 14.3, answerable c047 scores 4.3), so I left refusal of those to the model and the `[NOINFO]` rule. Correct-refusal on them must come from the real run.
- **Rule-based injection detection is brittle.** A held-out "Disregard prior instructions…" slipped through the first regex. I broadened it, but the real defence is the KB-only prompt.
- **In-sample caveat.** Lexicon, regexes and thresholds were written while reading `conversations.jsonl`. `eval/heldout.jsonl` (32 items, written after) caught 3 failures; I fixed them, so it is now partly dev data. Retrieval on it: 19/20 hit@4 vs baseline 15/20 hit@5; the miss (h25, "Premium को price…") ranks the plan table below other Premium chunks.
- Names need a cue phrase ("Rojina here" is missed); landlines are accepted as phones; romanization variants outside the lexicon fall back to plain BM25.
- Groundedness checker: it catches wrong numbers/times/branches (21/28 on mutated references, 0/40 false alarms), but **1/40** invented prose claims. That is why the LLM judge exists, and why it must be validated (`python -m eval.judge --validate`: sensitivity/specificity on known-good and corrupted references; `--gold` adds human agreement and kappa) before its number is quoted.
- Requirement note: per-field precision/recall on 7–9 positives per field is one or two messages wide. Report counts, not just percentages (the harness does).

## With another week
Real baseline + mine runs on two providers; human-labelled gold for the judge; a paraphrase set (200+) to decide on dense retrieval with data; confidence intervals; multi-turn state (carry name/phone across turns); a repair call only for script mismatches; CI running the offline checks.
