# Eval comparison

- **baseline**: model `gemini-3.5-flash-lite`
- **mine**: model `gemini-3.5-flash-lite`

## Cost and latency
| metric | baseline | mine |
|---|---|---|
| provider calls / message (budget <= 2.0) | 4.3 | 0.817 |
| calls distribution | {3: 4, 4: 34, 5: 22} | {0: 11, 1: 49} |
| latency mean (s) | 5.119 | 1.07 |
| latency p95 (s) | 7.729 | 1.699 |
| tokens / message | 1709.0 | 658.4 |
| tokens total | 102543 | 39502 |
| cost USD / message | n/a | n/a |
| cost USD total | n/a | n/a |

## Quality (original labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 87.5 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 96.6 |
| correct refusal (KB cannot answer) | 4/13 | 11/13 |
| over-refusal on answerable | 1/41 | 1/41 |
| refused when no question asked | 0/6 | 0/6 |
| script match | 44/60 | 60/60 |
| replies with all facts grounded % | 93.8 | 100.0 |
| fact-level support % | 97.8 | 100.0 |

## Quality (audited labels)
| metric | baseline | mine |
|---|---|---|
| lead name precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead phone precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead preferred_branch precision / recall | None / 0.0 | 100.0 / 100.0 |
| lead micro precision / recall | None / 0.0 | 100.0 / 100.0 |
| correct refusal (KB cannot answer) | 4/14 | 12/14 |
| over-refusal on answerable | 1/40 | 0/40 |
| refused when no question asked | 0/6 | 0/6 |
| script match | 44/60 | 60/60 |
| replies with all facts grounded % | 93.8 | 100.0 |
| fact-level support % | 97.8 | 100.0 |

## Per-step cost (calls / tokens in / tokens out / USD)
**baseline**
- extract: 60 calls, 5660 in, 1485 out, usd=n/a
- reply: 60 calls, 64813 in, 7441 out, usd=n/a
- detect_language: 60 calls, 2545 in, 100 out, usd=n/a
- shorten: 38 calls, 6876 in, 2954 out, usd=n/a
- translate: 40 calls, 5652 in, 5017 out, usd=n/a

**mine**
- reply: 49 calls, 37761 in, 1741 out, usd=n/a
