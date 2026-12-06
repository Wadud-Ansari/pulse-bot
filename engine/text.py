"""Deterministic text helpers: digit normalisation, script and language-mode detection."""
import re

DEVA_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_DEVA_LETTER = re.compile(r"[\u0904-\u0939\u093c-\u094d\u0950-\u0963]")
_LATIN_LETTER = re.compile(r"[A-Za-z]")


def ascii_digits(s: str) -> str:
    return s.translate(DEVA_DIGITS)


def script_counts(s: str) -> tuple[int, int]:
    return len(_DEVA_LETTER.findall(s)), len(_LATIN_LETTER.findall(s))


def dominant_script(s: str) -> str:
    d, l = script_counts(s)
    if d == 0 and l == 0:
        return "none"
    return "devanagari" if d > l else "latin"


# Strong romanized-Nepali markers. Words that are also common English
# (do, sat, one, to, no, me, a) are deliberately excluded.
ROMAN_NE = set("""
ma cha chha chhaina chaina chhan chan chu chhu ho hun ko ki ke kati kasto kaha kahan kun
kina kasari kahile parcha parchha pardaina milcha milchha milne milnna mildaina hunchha huncha
hudaina garna garne garnu gareko gar liyeko lina lini mero hamro tapai tapaiko timro
bata dekhi samma sanga lai le ra ani tara pani ni nai matrai jasto yo tyo yesko tyasma
bihana beluka rati diusho aaitabar sombar somabar mangalbar budhabar bihibar sukrabar sanibar
naam number nau aath chahanchu chahinchha chahincha chahiyo dinus bhannus bhanidinus sodhna
sodhnu bhane bhanera sunyeko thiyo thie rakhnu bhayo hola holaina garchau garchu garcha
khulcha khulchha khulne banda sakha jaane aaune aaucha aauchu tirna tiri tirnu kinna kinnu
alag sabai thorai dherai ek jana mahina din ghanta agadi pachi bhitra bahira
ahile bholi aaja hijo sir mam dai didi bhai bahini
""".split())

_TOKEN = re.compile(r"[A-Za-z']+")


def roman_ne_hits(s: str) -> int:
    return sum(1 for t in _TOKEN.findall(s.lower()) if t in ROMAN_NE)


def detect_mode(s: str) -> str:
    """en | ne_deva | ne_latin | mixed  (customer's writing mode)."""
    d, l = script_counts(s)
    if d and l and 0.15 < d / (d + l) < 0.85:
        return "mixed"
    if d:
        return "ne_deva" if d >= l else "mixed"
    hits = roman_ne_hits(s)
    n = len(_TOKEN.findall(s)) or 1
    if hits >= 2 or (hits >= 1 and hits / n >= 0.2):
        return "ne_latin"
    return "en"
