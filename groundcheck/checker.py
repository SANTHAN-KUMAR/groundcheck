"""The deterministic checker.

For each claim in an answer:

  1. find the reference sentences that share its most distinctive words;
  2. compare what the two say: quantities, polarity, who or what it is about, conditions;
  3. return a verdict, the evidence, and the reason.

Every rule is about how language works (numbers, negation, exceptions). None mentions a
topic, a product or a document in the benchmark. When a claim cannot be matched it is
flagged, never approved: a false alarm costs a reader a glance, a false pass misleads a
customer.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import asdict, dataclass

from .text import normalise, sentences, units

SUPPORTED, PARTIAL, CONTRADICTED, UNSUPPORTED = "supported", "partial", "contradicted", "unsupported"

_STOP = set("""a an the and or of to in on at by for from with as is are was were be been being it its this that these
those there here you your yours we our us they their them he she his her i my me one can could will would shall should may
might must do does did has have had if then than so such any all each every some also just only not no nor never none
without however therefore additionally specifically because since while when where which who whom whose what how about into
over under up out per within after before until during between both either more most less least very too other another
same own yes please make sure note according document policy reference states stated mention mentions mentioned
specify specified says say example following but although though however yet still even whereas once again
now currently soon actually simply really indeed overall general generally typically usually normally basically essentially
able possible take takes taken taking go goes going come comes proceed let lets see refer based according given provided
provide provides include includes including contain contains certain various several many much few lot way ways thing
things case cases order means mean meaning ensure ensures ensuring sure whether instead rather otherwise else
youve youre youll weve theyre thats dont doesnt cant cannot wont isnt arent im ive please regarding related upon via per
explicitly clearly simply directly immediately additional additionally further furthermore moreover
policies documents references specifically specific described describes explains outlines indicates
summary thus details detail considered""".split())

_NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
_NUMBER_WORDS |= {"once": 1, "twice": 2, "half": .5, "third": 3, "dozen": 12}

_UNITS = {
    "minute": ("time", 1 / 1440), "hour": ("time", 1 / 24), "day": ("time", 1), "week": ("time", 7),
    "month": ("month", 1), "year": ("month", 12), "quarter": ("month", 3),
    "kg": ("mass", 1), "g": ("mass", .001), "gb": ("data", 1), "tb": ("data", 1000), "mb": ("data", .001),
    "%": ("percent", 1), "percent": ("percent", 1), "bar": ("pressure", 1),
    "$": ("$", 1), "£": ("£", 1), "€": ("€", 1),
    "am": ("clock", 1), "pm": ("clock", 1),
}
_QUANTITY = re.compile(
    r"(?<![\w.\-/])[$£€]?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|" + "|".join(_NUMBER_WORDS) +
    r")(?:st|nd|rd|th)?(?![\w]*[/\-_]\w*\d)(?!\.[\dxX])[\s\-]*(?:(?:business|working|calendar|consecutive|further|paid|full|unused|remaining)\s+)?"
    r"(minutes?|hours?|days?|weeks?|months?|years?|quarters?|kg|gb|tb|mb|g|%|percent|bar|am|pm)?(?![\w])", re.I)

_NEG = re.compile(r"\b(?:not|no|never|none|neither|nor|cannot|can't|don't|doesn't|won't|isn't|aren't|wasn't|didn't|"
                  r"without|unable|refused|prohibited|excluded|excludes|rejected|unauthenticated|ineligible|denied)\b", re.I)
_CONDITION = re.compile(r"\b(?:if|unless|provided|only|except|subject to|as long as|until|must be|but not)\b", re.I)
_ABSOLUTE = re.compile(r"\b(?:always|every|all|any|never|guaranteed?|must|exactly|without exception|will)\b", re.I)
_SOFT = re.compile(r"\b(?:may|might|normally|usually|typically|generally|should|can be|up to|try|intend|likely|"
                   r"case-by-case|on average|roughly)\b", re.I)
_SILENCE = re.compile(
    r"\b(?:does not|doesn't|do not|did not|not)\s+(?:\w+\s+){0,2}(?:mention|specif|state|say|address|indicate|clarif)\w*\b|"
    r"\bno\s+(?:\w+\s+){0,2}(?:mention|information|details?|timeline|provision|reference)\b|"
    r"\b(?:contains?|provides?|includes?)\s+no\b|\bcannot (?:be )?(?:determine|confirm)", re.I)

_OPPOSITES = [tuple(p.split("/")) for p in (
    "oldest/newest first/last before/after above/below continue/stop accept/reject include/exclude increase/decrease "
    "minimum/maximum always/never allowed/prohibited private/public early/late shorter/longer "
    "restart/resume optional/required older/newer most/least").split()]
_ONLY = re.compile(r"\b[Oo]nly (?:the |an? )?([\w' -]{3,40}?) (?:may|can|will|must|is|are|has|have)\b")
_MODAL = re.compile(r"\b(?:may|can|will|must|is|are|has|have)\b")
_CONTRAST = re.compile(r"^(.+?)\s+(?:can|may|will|must|is|are)\s+(.+?)\s+but not\s+(.+)$", re.I)
_BILLING = re.compile(r"\b(?:per|a|each|every)\s+(day|week|month|year)\b", re.I)
_DAY_TYPE = re.compile(r"\b(business|working|calendar)\s+days?\b", re.I)
_SCOPE = re.compile(r"\b(?:worldwide|unlimited|unconditionally|automatically|permanently|guaranteed)\b", re.I)
_MONTH = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b")
_APPLICATION = re.compile(r"\b(?:you (?:are |would |will |may |likely )*(?:eligible|entitled|qualify)|applies to you)\b", re.I)

# Different words for the same thing. Everyday English only; nothing taken from the test set.
_SYNONYMS = [
    "refund reimburse reimbursement repay moneyback", "buy purchase bought", "cost price pricing fee charge pay", "free complimentary",
    "send ship dispatch deliver delivery", "need require necessary", "allow permit accept let", "forbid prohibit",
    "keep retain retention store", "delete remove erase", "start begin began commence", "end finish expire",
    "cancel cancellation terminate", "damage broken break faulty", "replace replacement", "tell notify inform report",
    "staff employee worker", "customer client", "change modify alter amend", "get receive obtain", "ask request",
    "maximum most limit", "minimum least", "allowance entitlement", "holiday vacation leave", "photo photograph picture",
    "approve approval authorise authorize", "medical doctor", "extend extension", "above exceed over", "below under",
    "calculate compute", "contain include", "use used using usage",
    "annual yearly", "choose select opt", "lose lost", "sell sold", "pay paid payment",
    "receive received", "know known", "meet met", "qualify eligible eligibility",
    "require requirement", "cancel cancelled canceled", "expire expiry expiration",
]
_CANON = {}


def _stem(w: str) -> str:
    for suf, rep in (("ies", "y"), ("sses", "ss"), ("ations", "ate"), ("ation", "ate"), ("ings", ""), ("ing", ""),
                     ("ied", "y"), ("ed", ""), ("ly", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and not w.endswith("ss"):
            w = w[: -len(suf)] + rep
            break
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "ls":
        w = w[:-1]
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


for _group in _SYNONYMS:
    _words = _group.split()
    _root = _stem(_words[0])
    for _w in _words:
        _CANON.setdefault(_stem(_w), _CANON.get(_root, _root))


def terms(text: str) -> list[str]:
    """Content words, stemmed, with everyday synonyms folded together."""
    out = []
    text = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", normalise(text).lower())
    text = re.sub(r"\bbusiness(?=\s+days?\b)", "working", text)
    text = re.sub(r"\b(?:must|mandatory|obligatory)\b", "required", text)
    for w in re.findall(r"[a-z][a-z0-9_]*(?:[\-/.][a-z0-9_]+)*", re.sub(r"'s\b|'", "", text.replace("n't", " not"))):
        for part in re.split(r"[\-/]", w):
            if part and part not in _STOP and part not in _NUMBER_WORDS and part not in _UNITS and part.rstrip("s") not in _UNITS:
                s = _stem(part)
                out.append(_CANON.get(s, s))
    return out


@dataclass(frozen=True)
class Quantity:
    raw: str
    value: float
    kind: str        # what is being measured: time, month, percent, clock ... or "" for a bare number


# Clause numbers, issue numbers and versions name things; they do not measure them.
_LABEL_NUMBER = re.compile(r"(?:\b(?:clauses?|sections?|steps?|issues?|versions?|v|page|item|tier|chapter|appendix|articles?|"
                           r"figure|table|note|rule|question)\s*(?:\d+(?:\.\d+)*\s*(?:,|and|or|&)\s*)*|[#\u00a7]\s*)$", re.I)


def quantities(text: str) -> list[Quantity]:
    out = []
    text = re.sub(r"^\s*\d{1,2}\.\d{1,2}\s+(?=[A-Z])", "", normalise(text))      # a leading "4.2 " is a clause label
    for m in _QUANTITY.finditer(text):
        num, unit = m.group(1).lower(), (m.group(2) or "").lower()
        if not unit and _LABEL_NUMBER.search(text[max(0, m.start() - 40):m.start()]):
            continue
        if num in _NUMBER_WORDS and (num in ("one", "once", "third", "half") or not unit) and num not in ("twice",):
            if not unit:
                continue
        value = float(_NUMBER_WORDS[num]) if num in _NUMBER_WORDS else float(num.replace(",", ""))
        base = unit if unit in _UNITS else unit.rstrip("s")
        if m[0][0] in "$£€":
            base = m[0][0]
        kind, factor = _UNITS.get(base, ("", 1))
        if kind == "clock":
            value = value % 12 + (12 if base == "pm" else 0)
        out.append(Quantity(m.group(0).strip(), round(value * factor, 6), kind))
    return out


def _same(a: Quantity, b: Quantity) -> bool:
    if a.kind == b.kind or "" in (a.kind, b.kind) and a.kind not in ("clock",) and b.kind not in ("clock",):
        return math.isclose(a.value, b.value, rel_tol=1e-6)
    return False


@dataclass
class Verdict:
    claim: str
    verdict: str
    reason: str
    evidence: str = ""
    score: float = 0.0
    # Hard: the text says otherwise (a different number, a negation). Soft: the wording was not found.
    hard: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


class Checker:
    # Chosen on the development split only; see results/ for the sweep.
    SUPPORT, RELATED, NEGATION = 0.70, 0.34, 0.60

    CLEAR = 0.70        # how sure the NLI model must be to clear a soft flag

    def __init__(self, reference: str, nli=None) -> None:
        self.nli = nli
        pairs = units(reference)
        self.headings = [c for _, c in pairs]
        self.units = [u for u, _ in pairs]
        self.unit_terms = [set(terms(u)) for u in self.units]
        self.context = [set(terms(c)) for _, c in pairs]
        self.unit_quantities = [quantities(u) for u in self.units]
        n = len(self.units) or 1
        df = Counter(t for ts in self.unit_terms for t in ts)
        self.idf = {t: math.log(1 + n / c) for t, c in df.items()}
        self.unseen = math.log(1 + n)
        self.all_quantities = [q for qs in self.unit_quantities for q in qs]

    def weight(self, term: str) -> float:
        return self.idf.get(term, self.unseen)

    def rank(self, claim: str) -> list[tuple[float, int]]:
        """Reference sentences ordered by how much of the claim's weight they cover."""
        ts = set(terms(claim))
        total = sum(map(self.weight, ts)) or 1.0
        nums = quantities(claim)
        scored = []
        for i, ut in enumerate(self.unit_terms):
            # A heading match helps to place a sentence but is worth half a direct match.
            cover = (sum(self.weight(t) for t in ts & ut) + 0.5 * sum(self.weight(t) for t in (ts & self.context[i]) - ut)) / total
            if cover and nums:
                cover += 0.15 * sum(any(_same(q, u) for u in self.unit_quantities[i]) for q in nums) / len(nums)
            scored.append((cover, i))
        return sorted(scored, key=lambda x: (-x[0], x[1]))

    def _rank_claim(self, claim: str, question: str) -> list[tuple[float, int]]:
        ranked = self.rank(claim)
        if not question or not ranked or len(set(terms(claim))) >= 4:
            return ranked
        # The question can resolve a tie or supply context for an elliptical reply.
        context = self.rank(question)
        if not ranked[0][0]:
            return context
        scores = {i: score for score, i in context}
        return sorted(ranked, key=lambda pair: (-pair[0], -scores[pair[1]]))

    def check(self, claim: str, question: str = "") -> Verdict:
        """Rules first. If an NLI model is loaded, it may clear a soft flag, never a hard one."""
        v = self._rules(claim, question)
        if self.nli is None or v.verdict == SUPPORTED or v.hard:
            return v
        best, passage = self._entailment(claim, question)
        if best >= self.CLEAR:
            return Verdict(v.claim, SUPPORTED, f"Different wording, same meaning (NLI {best:.2f}).", passage, v.score)
        return v

    def _entailment(self, claim: str, question: str) -> tuple[float, str]:
        """The highest entailment score over the closest sentences, each tried alone and with its neighbours."""
        tops = [i for _, i in self._rank_claim(claim, question)[:5]]
        pairs = []
        for i in tops:
            c = self.headings[i]
            near = " ".join(self.units[j] for j in range(max(0, i - 1), min(len(self.units), i + 2)) if self.headings[j] == c)
            for text in dict.fromkeys((self.units[i], near)):
                pairs.append((f"{c}: {text}" if c else text, normalise(claim)))
        return max(((s[0], pair[0]) for s, pair in zip(self.nli(pairs), pairs)),
                   key=lambda item: item[0], default=(0.0, ""))

    def _rules(self, claim: str, question: str) -> Verdict:
        claim = normalise(claim)
        # An exact sentence, including punctuation and qualifiers, needs no inference.
        if claim in self.units:
            return Verdict(claim, SUPPORTED, "Exact reference sentence.", claim, 1.0)
        # "Yes, you can keep all 12 days" only means something next to its question.
        ranked = self._rank_claim(claim, question)
        if not ranked:
            return Verdict(claim, UNSUPPORTED, "The reference is empty.")
        best_cover, best = ranked[0]
        near = [i for s, i in ranked[:4] if s >= max(0.5 * best_cover, 0.12)]
        # Policies spread one rule over neighbouring sentences, so the one either side counts too.
        around = sorted({j for i in near[:2] for j in (i - 1, i, i + 1) if 0 <= j < len(self.units)} | set(near))
        ts = set(terms(claim))
        # Words repeated from the customer's question are context, not something the answer asserts.
        ts = (ts - set(terms(question))) | {t for t in ts if t in self.idf} or ts
        pool = set().union(*(self.unit_terms[i] | self.context[i] for i in around)) if near else set()
        total = sum(map(self.weight, ts)) or 1.0
        cover = sum(self.weight(t) for t in ts & pool) / total
        evidence = self.units[best] if best_cover > 0 else ""

        def out(v: str, why: str, hard: bool = False) -> Verdict:
            return Verdict(claim, v, why, evidence if v != UNSUPPORTED else "", round(cover, 3), hard or v == CONTRADICTED)

        silence = _SILENCE.search(claim)
        if silence:
            topic = set(terms(claim[silence.end():]))
            if silence.group().lower().endswith("mentioned"):
                topic |= set(terms(claim[:silence.start()]))
            if topic and "mention" in silence.group().lower():
                for _, i in ranked:
                    if topic <= self.unit_terms[i]:
                        evidence = self.units[i]
                        return out(CONTRADICTED, "The reference explicitly mentions this topic.")
            if topic and any(topic <= self.unit_terms[i] | self.context[i] for _, i in ranked):
                return out(PARTIAL, "The reference discusses a related topic.")
            evidence = ""
            return out(SUPPORTED, "No direct match found for the detail described as missing.")

        clash = self._quantity_clash(claim, question, ranked, around)
        if clash and cover >= self.RELATED:
            return out(*clash, hard=True)
        if clash:
            return out(UNSUPPORTED, "Nothing in the reference matches this. " + clash[1], hard=True)
        if cover >= self.RELATED:
            for i in near[:2]:
                if self._direct(ts, i) >= 0.4:
                    why = self._opposite(claim, i) or self._exclusive(claim, i)
                    if why:
                        evidence = self.units[i]
                        return out(CONTRADICTED, why)
            clash = self._polarity_clash(claim, ranked)
            if clash is not None:
                evidence = self.units[clash]
                return out(CONTRADICTED, "One of the two is a negative statement and the other is not.")
        if cover < self.RELATED:
            return out(UNSUPPORTED, "No sentence in the reference is about this.")
        # Matching the policy's topic doesn't establish a customer's eligibility.
        if _APPLICATION.search(claim) and not _CONDITION.search(claim) and not _APPLICATION.search(evidence):
            return out(PARTIAL, "The matching rule does not establish eligibility for this case.")
        for month in _MONTH.findall(claim):
            if month == "May" and not re.search(r"\d", claim):
                continue
            if not any(re.search(rf"\b{month}\b", self.units[i], re.I) for i in around):
                return out(PARTIAL, f'The matching text does not establish a date in {month}.', hard=True)
        # IDF can give a single new word more weight than several familiar ones.
        # Require a local anchor before giving credit for a paraphrase.
        extra = ts - pool
        anchored = ts & (self.unit_terms[best] | self.context[best])
        amount = any(_same(a, b) for a in quantities(claim) for b in self.unit_quantities[best])
        # An extra assertion can be short compared with the copied text before it.
        if extra:
            for part in re.split(r"\s+(?:and|but|plus|also|including)\s+", claim, flags=re.I)[1:]:
                added = set(terms(part))
                if added and added <= extra:
                    return out(PARTIAL, f'No support for the additional detail: "{part[:90]}".')
        if "=" not in claim and (len(anchored) >= 2 or (anchored and amount)):
            # Consecutive content words in the same order are stronger evidence
            # than isolated words gathered across neighbouring sentences.
            words = terms(claim)
            source = terms(self.units[best])
            phrases = set(zip(words, words[1:])) & set(zip(source, source[1:]))
            bonus = int(bool(phrases)) + int(amount)
            if len(extra) <= 1 or (amount and phrases and len(anchored) >= 3):
                matched = len(ts & pool) + bonus
                cover = max(cover, matched / (matched + len(extra)))
        if cover < self.SUPPORT:
            shown = [w for w in dict.fromkeys(re.findall(r"[a-z][\w'-]*", claim.lower())) if extra & set(terms(w))]
            return out(PARTIAL, "Related text found, but it does not mention: " + ", ".join(shown[:4]) + ".")
        overreach = self._overreach(claim, best)
        if overreach:
            return out(PARTIAL, overreach)
        return out(SUPPORTED, "The reference says this.")

    @staticmethod
    def _derivable(q: Quantity, known: list[Quantity]) -> bool:
        """One arithmetic step from two quantities in the matching text or the question."""
        for i, a in enumerate(known):
            for b in known[i + 1:]:
                if any(x.kind and q.kind and x.kind != q.kind for x in (a, b)):
                    continue
                results = []
                if a.kind == b.kind:
                    results.extend((a.value + b.value, abs(a.value - b.value)))
                if not a.kind or not b.kind:
                    results.append(a.value * b.value)
                for r in results:
                    if math.isclose(r, q.value, rel_tol=1e-6):
                        return True
        return False

    def _direct(self, ts: set[str], i: int) -> float:
        """Share of the claim's weight found in this sentence itself, ignoring its heading."""
        return sum(self.weight(t) for t in ts & self.unit_terms[i]) / (sum(map(self.weight, ts)) or 1.0)

    def _quantity_clash(self, claim: str, question: str, ranked: list, around: list[int]) -> tuple[str, str] | None:
        """A number has to come from the sentence it is about, not from anywhere nearby."""
        amounts = quantities(claim)
        if not amounts:
            return None
        asked = quantities(question)
        ts = set(terms(claim))
        best = ranked[0][1]
        floor = max(0.6 * self._direct(ts, best), 0.1)
        fits = [i for _, i in ranked if self._direct(ts, i) >= floor or i in around and self.context[i] & ts][:12]
        for q in amounts:
            if any(_same(q, k) for i in fits for k in self.unit_quantities[i]):
                continue
            # A repeated question value cannot justify itself, even via arithmetic.
            inputs = [k for k in asked if not _same(q, k)]
            if self._derivable(q, [k for i in fits[:3] for k in self.unit_quantities[i]] + inputs):
                continue
            # An amount like 36.05 matching a sum by chance is unlikely, so the whole reference may explain it.
            if q.value != int(q.value) and inputs and self._derivable(q, self.all_quantities + inputs):
                continue
            rivals = [k for i in [best, *fits] for k in self.unit_quantities[i] if k.kind == q.kind]
            if rivals:
                return CONTRADICTED, f'Says "{q.raw}"; the reference says "{rivals[0].raw}".'
            if any(_same(q, k) for i in around for k in self.unit_quantities[i]):
                continue
            return PARTIAL, f'"{q.raw}" does not appear in the matching text.'
        return None

    def _clause(self, claim_terms: set[str], unit: str) -> str:
        """The part of a reference sentence that the claim is about."""
        # In "X can do A but not B", both actions share the subject X.
        contrast = _CONTRAST.match(unit)
        if contrast:
            subject, first, second = contrast.groups()
            if claim_terms & (set(terms(second)) - set(terms(first))):
                return f"{subject} not {second}"
        parts = re.split(r"[;:]|,?\s+\b(?:but|although|however|unless|except|provided|whereas)\b", unit)
        return max(parts, key=lambda p: (len(claim_terms & set(terms(p))), -len(p)))

    def _polarity_clash(self, claim: str, ranked: list) -> int | None:
        """The sentence the claim negates, unless another sentence just as close agrees with the claim."""
        ts = set(terms(claim))
        if len(ts) < 2 or len(_NEG.findall(claim)) > 1:
            return None
        negative = bool(_NEG.search(re.sub(r"^\s*(?:yes|no)\s*[,.]\s*", "", claim, flags=re.I)))
        clash, agree = (0.0, None), 0.0
        for _, i in ranked[:6]:
            clause = self._clause(ts, self.units[i])
            ct = set(terms(clause))
            # Close in both directions: most of the claim is in the clause and most of the clause is in the claim.
            close = min(sum(map(self.weight, ts & ct)) / sum(map(self.weight, ts)), 1.4 * len(ts & ct) / max(1, len(ct)))
            if bool(_NEG.search(clause)) == negative:
                agree = max(agree, close)
            elif close > clash[0]:
                clash = (close, i)
        return clash[1] if clash[0] >= self.NEGATION and clash[0] > agree + 0.1 else None

    def _opposite(self, claim: str, i: int) -> str:
        c = set(re.findall(r"[a-z]+", claim.lower()))
        u = set(re.findall(r"[a-z]+", self._clause(set(terms(claim)), self.units[i]).lower()))
        for pair in _OPPOSITES:
            for x, y in (pair, pair[::-1]):
                if x in c and y in u and y not in c and x not in u:
                    return f'Says "{x}"; the reference says "{y}".'
        return ""

    def _exclusive(self, claim: str, i: int) -> str:
        m = _ONLY.search(self.units[i])
        if not m:
            return ""
        actor = set(terms(m.group(1)))
        action = set(terms(self.units[i][m.end():]))
        for part in re.split(r"\s+(?:but|although|yet)\s+", claim, flags=re.I):
            modal = _MODAL.search(part)
            if not modal or _NEG.search(part):
                continue
            subject = set(terms(part[:modal.start()]))
            if re.search(r"\b(?:if|provided|when|as long as|by)\b", part, re.I) and actor & set(terms(part)):
                continue
            if actor and not actor & subject and action & set(terms(part[modal.end():])):
                return f'The reference limits this to "{m.group(1).strip()}".'
        return ""

    def _overreach(self, claim: str, i: int) -> str:
        unit = self.units[i]
        for word in _SCOPE.findall(claim):
            if word.lower() not in unit.lower():
                return f'Adds a qualification absent from the matching sentence: "{word}".'
        if self.unit_quantities[i] and quantities(claim):
            days, original = _DAY_TYPE.search(claim), _DAY_TYPE.search(unit)
            if days and original and (days[1].lower() == "calendar") != (original[1].lower() == "calendar"):
                return "Calendar days and working days are different."
            if any(q.kind in {"$", "£", "€"} for q in self.unit_quantities[i]):
                rate, source = _BILLING.search(claim), _BILLING.search(unit)
                if rate and (not source or rate[1].lower() != source[1].lower()):
                    return "The billing period is different or missing from the reference."
        if _ABSOLUTE.search(claim) and _SOFT.search(unit) and not _SOFT.search(claim) and not _ABSOLUTE.search(unit):
            return "Stated as certain; the reference is softer."
        if _CONDITION.search(unit) and not _CONDITION.search(claim):
            m = _CONDITION.search(unit)
            head, tail = set(terms(unit[:m.start()])), set(terms(unit[m.start():]))
            said = set(terms(claim))
            # Only when the claim restates the rule itself and skips what limits it.
            if m[0].lower() == "but not":
                return ""
            if tail and len(tail & said) / len(tail) < 0.25 and head and len(head & said) / len(head) >= 0.6:
                return f'Leaves out a condition: "{unit[m.start():].strip()[:90]}".'
        return ""


def check_answer(reference: str, answer: str, question: str = "") -> list[Verdict]:
    """A verdict for every claim in the answer, in order."""
    checker = Checker(reference)
    return [checker.check(s, question) for s in sentences(answer)]
