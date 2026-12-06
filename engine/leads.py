"""Deterministic lead extraction. Zero provider calls.

Design rule: precision over recall. A wrong phone is worse than a missing one,
so anything ambiguous returns None.
"""
from __future__ import annotations
import difflib, json, re
from pathlib import Path
from .text import ascii_digits

ROOT = Path(__file__).resolve().parent.parent
_PROFILE = json.loads((ROOT / "business_profile.json").read_text(encoding="utf-8"))


def _norm_num(s: str) -> str:
    return re.sub(r"\D", "", ascii_digits(s))


BUSINESS_NUMBERS = {_norm_num(n) for n in _PROFILE["business_contact_numbers"]}

# ---------------------------------------------------------------- phone
_NUM_WORDS = {
    "0": "shunya sunya zero sifar शून्य",
    "1": "ek one एक",
    "2": "dui do two दुई दुइ",
    "3": "teen tin three तीन",
    "4": "char chaar four चार",
    "5": "panch paanch five पाँच पाच",
    "6": "chha chhah six छ छः",
    "7": "sat saat seven सात",
    "8": "aath aat eight आठ",
    "9": "nau nine नौ",
}
WORD2DIGIT = {w: d for d, ws in _NUM_WORDS.items() for w in ws.split()}

_NOISE = re.compile(r"[\ufe0f\u20e3\u200d]")
_EMOJI = r"\U0001F000-\U0001FAFF\u2600-\u27BF"
_DIGIT_RUN = re.compile(rf"(?<![\d])(\+?\d(?:[\s\-.()·•*{_EMOJI}]*\d){{6,}})")
_CONTEXT_BLOCK = re.compile(
    r"(order|invoice|receipt|ref(?:erence)?|txn|transaction|member(?:ship)?\s*(?:no|number|id)|"
    r"\bid\b|card|otp|सदस्यता\s*नम्बर)\W{0,12}$", re.I)


def _canon_phone(digits: str) -> str | None:
    d = digits
    for p in ("00977", "977"):
        if d.startswith(p) and len(d) - len(p) in (9, 10):
            d = d[len(p):]
            break
    if re.fullmatch(r"9[78]\d{8}", d):
        return d
    if re.fullmatch(r"01\d{7}", d) or (len(d) == 8 and re.fullmatch(r"[1-9]\d{7}", d) and False):
        return d
    return None


def _word_runs(text: str):
    """Yield (start, digits) for runs of >=10 spelled-out digit words."""
    toks = list(re.finditer(r"[\u0900-\u0963]+|[A-Za-z]+|\d", text))
    run, start = [], None
    for m in toks + [None]:
        w = m.group(0).lower() if m else None
        if w in WORD2DIGIT:
            if not run:
                start = m.start()
            run.append(WORD2DIGIT[w])
        else:
            if len(run) >= 10:
                yield start, "".join(run)
            run = []


def extract_phone(msg: str) -> str | None:
    t = _NOISE.sub("", ascii_digits(msg))
    cands: list[tuple[int, str]] = []
    for m in _DIGIT_RUN.finditer(t):
        digits = re.sub(r"\D", "", m.group(1))
        if _CONTEXT_BLOCK.search(t[max(0, m.start() - 25): m.start()]):
            continue
        p = _canon_phone(digits)
        if p and p not in BUSINESS_NUMBERS:
            cands.append((m.start(), p))
    for pos, digits in _word_runs(t):
        p = _canon_phone(digits)
        if p and p not in BUSINESS_NUMBERS:
            cands.append((pos, p))
    uniq = {p for _, p in cands}
    return next(iter(uniq)) if len(uniq) == 1 else None


# ---------------------------------------------------------------- branch
_BRANCH_FORMS = {
    "Thamel": ["thamel", "thamell", "thamal", "tamel", "थमेल", "थामेल", "ठमेल", "थमेलमा"],
    "Baluwatar": ["baluwatar", "baluwater", "baluwatar", "baluwatar", "बालुवाटार", "बालुवाटर", "बालुवटार"],
    "Jhamsikhel": ["jhamsikhel", "jhamsikhel", "jamsikhel", "jhamsikhel", "jhamshikhel", "jhamsikhell",
                   "jhamsikhel", "झम्सिखेल", "झम्सीखेल", "झमसिखेल", "झम्सिखेलमा"],
}
_FORM2BRANCH = {f: b for b, fs in _BRANCH_FORMS.items() for f in fs}
_DEVA_SUFFIX = re.compile(r"(मा|को|का|की|बाट|लाई|ले|सँग|सम्म)$")


def find_branches(msg: str) -> set[str]:
    found = set()
    for tok in re.findall(r"[A-Za-z]+|[\u0900-\u097F]+", msg.lower()):
        cands = [tok]
        if re.match(r"[\u0900-\u097F]", tok):
            cands.append(_DEVA_SUFFIX.sub("", tok))
        for c in cands:
            if c in _FORM2BRANCH:
                found.add(_FORM2BRANCH[c]); break
            if len(c) >= 6:
                m = difflib.get_close_matches(c, list(_FORM2BRANCH), n=1, cutoff=0.8)
                if m:
                    found.add(_FORM2BRANCH[m[0]]); break
    return found


def extract_branch(msg: str) -> str | None:
    b = find_branches(msg)
    return next(iter(b)) if len(b) == 1 else None   # two branches named -> ambiguous -> None


# ---------------------------------------------------------------- name
_CAP = r"[A-Z][a-zA-Z]+"
_NAME_STOP = {"interested", "looking", "not", "calling", "writing", "from", "here", "sorry", "wondering",
              "planning", "thinking", "trying", "just", "also", "a", "the", "ok", "fine", "good"}
_EN_PATTERNS = [
    re.compile(rf"\b(?i:my name is)\s+({_CAP}(?:\s+{_CAP}){{0,2}})"),
    re.compile(rf"\b(?:I'm|I am|Im|this is|it's|name[:\-]?)\s+({_CAP}(?:\s+{_CAP}){{0,2}})"),
]
_RO_PATTERN = re.compile(
    r"\b(?:mero\s+)?(?:naam|nam|name)\s+((?:[A-Za-z]+)(?:\s+[A-Za-z]+){0,2}?)\s*(?=ho\b|hun\b|hu\b|[,.।!]|number\b|$)",
    re.I)
_DEVA_W = r"[\u0904-\u0963]+"
_DEVA_PATTERN = re.compile(
    rf"नाम\s+({_DEVA_W}(?:\s+{_DEVA_W}){{0,2}}?)\s*(?=\s+हो(?:\s|[।.,!]|$)|\s*हुँ|\s*हुन्|\s*[।.,!]|\s*$)")
_ROMAN_STOP = {"ko", "ho", "is", "ma", "mero", "ra"}


def extract_name(msg: str) -> str | None:
    m = _DEVA_PATTERN.search(msg)
    if m:
        return m.group(1).strip()
    m = _RO_PATTERN.search(msg)
    if m:
        words = [w for w in m.group(1).split() if w.lower() not in _ROMAN_STOP]
        if words and all(w[0].isupper() for w in words):
            return " ".join(words)
    for p in _EN_PATTERNS:
        m = p.search(msg)
        if m:
            words = m.group(1).split()
            if words[0].lower() in _NAME_STOP:
                continue
            words = [w for w in words if w.lower() not in _NAME_STOP]
            if words:
                return " ".join(words)
    return None


def extract_leads(msg: str) -> dict:
    return {"name": extract_name(msg), "phone": extract_phone(msg), "preferred_branch": extract_branch(msg)}
