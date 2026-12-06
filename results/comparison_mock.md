# Eval comparison

- **baseline**: model `mock`  (**MOCK RUN**: placeholder replies; LLM-dependent quality numbers are meaningless)
- **mine**: model `mock`  (**MOCK RUN**: placeholder replies; LLM-dependent quality numbers are meaningless)

## Cost and latency
| metric | baseline | mine |
|---|---|---|
| provider calls / message (budget <= 2.0) | 4.0 | 0.817 |
| calls distribution | {4: 60} | {0: 11, 1: 49} |
| latency mean (s) | 0.002 | 0.0 |
| latency p95 (s) | 0.002 | 0.0 |
| tokens / message | 1280.5 | 621.2 |
| tokens total | 76829 | 37272 |
| cost USD / message | n/a | n/a |
| cost USD total | n/a | n/a |

## Quality (original labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 87.5 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 96.6 |
| correct refusal (KB cannot answer) | 0/13 | 4/13 |
| over-refusal on answerable | 0/41 | 1/41 |
| refused when no question asked | 0/6 | 0/6 |
| script match | 40/60 | 49/60 |
| replies with all facts grounded % | n/a | 95.0 |
| fact-level support % | n/a | 90.3 |

## Quality (audited labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 100.0 |
| correct refusal (KB cannot answer) | 0/14 | 5/14 |
| over-refusal on answerable | 0/40 | 0/40 |
| refused when no question asked | 0/6 | 0/6 |
| script match | 40/60 | 49/60 |
| replies with all facts grounded % | n/a | 95.0 |
| fact-level support % | n/a | 90.3 |

## Per-step cost (calls / tokens in / tokens out / USD)
**baseline**
- extract: 60 calls, 4959 in, 2400 out, usd=n/a
- reply: 60 calls, 53786 in, 2400 out, usd=n/a
- detect_language: 60 calls, 2509 in, 2400 out, usd=n/a
- shorten: 35 calls, 3500 in, 1400 out, usd=n/a
- translate: 25 calls, 2475 in, 1000 out, usd=n/a

**mine**
- reply: 49 calls, 36243 in, 1029 out, usd=n/a
