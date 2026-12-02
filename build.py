"""Validate, compile and package the LIFE edition from its Markdown sources."""
import argparse
import csv
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit, urlunsplit
import zipfile

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
SOURCES = ("manuscript", "research", "simulations", "figures", "data")
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")
LINK = re.compile(
    r"(!?\[[^\]\n]*\]\(\s*)(<[^>\n]*>|(?:\\.|[^\\\s()]|\([^()\n]*\))+)"
    r"""([ \t]*(?:(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\))[ \t]*)?\))"""
)
S1 = "manuscript/supplements/S1.md"
MODEL = Path("simulations/recovery.py")
FIGURE = Path("figures/FIG-001.md")
PROTOCOL = Path("research/PROTO-001.md")
EVIDENCE_CSV = Path("data/derived/evidence.csv")
STYLE = """
@page {size:A4; margin:17mm 18mm 18mm; @bottom-right {content:counter(page);font:9pt sans-serif}}
* {box-sizing:border-box} body {max-width:49rem;margin:3rem auto;padding:0 1rem;color:#172f32;
font:17px/1.48 Georgia,serif} h1,h2,th,.stamp {font-family:Arial,sans-serif}
h1 {font-size:2em;line-height:1.12} h2 {font-size:1.25em;margin:1.4em 0 .4em;color:#185451}
a {color:#185451} table {border-collapse:collapse;width:100%;font-size:.92em}
td,th {border-bottom:1px solid #acbfbd;text-align:left;vertical-align:top;padding:.45em}
th {background:#e8f1ef} img {width:100%} figure {margin:1em 0} figcaption,.stamp {font-size:.86em}
.stamp {color:#465f60;overflow-wrap:anywhere} code {overflow-wrap:anywhere}
@media print {body {max-width:none;margin:0;padding:0;font-size:10.5pt;line-height:1.35}
h1,h2 {break-after:avoid} figure,tr {break-inside:avoid} h1:not(:first-of-type) {break-before:page}
thead {display:table-header-group} a {text-decoration:none} p {orphans:3;widows:3}}
"""


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}", *args],
                                   cwd=ROOT, text=True).strip()


def headings(tokens):
    seen = set()
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            title = tokens[index + 1].content
            base = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            anchor = base
            n = 0
            while anchor in seen:
                n += 1
                anchor = f"{base}-{n}"
            token.attrSet("id", anchor)
            seen.add(anchor)
    return seen


def local_target(root, path, target):
    url = urlsplit(target)
    if url.scheme in ("https", "http", "mailto"):
        return None, url
    if url.scheme or url.netloc:
        raise ValueError(f"{path.name}: unsupported link {target}")
    dest = (path.parent / unquote(url.path)).resolve() if url.path else path
    if not dest.is_relative_to(root) or not dest.is_file():
        raise ValueError(f"{path.name}: unresolved link {target}")
    return dest, url


def check_links(root, documents):
    anchors = {}
    for path in documents:
        for block in MARKDOWN.parse(read(path)):
            for token in block.children or []:
                target = token.attrGet("href") or token.attrGet("src")
                if not target:
                    continue
                dest, url = local_target(root, path, target)
                if dest is None:
                    if path.is_relative_to(root / "manuscript") and url.scheme != "mailto":
                        raise ValueError(f"{path}: cite a local source record for {target}")
                    continue
                if url.fragment and dest.suffix == ".md":
                    if dest not in anchors:
                        anchors[dest] = headings(MARKDOWN.parse(read(dest)))
                    if unquote(url.fragment) not in anchors[dest]:
                        raise ValueError(f"{path.name}: unknown heading in {target}")


class PageLinks(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.targets = []
        self.feed(read(path))
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if value and (key == "id" or (tag == "a" and key == "name")):
                self.anchors.add(value)
            if value and key in ("href", "src"):
                self.targets.append(value)


def check_html_links(root):
    pages = {path: PageLinks(path) for path in root.rglob("*.html")}
    for path, page in pages.items():
        for target in page.targets:
            dest, url = local_target(root, path, target)
            if dest is not None and dest.suffix == ".html" and url.fragment:
                if unquote(url.fragment) not in pages[dest].anchors:
                    raise ValueError(f"{path.name}: unknown HTML anchor in {target}")


def document_path(value):
    if not isinstance(value, str) or not re.fullmatch(r"manuscript/(?:[\w.-]+/)*[\w.-]+\.md", value):
        raise ValueError(f"Invalid manuscript path: {value!r}")
    if any(part in (".", "..") for part in Path(value).parts):
        raise ValueError(f"Invalid manuscript path: {value!r}")
    return value


def document_sets(edition):
    if not re.fullmatch(r"v\d+\.\d+(?:\.\d+)?", edition["edition"]):
        raise ValueError("Invalid edition identifier")
    order = edition["reading_order"]
    if not isinstance(order, list) or not order:
        raise ValueError("Expected a non-empty reading order")
    order = [document_path(path) for path in order]
    if len(order) != len(set(order)):
        raise ValueError("Duplicate manuscript reading-order path")
    supplements = edition.get("standalone_supplements", {"S1": S1})
    if not isinstance(supplements, dict) or supplements.get("S1") != S1:
        raise ValueError(f"The standalone S1 must use {S1}")
    seen = set()
    for name, value in supplements.items():
        path = document_path(value)
        if not re.fullmatch(r"S[1-9]\d*", name) or path not in order or path in seen:
            raise ValueError(f"Invalid standalone supplement {name}: {path}")
        seen.add(path)
    return {"paper": order, **{name: [path] for name, path in supplements.items()}}


def source_metadata(path, legacy=False):
    source = read(path)
    parts = {}
    section = None
    for line in source.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            if section in ("Citation", "Canonical URL") and section in parts:
                raise ValueError(f"{path.name}: duplicate {section} section")
            parts[section] = []
        elif section is not None and not line.startswith("#"):
            parts[section].append(line)
    citation = "\n".join(parts.get("Citation", [])).strip()
    canonical = "\n".join(parts.get("Canonical URL", [])).strip()
    if not parts.keys() & {"Citation", "Canonical URL"} and legacy:
        paragraphs = source.split("\n\n")
        if len(paragraphs) > 1:
            citation = paragraphs[1]
            doi = re.search(r"\((https://doi.org/[^\s)]+)\)", citation)
            canonical = doi[1] if doi else ""
    link = re.fullmatch(r"\[[^\]\n]+\]\(([^\s]+)\)|<([^\s]+)>", canonical)
    if link:
        canonical = link[1] or link[2]
    url = urlsplit(canonical)
    if (not citation or re.search(r"\n\s*\n", citation) or not url.netloc
            or url.scheme not in ("http", "https") or re.search(r"[\s<>]", canonical)):
        raise ValueError(f"{path.name}: expected a Citation and absolute Canonical URL")
    return citation, canonical


def inputs():
    files = [Path(p) for p in ("README.md", "edition.json", "build.py", "requirements.txt")]
    files.extend(Path(p) for p in ("AGENTS.md", "CLAUDE.md", "literature.py", "catalog.py", "review.py")
                 if (ROOT / p).is_file())
    for folder in SOURCES:
        files.extend(p.relative_to(ROOT) for p in sorted((ROOT / folder).rglob("*"))
                     if p.is_file() and "__pycache__" not in p.parts
                     and not p.is_relative_to(ROOT / "data/derived"))
    return files


def validate(files, edition, release=False):
    document_sets(edition)
    documents = [ROOT / p for p in files if p.suffix == ".md"]
    check_links(ROOT, documents)
    ids = set()
    for path in documents:
        if not re.fullmatch(r"[A-Z]+-\d+", path.stem):
            continue
        header = next(iter(read(path).splitlines()), "")
        record = re.match(r"# ([A-Z]+-\d+) · ", header)
        if not record or record[1] != path.stem:
            raise ValueError(f"Missing or mismatched record ID in {path}")
        if record[1] in ids:
            raise ValueError(f"Duplicate record ID {record[1]}")
        ids.add(record[1])
        if re.fullmatch(r"SRC-\d+", path.stem):
            source_metadata(path, legacy=edition["edition"] == "v0.2")
    for name in edition["reading_order"]:
        manuscript = read(ROOT / name)
        for ref in re.findall(r"\b(?:SRC|FIG)-\d+\b", manuscript):
            if ref not in ids:
                raise ValueError(f"{name}: unknown record {ref}")
    if "input_manifest" in edition:
        specified_inputs(ROOT, files, edition["input_manifest"])
    if re.fullmatch(r"v0\.3(?:\.\d+)?", edition["edition"]) and not (ROOT / PROTOCOL).is_file():
        raise ValueError(f"{edition['edition']} requires {PROTOCOL.as_posix()}")
    if (ROOT / PROTOCOL).is_file():
        import review
        review.validate(ROOT, release=release)
    checksum = hashlib.sha256(read(ROOT / MODEL).encode()).hexdigest()
    if checksum not in read(ROOT / "data/README.md"):
        raise ValueError("Model checksum differs from the input catalogue")
    csv_text = subprocess.check_output([sys.executable, str(ROOT / MODEL), "--steps", "24"],
                                       text=True)
    crossings = {}
    counts = {}
    for row in csv.DictReader(io.StringIO(csv_text)):
        key = row["mechanism"], row["material"]
        counts[key] = counts.get(key, 0) + 1
        if float(row["relative_activity"]) >= .80:
            crossings.setdefault(key, int(row["step"]))
    expected = {(case, material): step for case, steps in
                (("carryover", (0, 0)), ("retained_organisation", (3, 12)),
                 ("environmental_reassembly", (12, 12)))
                for material, step in zip(("fragment", "rearranged"), steps)}
    if crossings != expected or counts != dict.fromkeys(expected, 25):
        raise ValueError("Baseline trajectories differ from the documented scenario")
    return csv_text


def relative(path, start):
    return Path(os.path.relpath(path, start)).as_posix()


def assemble(stage, sources, revision):
    caption = read(stage / FIGURE).split("**Figure 1.** ", 1)[1].strip()
    parts = []
    for name in sources:
        path = stage / name
        def rebase(match):
            angle_brackets = match[2].startswith("<")
            target = match[2][1:-1] if angle_brackets else match[2]
            url = urlsplit(target)
            if url.scheme:
                return match[0]
            location = posixpath.normpath(posixpath.join(posixpath.dirname(name), url.path)) if url.path else name
            rebased = urlunsplit(url._replace(path=location))
            return match[1] + (f"<{rebased}>" if angle_brackets else rebased) + match[3]
        body = LINK.sub(rebase, read(path))
        body = body.replace("{{FIG-001}}", "![Simulated activity trajectories](figures/recovery.svg)\n\n"
                            + "**Figure 1.** " + caption + " [Figure record](figures/FIG-001.md)")
        if "{{EVIDENCE_TABLES}}" in body:
            evidence = read(stage / "data/derived/evidence.md").partition("\n")[2].strip()
            download = f"[Download the full evidence table (CSV)]({EVIDENCE_CSV.as_posix()})"
            body = body.replace("{{EVIDENCE_TABLES}}", f"{evidence}\n\n{download}")
        cited = dict.fromkeys(re.findall(r"\bSRC-\d+\b", body))
        if cited:
            references = []
            for ref in cited:
                citation, canonical = source_metadata(
                    stage / "research" / f"{ref}.md", legacy=revision.split()[0] == "v0.2")
                citation_targets = {token.attrGet("href") for block in MARKDOWN.parse(citation)
                                    for token in block.children or []}
                references.append(citation if canonical in citation_targets else
                                  f"{citation} [Source](<{canonical}>)")
            body += "\n\n## Primary sources\n\n" + "\n\n".join(references)
        parts.append(body.rstrip())
    return f"*LIFE · {revision}*\n\n" + "\n\n".join(parts) + "\n"


def make_html(path):
    tokens = MARKDOWN.parse(read(path))
    headings(tokens)
    for block in tokens:
        for token in block.children or []:
            target = token.attrGet("href")
            if target:
                url = urlsplit(target)
                if not url.scheme and not url.netloc and url.path.endswith(".md"):
                    token.attrSet("href", urlunsplit(url._replace(path=url.path[:-3] + ".html")))
    body = MARKDOWN.renderer.render(tokens, MARKDOWN.options, {})
    body = re.sub(r'<p>(<img [^>]+>)</p>\s*<p>(<strong>Figure 1\.</strong>.*?)</p>',
                  r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S)
    title_match = re.search(r"<h1\b[^>]*>(.*?)</h1>", body)
    title = re.sub(r"<[^>]+>", "", title_match[1]) if title_match else escape(path.stem)
    write(path.with_suffix(".html"), '<!doctype html><html lang="en"><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width, initial-scale=1">'
          f"<title>{title}</title><style>{STYLE}</style><body>{body}</body></html>")


def print_pdf(page, supplements, legacy=False):
    candidates = [os.getenv("LIFE_BROWSER"), shutil.which("google-chrome"), shutil.which("chromium"),
                  shutil.which("chromium-browser")]
    for root in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        for browser in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
            candidates.append(Path(os.getenv(root, ".")) / browser)
    exe = next((p for p in candidates if p and Path(p).is_file()), None)
    if not exe:
        raise ValueError("Set LIFE_BROWSER to a Chromium executable to print PDFs")
    pdf = page.with_suffix(".pdf")
    # PDFs travel independently of their HTML tree. Preserve primary-source
    # links and replace local navigation with destinations inside the paper.
    body = read(page)
    section_anchors = {}
    if page.stem == "paper":
        paper_headings = re.findall(r'<h1 id="([^"]+)">(.*?)</h1>', body)
        for [name] in supplements.values():
            supplement = page.parent / Path(name).with_suffix(".html")
            title = re.search(r"<h1\b[^>]*>(.*?)</h1>", read(supplement))
            matches = [anchor for anchor, text in paper_headings if title and text == title[1]]
            if len(matches) == 1:
                section_anchors[supplement] = matches[0]

    def print_link(match):
        target, label = match.groups()
        url = urlsplit(unescape(target))
        if url.scheme or (not url.path and url.fragment):
            return match[0]
        dest = (page.parent / unquote(url.path)).resolve()
        if re.fullmatch(r"SRC-\d+", dest.stem) and dest.suffix == ".html":
            _, canonical = source_metadata(dest.with_suffix(".md"), legacy=legacy)
            return f'<a href="{escape(canonical, quote=True)}">{label}</a>'
        if dest in section_anchors:
            return f'<a href="#{section_anchors[dest]}">{label}</a>'
        return label
    printable = page.with_suffix(".print.html")
    write(printable, re.sub(r'<a href="([^"]+)"[^>]*>(.*?)</a>', print_link, body, flags=re.S))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([str(exe), "--headless", "--disable-gpu", "--no-first-run",
                        "--disable-extensions", "--disable-dev-shm-usage", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", f"--print-to-pdf={pdf}", printable.as_uri()],
                       check=True, capture_output=True, timeout=120)
    printable.unlink()
    data = pdf.read_bytes()
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise ValueError(f"Invalid PDF for {page}")


def specified_inputs(root, files, manifest):
    if not isinstance(manifest, str) or Path(manifest) not in files:
        raise ValueError(f"Undeclared input manifest path: {manifest!r}")
    document = json.loads(read(root / manifest))
    if not isinstance(document, dict) or any(
            not isinstance(document.get(field), list) or not all(isinstance(e, dict) for e in document[field])
            for field in ("inputs", "external_sources")):
        raise ValueError(f"{manifest}: expected inputs and external_sources lists of objects")
    expected = {p.as_posix() for p in files}
    seen = set()
    for entry in document["inputs"]:
        name = entry.get("path")
        if not isinstance(name, str) or name in seen or name not in expected:
            raise ValueError(f"Duplicate or unexpected manifest input: {name}")
        seen.add(name)
        for field in ("provenance", "reuse"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f"Missing {field} for input {name}")
    if expected - seen:
        raise ValueError("Missing manifest inputs: " + ", ".join(sorted(expected - seen)))
    external = set()
    for entry in document["external_sources"]:
        url = entry.get("url")
        if (not isinstance(url, str) or url in external or urlsplit(url).scheme not in ("http", "https")
                or not urlsplit(url).netloc):
            raise ValueError(f"Duplicate or invalid external source: {url}")
        external.add(url)
        for field in ("provenance", "reuse"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f"Missing {field} for external source {url}")
    declared_sources = {source_metadata(root / p, legacy=True)[1] for p in files
                        if p.suffix == ".md" and re.fullmatch(r"SRC-\d+", p.stem)}
    if declared_sources - external:
        raise ValueError("Missing external source declarations: " + ", ".join(sorted(declared_sources - external)))
    return document


def verify_package(root):
    names = set()
    for line in read(root / "SHA256SUMS").splitlines():
        digest, name = line.split("  ", 1)
        path = (root / name).resolve()
        if (name in names or not path.is_relative_to(root) or not path.is_file()
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
            raise ValueError(f"Archive checksum mismatch: {name}")
        names.add(name)
    present = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if present != names | {"SHA256SUMS"} or "SHA256SUMS" in names:
        raise ValueError("Archive files differ from SHA256SUMS")
    if "INPUTS.json" in present:
        for entry in json.loads(read(root / "INPUTS.json"))["inputs"]:
            name, digest = entry["path"], entry["sha256"]
            if name not in names or hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Declared input checksum mismatch: {name}")
    check_links(root, root.rglob("*.md"))
    check_html_links(root)


def package(stage, destination, revision, documents, declarations=None):
    write(stage / "REVISION", revision + "\n")
    if declarations is not None:
        document = {**declarations, "inputs": [
            {**entry, "sha256": hashlib.sha256((stage / entry["path"]).read_bytes()).hexdigest()}
            for entry in declarations["inputs"]]}
        write(stage / "INPUTS.json", json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    manifest = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(stage).as_posix()}\n"
                       for p in files)
    write(stage / "SHA256SUMS", manifest)
    archive = destination / f"LIFE-{revision.split()[0]}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for p in [*files, stage / "SHA256SUMS"]:
            bundle.write(p, p.relative_to(stage))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        extracted = Path(temp).resolve()
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(extracted)
        verify_package(extracted)
    for name in documents:
        shutil.copy2(stage / f"{name}.pdf", destination / f"{name}-{revision.split()[0]}.pdf")


class RollbackFailed(ValueError):
    """Keep the transaction directory when recovery still needs its backups."""


def publish_outputs(temp, outputs):
    completed = []
    try:
        for index, (source, destination) in enumerate(outputs):
            backup = temp / f"previous-{index}"
            moved = installed = False
            try:
                if destination.exists():
                    destination.rename(backup)
                    moved = True
                source.rename(destination)
                installed = True
            finally:
                completed.append((source, destination, backup, moved, installed))
    except BaseException as error:
        errors = []
        for source, destination, backup, moved, installed in reversed(completed):
            try:
                if installed:
                    destination.rename(source)
                if moved:
                    backup.rename(destination)
            except OSError as rollback_error:
                errors.append(f"{destination}: {rollback_error}")
        if errors:
            raise RollbackFailed(
                f"Finalization failed ({error}). Rollback incomplete. Recover backups in {temp}: "
                + ", ".join(errors)) from error
        raise


def cleanup_temp(temp):
    try:
        shutil.rmtree(temp)
    except OSError as error:
        print(f"Warning: could not clean temporary directory {temp}: {error}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    for flag in ("--check", "--pdf", "--package"):
        mode.add_argument(flag, action="store_true")
    args = parser.parse_args()
    edition = json.loads(read(ROOT / "edition.json"))
    documents = document_sets(edition)
    files = inputs()
    table = validate(files, edition, release=args.package)
    if args.check:
        print("Catalogue, links, input checksum and six baseline trajectories verified.")
        return
    commit = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain"))
    if args.package and dirty:
        raise ValueError("Packaging requires a clean checkout for the commit stamp")
    if args.package and edition["edition"] != "v0.2" and "input_manifest" not in edition:
        raise ValueError("Packaging requires a declared input manifest")
    revision = f"{edition['edition']} · {commit}" + (" (working copy)" if dirty else "")
    temp = Path(tempfile.mkdtemp(prefix=".life-build-", dir=ROOT.parent))
    keep_temp = False
    try:
        stage = temp / "build"
        for name in files:
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        derived = stage / "data/derived/recovery.csv"
        write(derived, table)
        from figures.plot_recovery import plot
        plot(derived, stage / "figures")
        if (stage / PROTOCOL).is_file():
            import review
            review.generate(stage)
        for name, sources in documents.items():
            write(stage / f"{name}.md", assemble(stage, sources, revision))
        for path in stage.rglob("*.md"):
            make_html(path)
        # Source links to the manuscript should open the illustrated reading copy.
        original = stage / edition["reading_order"][0]
        link = relative(stage / "paper.html", original.parent)
        write(original.with_suffix(".html"), read(original.with_suffix(".html")).replace(
            "{{FIG-001}}", f'<a href="{link}">Read Figure 1 in the illustrated paper</a>'))
        for name in documents["paper"]:
            source = (stage / name).with_suffix(".html")
            body = read(source)
            if "{{EVIDENCE_TABLES}}" in body:
                link = relative(stage / "data/derived/evidence.html", source.parent)
                download = relative(stage / EVIDENCE_CSV, source.parent)
                write(source, body.replace(
                    "{{EVIDENCE_TABLES}}",
                    f'<a href="{link}">Read the generated evidence tables</a> · '
                    f'<a href="{download}">Download the full evidence table (CSV)</a>'))
        check_links(stage, stage.rglob("*.md"))
        check_html_links(stage)
        if args.pdf or args.package:
            for name in documents:
                print_pdf(stage / f"{name}.html", {k: v for k, v in documents.items() if k != "paper"},
                          legacy=edition["edition"] == "v0.2")
        outputs = [(stage, ROOT / "build")]
        if args.package:
            release = temp / "release"
            release.mkdir()
            declarations = (specified_inputs(stage, files, edition["input_manifest"])
                            if "input_manifest" in edition else None)
            package(stage, release, revision, documents, declarations)
            destination = ROOT / "dist" / edition["edition"]
            destination.parent.mkdir(exist_ok=True)
            outputs.append((release, destination))
        publish_outputs(temp, outputs)
    except RollbackFailed:
        keep_temp = True
        raise
    finally:
        if not keep_temp:
            cleanup_temp(temp)
    print(f"Built {revision}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
