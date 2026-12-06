"""Find label problems mechanically (no provider calls).

Checks:
 1. lead labels vs the business-profile phone rules and the deterministic extractor,
 2. reference answers vs the KB docs they cite: every number/time/branch in the reference must be in
    those docs (this is what flags the wrong prices / durations),
 3. kb_answerable=true items that cite no KB doc.
Run: python -m eval.label_audit
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.leads import extract_leads, _canon_phone
from eval.grounding import support

def main():
    kb = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "kb").glob("*.md")}
    allkb = "\n".join(kb.values())
    rows = [json.loads(l) for l in open(ROOT / "conversations.jsonl", encoding="utf-8")]
    n = 0
    for r in rows:
        probs = []
        ph = r["expected_lead_fields"]["phone"]
        if ph and not _canon_phone(ph):
            probs.append(f"label phone {ph} is not a valid Nepali mobile/landline")
        got = extract_leads(r["message"])
        for k, v in r["expected_lead_fields"].items():
            if got[k] != v and not (k == "phone" and ph and not _canon_phone(ph)):
                probs.append(f"extractor disagrees on {k}: {got[k]!r} vs label {v!r}")
        if r["kb_answerable"] and not r["kb_doc_ids"]:
            probs.append("kb_answerable=true but cites no KB doc")
        if r["reference_answer"] and r["kb_doc_ids"]:
            ctx = "\n".join(kb[d] for d in r["kb_doc_ids"])
            _, bad, derived = support(r["reference_answer"], ctx, allowed=r["message"])
            if derived:
                probs.append(f"REVIEW: only supported as a sum of two numbers in the cited docs: {derived}")
            if bad:
                _, bad2, _ = support(r["reference_answer"], allkb, allowed=r["message"])
                probs.append(f"reference not supported by cited docs: {bad}" + (f" (not in ANY doc: {bad2})" if bad2 else ""))
        if probs:
            n += 1; print(r["id"], "|", r["message"][:60]); [print("   -", p) for p in probs]
    print(f"\n{n} items with problems")

if __name__ == "__main__":
    main()
