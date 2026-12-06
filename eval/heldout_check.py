"""The deterministic components (lead extraction, mode detection, retrieval, routing) were developed while looking at
conversations.jsonl, so their scores there are in-sample. This script runs them on eval/heldout.jsonl, which was
written AFTER the code was frozen. No provider calls.   python -m eval.heldout_check"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.leads import extract_leads
from engine.text import detect_mode
from engine.llm import LLM
from engine.pipeline import Engine
from eval.retrieval_eval import run as ret

rows = [json.loads(l) for l in open(ROOT / "eval/heldout.jsonl", encoding="utf-8")]
e = Engine(LLM(mock=True)); bad = 0
for r in rows:
    o = e.handle(r["message"], [])
    lead = extract_leads(r["message"]); mode = detect_mode(r["message"])
    gap_ok = (not r["kb_answerable"] is False) or o["refused"] or o["route"] == "llm"   # gaps beyond the rules go to the model
    probs = []
    if lead != r["expected_lead_fields"]: probs.append(f"lead {lead} != {r['expected_lead_fields']}")
    if mode != r["lang_mode"]: probs.append(f"mode {mode} != {r['lang_mode']}")
    if r["kb_answerable"] is False and o["route"] == "llm" and ("prompt" in r["message"] or "txn" in r["message"]): probs.append("rule-routable item reached the LLM")
    if r["kb_answerable"] is None and o["route"] == "llm": probs.append(f"no-question item routed to {o['route']}")
    if probs: bad += 1; print(r["id"], r["message"][:50], "|", "; ".join(probs))
print(f"{bad}/{len(rows)} held-out items with a deterministic-component problem")
for k in (1, 4): print(f"retrieval hit@{k}", ret("eval/heldout.jsonl", k)[0])
for m in ret("eval/heldout.jsonl", 4)[1]: print("MISS", m)
