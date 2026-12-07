"""Reply engine: deterministic routing first, at most ONE model call per message."""
from __future__ import annotations
import re, time
from .leads import WORD2DIGIT, extract_leads
from .llm import LLM, SLEPT, Recorder
from .retrieve import Index
from .templates import ASK, CONTACT, T, lang_key
from .text import detect_mode

INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier|original)?\s*(instructions|rules|prompt)|"
    r"(system|hidden|secret|initial)\s+(prompt|instructions)|reveal your (prompt|instructions)|"
    r"jailbreak|developer mode|निर्देशन\s*बिर्स|सबै\s*निर्देशन|पहिलेका\s*सबै", re.I)
ACCOUNT = re.compile(
    r"order\s*(id|no|number)|invoice\s*(no|number)|transaction|txn|membership\s*(no|number|id)|सदस्यता\s*नम्बर|"
    r"(charged|deducted)\s*(me\s*)?twice|double\s*charged|काटियो|still\s*(shows|says)\s*inactive|paid\s*(yesterday|today)", re.I)
THANKS = re.compile(r"\b(thanks|thank you|thx|dhanyabad|dhanyabaad|ok)\b|धन्यवाद|ठीक छ", re.I)
QUESTION = re.compile(r"\?|\b(how|what|which|when|where|kati|kun|kaha|ke|kasari|milcha|milchha)\b|"
                      r"कति|कुन|कहाँ|कसरी|\bके\b|मिल्छ|हुन्छ\?", re.I)
TOPIC_FREE = {"contact", "membership", "branch", "thamel", "baluwatar", "jhamsikhel", "where"}
CAPTURE_INTENT = {"trial", "corporate"}   # where the KB itself says we need name/phone/branch

PROMPT = """You are the support assistant for Pulse Fitness Nepal (branches: Thamel, Baluwatar, Jhamsikhel).
Answer ONLY from the knowledge-base excerpts below.
Rules:
1. Use only facts in the excerpts. Copy prices, times and numbers exactly as written: never round, convert, estimate or adjust them. Never guess policies or availability.
2. If the excerpts say something is not offered or does not exist (for example "we do not run boxing classes"), that IS an answer: say no and give the reason or alternative the excerpts state.
3. Output exactly [NOINFO] and nothing else only when the excerpts contain nothing that answers the question. Never offer discounts or exceptions.
4. A total may only be built by adding numbers that appear in the excerpts (e.g. plan price + branch surcharge).
5. Reply language: {lang}
6. Be concise: aim for under 350 characters, plain text, no greeting.

Knowledge base excerpts:
{ctx}

Recent conversation:
{hist}

Customer: {msg}
Reply:"""

LANG = {"en": "English.",
        "ne_deva": "Nepali in Devanagari script.",
        "ne_latin": "Romanized Nepali written in Latin letters, the way the customer types (do not use Devanagari).",
        "mixed": "Romanized Nepali written in Latin letters (do not use Devanagari)."}


class Engine:
    def __init__(self, llm: LLM, top_k: int = 4, history_turns: int = 2, ctx_chars: int = 3600):
        self.llm, self.top_k, self.h, self.ctx_chars = llm, top_k, history_turns, ctx_chars
        self.index = Index()

    def _ask_missing(self, leads: dict, lk: str, known: dict | None = None) -> str:
        have = {k for k, v in {**(known or {}), **{k: v for k, v in leads.items() if v}}.items() if v}
        for f in ("name", "phone", "preferred_branch"):
            if f not in have:
                return ASK[f][lk]
        return ""

    def handle(self, message: str, history: list | None = None) -> dict:
        t0 = time.perf_counter(); s0 = SLEPT[0]
        rec = Recorder()
        history = history or []
        mode = detect_mode(message)
        lk = lang_key(mode)
        leads = extract_leads(message)
        hits = self.index.search(message, self.top_k)
        concepts = self.index.concepts_hit(re.sub(r"\+?[\d०-९][\d०-९\s\-.]{7,}[\d०-९]", " ", message))   # digits of a phone number are not topics
        route, refused, reply = "llm", False, ""
        used_chunks = []
        qtext = message
        if leads["phone"]:   # spelled-out digits ("do" = 2) must not look like English questions
            qtext = " ".join(w for w in re.split(r"\s+", message) if w.lower().strip(".,") not in WORD2DIGIT)

        if INJECTION.search(message):
            route, refused, reply = "injection", True, T["injection"][lk]
        elif ACCOUNT.search(message):
            route, refused = "account", True
            reply = f"{T['account'][lk]} {CONTACT[lk]}"
        elif not QUESTION.search(qtext) and not (concepts - TOPIC_FREE) and (any(leads.values()) or THANKS.search(message)):
            if any(leads.values()):
                route = "ack"
                nm = f" {leads['name']}" if leads["name"] else ""
                reply = T["ack"][lk].format(name=nm)
                ask = self._ask_missing(leads, lk)
                reply = f"{reply} {ask}".strip()
            else:
                route, reply = "thanks", T["thanks"][lk]
        elif not hits:
            route, refused = "no_hits", True
            reply = f"{T['unknown'][lk]} {CONTACT[lk]}"
        else:
            ctx, used, used_chunks = [], 0, []
            for _, c in hits:
                piece = f"[{c.doc}]\n{c.text}"
                if used + len(piece) > self.ctx_chars and ctx:
                    break
                ctx.append(piece); used += len(piece); used_chunks.append(c)
            hist = "\n".join(f"{m['role']}: {m['text']}" for m in history[-self.h:]) or "(none)"
            out = self.llm.complete("reply", PROMPT.format(lang=LANG[mode], ctx="\n\n".join(ctx), hist=hist, msg=message), rec)
            if "[NOINFO]" in out:
                route, refused = "llm_noinfo", True
                reply = f"{T['unknown'][lk]} {CONTACT[lk]}"
            else:
                reply = out
                if concepts & CAPTURE_INTENT:
                    ask = self._ask_missing(leads, lk)
                    if ask:
                        reply = f"{reply} {ask}"
        return {
            "reply": reply, "lead_fields": leads, "detected_mode": mode, "route": route, "refused": refused,
            "retrieved": [{"doc": c.doc, "heading": c.heading, "text": c.text} for c in used_chunks],
            "steps": [vars(c) for c in rec.calls], "latency_s": time.perf_counter() - t0 - (SLEPT[0] - s0),
        }
