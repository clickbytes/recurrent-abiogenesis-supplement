"""The edition's findings as one JSON document, for the clickbytes index. Standard library only.

    python tools/findings.py              print the findings as JSON
    python tools/findings.py --out FILE   write them to FILE

The index (github.com/clickbytes/clickbytes) runs this command on a fresh clone and compiles its README from
what it prints. Nothing is written into the repository, so the findings cannot drift from the evidence
catalogue in research/. The shape is the index's contract, `clickbytes-findings/1`: a key is never removed or
renamed under that number.

What is reported. Each row of a claim card (research/CLM-*.md) is one claim: the claim, the evidence this
edition holds for it and the measurement still needed. A row that still names a needed measurement is `open`,
because the card itself says the verdict is not reached; a row that names none is `reported`. Novelty is
`unknown`: the catalogue records no search for prior reports. The open questions are the Q cards and the last
decision is the highest-numbered DEC card. Source cards are evidence for the rows, not claims of this edition.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"
SCHEMA = "clickbytes-findings/1"
REPOSITORY = "https://github.com/clickbytes/recurrent-abiogenesis-supplement"
STATEMENT_LIMIT = 400


def one_line(text, limit=0):
    text = " ".join((text or "").split())
    return text if not limit or len(text) <= limit else text[: limit - 1].rstrip() + "…"


def plain(text):
    """Markdown reduced to its words: links to their text, no emphasis marks."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text or "")
    return one_line(re.sub(r"\*\*|(?<!\w)\*(?!\s)|(?<!\s)\*(?!\w)", "", text))


def first_sentence(text):
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    return match.group(1) if match else text


def card(path):
    """(id, title, body) of a card whose first line is `# ID · Title`."""
    text = path.read_text(encoding="utf-8")
    head, _, body = text.partition("\n")
    match = re.match(r"^# (\S+) · (.+)$", head.strip())
    if not match:
        raise ValueError("%s: the first line is not '# ID · Title'" % path.name)
    return match.group(1), match.group(2).strip(), body.strip()


def cards(prefix):
    return [(p,) + card(p) for p in sorted(RESEARCH.glob(prefix + "-*.md"))]


def rows(body):
    """The data rows of the first table of a card, as lists of cells."""
    out = []
    for line in body.split("\n"):
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                out.append(cells)
    return out[1:]  # without the header


def claims():
    out = []
    for path, cid, _title, body in cards("CLM"):
        for n, cells in enumerate(rows(body), start=1):
            if len(cells) < 3:
                raise ValueError("%s: row %d has %d cells, and a claim row has three" % (path.name, n, len(cells)))
            claim, evidence, needed = (plain(c) for c in cells[:3])
            out.append({
                "id": "%s.%d" % (cid, n),
                "path": "research/%s" % path.name,
                "title": claim,
                "type": "observation",
                "status": "open" if needed else "reported",
                "novelty": "unknown",
                "statement_check": "not compared",
                "introduced": edition(),
                "statement": one_line(evidence + (" Still needed: " + needed if needed else ""), STATEMENT_LIMIT),
            })
    return out


def edition():
    return json.loads((ROOT / "edition.json").read_text(encoding="utf-8"))["edition"]


def readme():
    """(title, first paragraph) of README.md."""
    blocks = [b.strip() for b in (ROOT / "README.md").read_text(encoding="utf-8").split("\n\n") if b.strip()]
    title = blocks[0][2:].strip() if blocks[0].startswith("# ") else ""
    lead = next((b for b in blocks[1:] if not b.startswith(("#", "|", "```"))), "")
    return title, plain(lead)


def hypothesis():
    """The paper's working hypothesis, or its research question: the first paper of the reading order."""
    order = json.loads((ROOT / "edition.json").read_text(encoding="utf-8")).get("reading_order", [])
    if not order or not (ROOT / order[0]).is_file():
        return ""
    paper = (ROOT / order[0]).read_text(encoding="utf-8")
    for name in ("Working hypothesis", "Research question"):
        match = re.search(r"^## %s[ \t]*\n(.*?)(?=^## |\Z)" % re.escape(name), paper, re.S | re.M)
        if match and match.group(1).strip():
            return one_line(plain(match.group(1)), 1200)
    return ""


def collect():
    title, lead = readme()
    found = claims()
    decisions = cards("DEC")
    last = None
    if decisions:
        path, did, dtitle, body = decisions[-1]
        last = {"id": did, "path": "research/%s" % path.name, "title": dtitle, "question": "", "closed": "",
                "decision": one_line(first_sentence(plain(body.split("\n\n")[0])), 400), "direction": None}
    by_status = {}
    for c in found:
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1
    return {
        "schema": SCHEMA,
        "title": title,
        "repository": REPOSITORY,
        "version": edition(),
        "state": None,
        "released": None,
        "hypothesis": hypothesis() or lead or None,
        "counts": {"claims": by_status, "sources": len(cards("SRC")), "questions_open": len(cards("Q"))},
        "claims": found,
        "overturned": [],
        "last_iteration": last,
        "open_questions": [{"id": qid, "title": qtitle, "needs": []} for _p, qid, qtitle, _b in cards("Q")],
    }


def render():
    return json.dumps(collect(), indent=2, ensure_ascii=False) + "\n"


def main(argv):
    if argv == []:
        # Bytes, not text: a console on Windows may not encode every character a card holds.
        sys.stdout.buffer.write(render().encode("utf-8"))
        return 0
    if len(argv) == 2 and argv[0] == "--out":
        Path(argv[1]).write_text(render(), encoding="utf-8", newline="\n")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
