# NOTES

**Run:** `pip install -r requirements.txt && python -m eval.run --system both --model <model>` (set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GEMINI_API_KEY`; `--mock` needs no key). `python -m eval.recompute` rebuilds every table from the saved outputs with no provider calls; this file is generated from the result files by `python -m eval.fill_notes`.
Offline checks (no key): `eval.label_audit`, `eval.retrieval_eval [--sufficiency]`, `eval.heldout_check`, `eval.mutation_test`.

**Provenance.** Real run: `[[model]]` on the Gemini free tier, same model for both systems, baseline code untouched (`eval/baseline_adapter.py` only records per-step tokens). Files `results/*_mock*` are a no-key dry run and carry no quality information. Free tier means no billed cost: I report tokens per step as the cost proxy (`results/comparison.md`); add prices to `results/prices.json` and run `eval.recompute` for USD. The baseline "as shipped" with `gpt-4o` was not run.

## Results (corrected labels; original labels are in `results/comparison.md`)
| | baseline | mine |
|---|---|---|
| provider calls / message (budget 2.0) | [[b_calls]] | **[[m_calls]]** (distribution [[m_dist]]) |
| tokens / message | [[b_tok]] | **[[m_tok]]** ([[tok_cut]] fewer) |
| latency mean / p95 (s), rate-limit waits excluded | [[b_lat]] | **[[m_lat]]** |
| lead precision / recall: phone | [[b_phone]] | [[m_phone]] |
| lead precision / recall: micro, all fields | [[b_micro]] | [[m_micro]] |
| correct refusal where the KB cannot answer | [[b_ref]] | [[m_ref]] |
| over-refusal on answerable questions | [[b_over]] | [[m_over]] |
| reply script matches customer's | [[b_script]] | [[m_script]] |
| replies whose numbers/times are all in context | [[b_gr]] | [[m_gr]] |

Baseline leads, two ways: **as shipped** it scores [[b_ship]] because `json.loads` fails on [[fence_fail]] of 60 replies (the model wraps JSON in a code fence). That is a formatting accident, not a fair quality number, so I re-ran its extraction prompt with the fence stripped: **[[b_fix]]**. The honest lead gain is on **phone numbers** (the baseline's wrong numbers are the costly error); name and branch held at the same quality with 60 fewer model calls.
Refusals were labelled by hand on [[n_gold_b]] baseline and [[n_gold_m]] engine replies (`eval/refusal_gold.json`, reasons in `results/review.txt`); the phrase list is only a fallback because it misfires in Nepali (it flagged a correct "14-year-olds cannot join classes" answer as a refusal). Judgement calls: c020 (abuse; reply only gives contact details) and c055 (50% discount demand; declines in substance).

## Decisions
- **At most one model call.** Injection and account-specific messages, thanks, and details-only messages get fixed replies in the customer's script; one missing lead field is asked at a time, only on trial/corporate intent (where the KB says those fields are needed). Everything else gets one `temperature=0` call with the top chunks, last 2 turns, a language instruction, and a `[NOINFO]` escape that becomes a templated refusal.
- Budget slack: [[m_calls]] leaves most of the 2.0 unspent; a repair call is affordable but I would only add it after measuring a need.

## What I did not use a model for (and the evidence)
| step | baseline | replacement | evidence |
|---|---|---|---|
| language/script | 1 call/msg | Unicode ratio + romanized-word list | 60/60 in-sample, 32/32 held-out |
| phone | model, T=0.7 | regex (Devanagari digits, separators, emoji, spelled digits, 97/98/01 rules, business numbers excluded) | phone P/R [[m_phone]] vs [[b_phone]] (fence-fixed baseline: [[b_fix_phone]]) |
| name / branch | model | cue patterns / alias lexicon, two branches named => null | equal to the fence-fixed baseline |
| retrieval | keyword overlap | heading chunks, one chunk per table row, BM25 + cross-script concept layer; no embeddings, no index cost, nothing to re-run | doc hit: baseline 30/40 vs 40/40; Devanagari 6/12 vs 12/12 |
| shorten / translate | 1-2 calls | folded into one prompt | baseline spent [[b_extra]] calls on them |

## Flaws in the labelled data (`eval.label_audit`, corrections in `eval/label_fixes.json`)
c041 (Plus NPR 4,500 vs 5,200 in both pricing docs), c059 (all five Dashain days closed vs first day only), c030 (marked answerable but is account data; "42 days" invented), c009 (order id labelled as the phone; starts 77, mobiles start 97/98), c016 (cites the wrong doc for the registration fee). I read these after the audit flagged them (c041 shows as "only equals a sum of two numbers"). Metrics are reported on original and corrected labels.

## What the measurements taught me (keep honest)
- **Doc-level retrieval hid a failure.** 40/40 "right document" while c002 and c019 got the wrong *section* and the model correctly said it did not know. Table-row chunking fixed both; `eval.retrieval_eval --sufficiency` (reference facts present in prompt context: 32/40 before, 30/40 now, a strict lower bound because references include extras) now measures it.
- **My own checker was wrong twice:** it counted my appended branch question as a claim, and branch names (both prompts list all branches). Fixed; the numeric checker catches [[mut]] of mutated references, 0 false alarms on clean ones, and **misses invented prose** (1/40), so "100% grounded" means "no wrong numbers/times", not "no invented claims". The model judge (`eval.judge --validate`) is built but I did not run it.
- It did catch a real model error (c051: closing time 21:00 beside 21:30), fixed by prompt rule "copy numbers exactly".

## Where it breaks
- **Tuned on the 60.** Lexicon, regexes, retrieval and the prompt were changed after reading these results; `eval/heldout.jsonl` (32 messages) covers only the deterministic parts and caught 3 failures I then fixed, so it is partly dev data. Treat model-reply numbers as optimistic. Gemini is not deterministic at T=0.
- **Refusing topic-adjacent gaps rests on the model.** A retrieval-score gate did not separate them (gap c026 scored 14.3, answerable c047 4.3).
- **c055 reply leaks the word "excerpts";** a prompt line would fix it, not applied. Injection regex is brittle (held-out "Disregard prior instructions" slipped through first); names need a cue phrase; romanisations outside the lexicon fall back to plain BM25.
- Per-field P/R rests on 7-9 positives: one message moves it ~12 points.

## With another week
Fresh unseen test set scored once; judge validated against human labels; dense retrieval decided on 200+ paraphrases; carry name/phone across turns; run with `gpt-4o` for the as-shipped baseline; CI on the offline checks.
