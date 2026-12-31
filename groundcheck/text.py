"""Text handling shared by the checker, the labelling tools and the benchmark."""
from __future__ import annotations

import re

# Models emit typographic characters (narrow no-break spaces, curly quotes, non-breaking
# hyphens). Left alone, "50\u202f%" and "50%" would look like different values.
_CHARS = {0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2010: "-", 0x2011: "-",
          0x2012: "-", 0x2013: "-", 0x2212: "-", 0x2014: " - ", 0x00A0: " ", 0x202F: " ",
          0x2009: " ", 0x200B: None, 0xFEFF: None}
_ABBREV = re.compile(r"\b(?:e\.g|i\.e|etc|vs|approx|no|mr|mrs|dr|st)\.$", re.I)
_BULLET = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)]|\(?[a-z]\))\s+")


def normalise(text: str) -> str:
    return text.translate(_CHARS).replace("\r", "")


def strip_markdown(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)          # links keep their words
    text = re.sub(r"(\*\*|__|`)", "", text)
    return re.sub(r"(?<!\w)[*_](?=\S)|(?<=\S)[*_](?!\w)", "", text)


# "4.2 The corrosion rate ..." starts a clause; "costs 3.95 and" and "clause 2.2 or" do not.
_CLAUSE = re.compile(r"(?:(?<=[.;:)])\s+(?=\d{1,2}\.\d{1,2}\s+[A-Z])|(?<=[A-Z]{4})\s+(?=\d{1,2}\.\d{1,2}\s+[A-Z])|(?<=[;:])\s+(?=\([a-z]\)\s))")


def units(text: str) -> list[tuple[str, str]]:
    """Reference sentences, each with the heading, bold lead-in or table header it sits under."""
    out: list[tuple[str, str]] = []
    heading, block, header = "", [], ""

    def flush() -> None:
        nonlocal block
        body = "\n".join(block)
        lead = re.match(r"\s*(?:\*\*(.+?)\*\*|(?:[A-Z]|\d{1,2})\.\s+([A-Z][^.\n]{2,60})\.\s)", body)
        context = f"{heading} {next(g for g in lead.groups() if g)}" if lead else heading
        for s in sentences(body):
            out.extend((piece.strip(), context) for piece in _CLAUSE.split(s) if piece.strip())
        block = []

    for line in normalise(text).split("\n"):
        if line.startswith("#"):
            flush(); heading, header = strip_markdown(line.lstrip("# ")), ""
        elif line.lstrip().startswith("|"):
            flush()
            if re.fullmatch(r"[\s|:\-]+", line):
                continue
            cells = [strip_markdown(c.strip()) for c in line.strip().strip("|").split("|")]
            if not header:
                header = cells
                continue
            out.append(("; ".join(f"{h}: {c}" for h, c in zip(header, cells)), heading))
        elif not line.strip():
            flush(); header = ""
        else:
            header = ""
            block.append(line)
    flush()
    return out


def sentences(text: str) -> list[str]:
    """Split into sentences, bullets and table rows, in order."""
    out: list[str] = []
    in_code, para = False, ""

    def flush() -> None:
        nonlocal para
        start = 0
        for m in re.finditer(r"[.!?][\"')]*\s+(?=[\"'(]?[A-Z0-9])", para):
            piece = para[start:m.end()].strip()
            if _ABBREV.search(piece):
                continue
            out.append(piece)
            start = m.end()
        if para[start:].strip():
            out.append(para[start:].strip())
        para = ""

    for line in strip_markdown(normalise(text)).split("\n"):
        if line.strip().startswith("```"):
            flush(); in_code = not in_code
            continue
        if in_code:
            continue
        if not line.strip() or line.lstrip().startswith(("#", "|")) or _BULLET.match(line):
            flush()
        if line.lstrip().startswith("|"):
            if not re.fullmatch(r"[\s|:\-]+", line):
                out.append(line.strip())
            continue
        line = _BULLET.sub("", line.lstrip("#> ")).strip()
        para = f"{para} {line}".strip()
    flush()
    return [s for s in out if re.search(r"[A-Za-z]{2}", s)]
