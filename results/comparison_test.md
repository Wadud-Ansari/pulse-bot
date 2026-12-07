# Eval comparison

- **baseline**: model `gemini-3.5-flash-lite`
- **mine**: model `gemini-3.5-flash-lite`

## Cost and latency
| metric | baseline | mine |
|---|---|---|
| provider calls / message (budget <= 2.0) | 3.6 | 1.0 |
| calls distribution | {3: 2, 4: 3} | {1: 5} |
| latency mean (s) | 4.109 | 0.896 |
| latency p95 (s) | 5.345 | 1.066 |
| tokens / message | 1605.6 | 930.4 |
| tokens total | 8028 | 4652 |
| cost USD / message | n/a | n/a |
| cost USD total | n/a | n/a |

## Quality (original labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 100.0 |
| correct refusal (KB cannot answer) | 0/0 | 0/0 |
| over-refusal on answerable | 0/5 | 1/5 |
| refused when no question asked | 0/0 | 0/0 |
| script match | 5/5 | 5/5 |
| replies with all facts grounded % | 80.0 | 50.0 |
| fact-level support % | 91.3 | 62.5 |

## Quality (audited labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 100.0 |
| correct refusal (KB cannot answer) | 0/0 | 0/0 |
| over-refusal on answerable | 0/5 | 1/5 |
| refused when no question asked | 0/0 | 0/0 |
| script match | 5/5 | 5/5 |
| replies with all facts grounded % | 80.0 | 50.0 |
| fact-level support % | 91.3 | 62.5 |

## Per-step cost (calls / tokens in / tokens out / USD)
**baseline**
- extract: 5 calls, 467 in, 127 out, usd=n/a
- reply: 5 calls, 5653 in, 676 out, usd=n/a
- detect_language: 5 calls, 212 in, 5 out, usd=n/a
- shorten: 3 calls, 646 in, 242 out, usd=n/a

**mine**
- reply: 5 calls, 4545 in, 107 out, usd=n/a
