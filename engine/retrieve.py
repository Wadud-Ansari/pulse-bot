"""Heading-level chunking + BM25 with a cross-script concept layer. Zero provider calls.

The concept layer maps English / romanized-Nepali / Devanagari surface forms of the
same idea onto one token (C:sauna), so a romanized query can hit the English doc and
a Devanagari query can hit an English-only fact (the Nepali KB docs are partial
translations). The lexicon is small, hand-written and verified by eval/retrieval_eval.py.
"""
from __future__ import annotations
import math, re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from .text import ascii_digits

KB_DIR = Path(__file__).resolve().parent.parent / "kb"

CONCEPTS = {
 "sauna": "sauna सौना सउना",
 "parking": "parking पार्किङ पार्किंग gadi",
 "price": "price prices cost fee fees charge rate kati parcha parchha lagcha lagchha pay mulya शुल्क मूल्य कति पर्छ लाग्छ रु npr rs",
 "year": "year years yearly annual annually 12 बार्षिक वार्षिक barsa",
 "monthly": "monthly masik मासिक month mahina महिना महिनाको",
 "membership": "membership member plan plans sadasyata सदस्यता योजना join भर्ना bhana",
 "premium": "premium प्रिमियम", "plus": "plus प्लस", "basic": "basic बेसिक",
 "student": "student college id विद्यार्थी", "discount": "discount offer छुट chhut",
 "refund": "refund cancel cancellation रद्द फिर्ता firta paisa-farkaune",
 "freeze": "freeze pause स्थगित स्थगन",
 "trial": "trial nishulka निःशुल्क परीक्षण free",
 "hours": "open opens opening khulcha khulchha khulne closing close timing hours baje bajey khulcha खुल्छ खुल्ने बन्द समय बजे banda",
 "sunday": "sunday aaitabar aitabar आइतबार", "saturday": "saturday sanibar शनिबार",
 "weekday": "weekday weekdays sombar सोमबार",
 "thamel": "thamel थमेल थामेल", "baluwatar": "baluwatar बालुवाटार", "jhamsikhel": "jhamsikhel झम्सिखेल झम्सीखेल",
 "branch": "branch sakha शाखा शाखामा",
 "where": "kaha kahan kahaan कहाँ कहां where location locations address addresses branches ठेगाना",
 "payment": "payment pay tirna tira esewa khalti fonepay card cheque cash bank ime amex तिर्न भुक्तानी इसेवा खल्ती कार्ड नगद",
 "instalment": "instalment installment emi kista kistama किस्ता किस्तामा",
 "pt": "personal trainer training pt व्यक्तिगत प्रशिक्षण पर्सनल",
 "class": "class classes क्लास कक्षा",
 "yoga": "yoga योग", "spin": "spin cycling स्पिन", "zumba": "zumba जुम्बा", "hiit": "hiit एचआईआईटी",
 "boxing": "boxing mma crossfit pilates बक्सिङ एमएमए क्रसफिट पाइलेट्स",
 "online": "online recorded ghar बाट-घर", "women": "women ladies female mahila महिला महिलाका महिलाहरूका",
 "age": "age year years old umer son daughter छोरा छोरी वर्ष वर्षको उमेर kid child",
 "pregnant": "pregnant pregnancy गर्भवती", "injury": "injury knee physiotherapy physio rehab doctor medical",
 "protein": "protein supplement supplements प्रोटिन सप्लिमेन्ट", "pool": "pool swimming steam plunge tennis cricket",
 "transfer": "transfer हस्तान्तरण", "corporate": "corporate company staff employees कर्पोरेट कर्मचारी",
 "referral": "referral refer friend", "contact": "contact phone email whatsapp viber call सम्पर्क",
 "locker": "locker lockers shower towel gym-wear", "dashain": "dashain दशैं दशैंमा holiday",
 "pokhara": "pokhara chitwan biratnagar", "guest": "guest guests",
}
_TOK2C: dict[str, str] = {}
for c, forms in CONCEPTS.items():
    for f in forms.split():
        _TOK2C.setdefault(f.lower(), c)

_WORD = re.compile(r"[\u0900-\u097F]+|[A-Za-z]+|\d+")
_SUFFIX = re.compile(r"(हरूको|हरूका|हरू|मा|को|का|की|बाट|लाई|ले|सँग|सम्म|मै)$")
GENERIC = {"branch", "price", "membership", "monthly", "class", "hours", "payment"}  # appear everywhere: down-weighted
_STOP = set("is the a an of to in on at for and or do does you your i my me we it are can there any what which how "
            "ma cha chha ho ko ki ke ra ani pani yo tyo ?".split()) | set("हो छ छन् हुन्छ हुन्छन् र वा पनि यो त्यो के कुन को का की मलाई मन जान्न म तपाईं तपाईंको हामी".split())


def tokens(text: str) -> list[str]:
    out = []
    for t in _WORD.findall(ascii_digits(text).lower()):
        if t in _STOP:
            continue
        if t in _STOP:
            continue
        base = _SUFFIX.sub("", t) if re.match(r"[\u0900-\u097F]", t) else t
        out.append(t)
        if base and base != t:
            out.append(base)
        c = _TOK2C.get(t) or _TOK2C.get(base)
        if c:
            out.append("C:" + c)
    return out


@dataclass
class Chunk:
    doc: str
    heading: str
    text: str
    toks: Counter
    n: int


def _pieces(title: str, section: str):
    """Split one section. Prose stays one chunk; a markdown table becomes one chunk per ROW, each repeating the
    section heading and the table's header row, so 'Premium' matches the Premium row instead of a whole 7-row table."""
    lines = section.strip().splitlines()
    head = lines[0].lstrip("# ").strip()
    prose, out, i = [], [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            hdr, sep = lines[i], lines[i + 1]
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                out.append((head, f"# {title}\n## {head}\n{hdr}\n{sep}\n{lines[j]}"))
                j += 1
            i = j
        else:
            prose.append(lines[i]); i += 1
    text = "\n".join(prose).strip()
    if text and text != lines[0]:
        out.insert(0, (head, text if text.startswith("# ") else f"# {title}\n{text}"))
    return out


def build_chunks(max_chars: int = 1400) -> list[Chunk]:
    chunks = []
    for p in sorted(KB_DIR.glob("*.md")):
        raw = p.read_text(encoding="utf-8")
        title = raw.splitlines()[0].lstrip("# ").strip()
        for part in re.split(r"\n(?=## )", raw):
            if not part.strip():
                continue
            for head, text in _pieces(title, part):
                for i in range(0, len(text), max_chars):
                    piece = text[i:i + max_chars]
                    tk = Counter(tokens(piece + " " + title))
                    chunks.append(Chunk(p.name, head, piece, tk, sum(tk.values())))
    return chunks


class Index:
    def __init__(self, chunks=None, k1=1.4, b=0.6):
        self.chunks = chunks or build_chunks()
        self.k1, self.b = k1, b
        self.avg = sum(c.n for c in self.chunks) / len(self.chunks)
        df = Counter(t for c in self.chunks for t in c.toks)
        N = len(self.chunks)
        self.idf = {t: math.log(1 + (N - d + .5) / (d + .5)) for t, d in df.items()}
        for t in self.idf:  # concept tokens: specific ones count 2x, generic ones 0.4x
            if t.startswith("C:"):
                self.idf[t] *= 0.4 if t[2:] in GENERIC else 2.0

    def search(self, query: str, k: int = 4):
        q = set(tokens(query))
        res = []
        for c in self.chunks:
            s = 0.0
            for t in q:
                f = c.toks.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * c.n / self.avg))
            if s > 0:
                res.append((s, c))
        res.sort(key=lambda x: -x[0])
        return res[:k]

    def concepts_hit(self, query: str) -> set[str]:
        return {t[2:] for t in tokens(query) if t.startswith("C:")}
