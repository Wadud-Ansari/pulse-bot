"""Validates the deterministic groundedness checker (no provider calls).
 - clean:   audited reference answers vs their cited docs should pass (false-alarm rate)
 - mutated: change one number / time / branch in the reference; the checker should flag it (detection rate)
 - prose:   append an invented sentence with NO number; the checker is expected to MISS it (documented blind spot)
python -m eval.mutation_test"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.metrics import load_labels
from eval.grounding import support

labels = load_labels(audited=True)
kb = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "kb").glob("*.md")}
clean = clean_fa = mut = mut_hit = prose = prose_hit = 0
for r in labels.values():
    ref, docs = r["reference_answer"], r["kb_doc_ids"]
    if not ref or not docs: continue
    ctx = "\n".join(kb[d] for d in docs)
    n, bad, _ = support(ref, ctx, allowed=r["message"])
    clean += 1; clean_fa += bool(bad)
    if bad: print("false alarm on clean reference", r["id"], bad)
    m = re.search(r"\d[\d,]*", ref)
    if m and n:
        wrong = str(int(m.group().replace(",", "")) + 7)
        mutated = ref[:m.start()] + wrong + ref[m.end():]
        mut += 1; mut_hit += bool(support(mutated, ctx)[1])
    prose += 1; prose_hit += bool(support(ref + " We also have a free creche and a swimming pool.", ctx)[1])
print(f"clean references flagged (false alarms): {clean_fa}/{clean}")
print(f"number mutations detected: {mut_hit}/{mut}")
print(f"invented number-free prose detected: {prose_hit}/{prose}   <- blind spot, needs the LLM judge")
