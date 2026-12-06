"""Runs the UNMODIFIED baseline.py pipeline, but records tokens in/out per step (baseline only keeps a sum)."""
from __future__ import annotations
import os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import baseline
from engine.llm import CallRecord, approx_tokens

STEP_MARKERS = [("data extraction", "extract"), ("What language", "detect_language"), ("Translate the reply", "translate"),
                ("Rewrite the reply", "shorten"), ("customer support assistant", "reply")]


def _step(prompt):
    for m, s in STEP_MARKERS:
        if m in prompt:
            return s
    return "other"


class RecProvider(baseline.Provider):
    def __init__(self, mock=False):
        super().__init__(mock=mock)
        self.rec: list[CallRecord] = []

    def complete(self, prompt, usage, temperature=0.7):
        t0 = time.perf_counter()
        step = _step(prompt)
        if self.mock:
            text = baseline._mock_reply(prompt); tin, tout = approx_tokens(prompt), 40
        elif self.name == "openai":
            r = self._client.chat.completions.create(model=self.model, temperature=temperature,
                                                     messages=[{"role": "user", "content": prompt}])
            text = (r.choices[0].message.content or "").strip(); tin, tout = r.usage.prompt_tokens, r.usage.completion_tokens
        else:
            r = self._client.messages.create(model=self.model, max_tokens=1024, temperature=temperature,
                                             messages=[{"role": "user", "content": prompt}])
            text = "".join(b.text for b in r.content if b.type == "text").strip()
            tin, tout = r.usage.input_tokens, r.usage.output_tokens
        usage.add(tin + tout)
        self.rec.append(CallRecord(step, self.model, tin, tout, time.perf_counter() - t0))
        return text


class BaselineSystem:
    name = "baseline"

    def __init__(self, mock=False, model=None, provider=None):
        if provider:
            os.environ["PROVIDER"] = provider
        if model and not mock:
            os.environ[f"{(provider or os.environ.get('PROVIDER') or 'openai').upper()}_MODEL"] = model
        self.p = RecProvider(mock=mock)
        self.kb = baseline.load_kb()
        self.model = self.p.model

    def handle(self, message, history):
        self.p.rec = []
        conv = baseline.Conversation(history=list(history))
        t0 = time.perf_counter()
        out = baseline.handle_message(self.p, self.kb, conv, message)
        ctx = [c.split("\n", 1)[1] if "\n" in c else c for c in baseline.retrieve(message, self.kb)]
        return {"reply": out["reply"], "lead_fields": out["lead_fields"], "retrieved": [{"doc": "", "heading": "", "text": t} for t in ctx],
                "route": "baseline", "refused": None, "detected_mode": out["detected_language"],
                "steps": [vars(c) for c in self.p.rec], "latency_s": time.perf_counter() - t0}
