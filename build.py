"""Validate, compile and package the LIFE edition from its Markdown sources."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import zipfile

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
SOURCES = ("manuscript", "research", "simulations", "figures", "data")
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")
LINK = re.compile(r"(!?\[[^\]\n]*\]\()([^\s)]+)(\))")
MODEL = Path("simulations/recovery.py")
FIGURE = Path("figures/FIG-001.md")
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


def check_links(root, documents):
    for path in documents:
        for block in MARKDOWN.parse(read(path)):
            for token in block.children or []:
                target = token.attrGet("href") or token.attrGet("src")
                if not target:
                    continue
                url = urlsplit(target)
                if url.scheme in ("https", "http", "mailto"):
                    if path.is_relative_to(root / "manuscript") and url.scheme != "mailto":
                        raise ValueError(f"{path}: cite a local source record for {target}")
                    continue
                dest = (path.parent / unquote(url.path)).resolve() if url.path else path
                if not dest.is_relative_to(root) or not dest.is_file():
                    raise ValueError(f"{path.name}: unresolved link {target}")
                if url.fragment and dest.suffix == ".md":
                    if unquote(url.fragment) not in headings(MARKDOWN.parse(read(dest))):
                        raise ValueError(f"{path.name}: unknown heading in {target}")


def inputs():
    files = [Path(p) for p in ("README.md", "edition.json", "build.py", "requirements.txt")]
    for folder in SOURCES:
        files.extend(p.relative_to(ROOT) for p in sorted((ROOT / folder).rglob("*"))
                     if p.is_file() and "__pycache__" not in p.parts)
    return files


def validate(files, edition):
    if not re.fullmatch(r"v\d+\.\d+", edition["edition"]):
        raise ValueError("Invalid edition identifier")
    documents = [ROOT / p for p in files if p.suffix == ".md"]
    check_links(ROOT, documents)
    ids = set()
    for path in documents:
        header = read(path).splitlines()[0]
        record = re.match(r"# ([A-Z]+-\d+) · ", header)
        if path.parent.name in ("figures", "research") and path.name != "README.md":
            if not record or record[1] != path.stem:
                raise ValueError(f"Missing or mismatched record ID in {path}")
        if record:
            if record[1] in ids:
                raise ValueError(f"Duplicate record ID {record[1]}")
            ids.add(record[1])
    for name in edition["reading_order"]:
        manuscript = read(ROOT / name)
        for ref in re.findall(r"\b(?:SRC|FIG)-\d+\b", manuscript):
            if ref not in ids:
                raise ValueError(f"{name}: unknown record {ref}")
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
            target = match[2]
            if urlsplit(target).scheme:
                return match[0]
            return match[1] + relative(path.parent / target, stage) + match[3]
        body = LINK.sub(rebase, read(path))
        body = body.replace("{{FIG-001}}", "![Simulated activity trajectories](figures/recovery.svg)\n\n"
                            + "**Figure 1.** " + caption + " [Figure record](figures/FIG-001.md)")
        cited = dict.fromkeys(re.findall(r"\bSRC-\d+\b", body))
        if cited:
            references = [read(stage / "research" / f"{ref}.md").split("\n\n")[1] for ref in cited]
            body += "\n\n## Primary sources\n\n" + "\n\n".join(references)
        parts.append(body.rstrip())
    return f"*LIFE · {revision}*\n\n" + "\n\n".join(parts) + "\n"


def make_html(path):
    tokens = MARKDOWN.parse(read(path))
    headings(tokens)
    body = MARKDOWN.renderer.render(tokens, MARKDOWN.options, {})
    body = re.sub(r'href="([^":?#]+)\.md(?=[#"])', r'href="\1.html', body)
    body = re.sub(r'<p>(<img [^>]+>)</p>\s*<p>(<strong>Figure 1\.</strong>.*?)</p>',
                  r'<figure>\1<figcaption>\2</figcaption></figure>', body, flags=re.S)
    title = re.search(r"<h1\b[^>]*>(.*?)</h1>", body).group(1)
    write(path.with_suffix(".html"), '<!doctype html><html lang="en"><meta charset="utf-8">'
          '<meta name="viewport" content="width=device-width, initial-scale=1">'
          f"<title>{title}</title><style>{STYLE}</style><body>{body}</body></html>")


def print_pdf(page):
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
    def print_link(match):
        target, label = match.groups()
        if urlsplit(target).scheme:
            return match[0]
        if Path(target).stem.startswith("SRC-"):
            record = read(page.parent / Path(target).with_suffix(".md"))
            doi = re.search(r"\((https://doi.org/[^)]+)\)", record)[1]
            return f'<a href="{doi}">{label}</a>'
        if Path(target).name == "S1.html":
            heading = re.search(r'<h1 id="([^"]+)">LIFE · Methodological', body)
            if heading:
                return f'<a href="#{heading[1]}">{label}</a>'
        return label
    printable = page.with_suffix(".print.html")
    write(printable, re.sub(r'<a href="([^"]+)">(.*?)</a>', print_link, body, flags=re.S))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run([str(exe), "--headless", "--disable-gpu", "--no-first-run",
                        "--disable-extensions", "--disable-dev-shm-usage", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", f"--print-to-pdf={pdf}", printable.as_uri()],
                       check=True, capture_output=True, timeout=120)
    printable.unlink()
    if not pdf.read_bytes().startswith(b"%PDF-"):
        raise ValueError(f"Invalid PDF for {page}")


def package(stage, destination, revision):
    write(stage / "REVISION", revision + "\n")
    files = sorted(p for p in stage.rglob("*") if p.is_file())
    manifest = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(stage).as_posix()}\n"
                       for p in files)
    write(stage / "SHA256SUMS", manifest)
    archive = destination / f"LIFE-{revision.split()[0]}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for p in [*files, stage / "SHA256SUMS"]:
            bundle.write(p, p.relative_to(stage))
    with tempfile.TemporaryDirectory() as temp:
        extracted = Path(temp).resolve()
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(extracted)
        for line in read(extracted / "SHA256SUMS").splitlines():
            digest, name = line.split("  ", 1)
            if hashlib.sha256((extracted / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Archive checksum mismatch: {name}")
        check_links(extracted, extracted.rglob("*.md"))
    for name in ("paper", "S1"):
        shutil.copy2(stage / f"{name}.pdf", destination / f"{name}-{revision.split()[0]}.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    for flag in ("--check", "--pdf", "--package"):
        mode.add_argument(flag, action="store_true")
    args = parser.parse_args()
    edition = json.loads(read(ROOT / "edition.json"))
    files = inputs()
    table = validate(files, edition)
    if args.check:
        print("Catalogue, links, input checksum and six baseline trajectories verified.")
        return
    commit = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain"))
    if args.package and dirty:
        raise ValueError("Packaging requires a clean checkout for the commit stamp")
    revision = f"{edition['edition']} · {commit}" + (" (working copy)" if dirty else "")
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as temp:
        stage = Path(temp) / "build"
        for name in files:
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        derived = stage / "data/derived/recovery.csv"
        write(derived, table)
        from figures.plot_recovery import plot
        plot(derived, stage / "figures")
        for name, sources in (("paper", edition["reading_order"]), ("S1", [edition["reading_order"][-1]])):
            write(stage / f"{name}.md", assemble(stage, sources, revision))
        for path in stage.rglob("*.md"):
            make_html(path)
        # Source links to the manuscript should open the illustrated reading copy.
        original = stage / edition["reading_order"][0]
        link = relative(stage / "paper.html", original.parent)
        write(original.with_suffix(".html"), read(original.with_suffix(".html")).replace(
            "{{FIG-001}}", f'<a href="{link}">Read Figure 1 in the illustrated paper</a>'))
        check_links(stage, stage.rglob("*.md"))
        if args.pdf or args.package:
            for name in ("paper", "S1"):
                print_pdf(stage / f"{name}.html")
        if args.package:
            release = Path(temp) / "release"
            release.mkdir()
            package(stage, release, revision)
            destination = ROOT / "dist" / edition["edition"]
            destination.parent.mkdir(exist_ok=True)
            if destination.exists():
                destination.rename(Path(temp) / "previous-release")
            release.rename(destination)
        if (ROOT / "build").exists():
            (ROOT / "build").rename(Path(temp) / "previous-build")
        stage.rename(ROOT / "build")
    print(f"Built {revision}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
