import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import build


class BuildTest(unittest.TestCase):
    def test_local_generated_tables_are_not_build_inputs(self):
        self.write("data/derived/evidence.csv", "generated")
        self.write("data/search/records.json", "[]")
        with patch.object(build, "ROOT", self.root):
            paths = build.inputs()
        self.assertIn(Path("data/search/records.json"), paths)
        self.assertNotIn(Path("data/derived/evidence.csv"), paths)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()

    def write(self, name, value):
        build.write(self.root / name, value)
        return self.root / name

    def test_patch_edition_and_legacy_s1_order(self):
        s2 = "manuscript/supplements/S2.md"
        article = "manuscript/paper.md"
        edition = {"edition": "v0.3.2", "reading_order": [article, build.S1, s2],
                   "standalone_supplements": {"S1": build.S1, "S2": s2}}
        self.assertEqual(build.document_sets(edition), {"paper": [article, build.S1, s2],
                                                       "S1": [build.S1], "S2": [s2]})
        legacy = {"edition": "v0.2", "reading_order": [article, build.S1, s2]}
        self.assertEqual(build.document_sets(legacy)["S1"], [build.S1])
        for invalid in ("v0", "v0.3.1.1", "v0.3-rc1"):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "edition identifier"):
                build.document_sets({**legacy, "edition": invalid})
        with self.assertRaisesRegex(ValueError, "standalone S1"):
            build.document_sets({**edition, "standalone_supplements": {"S1": s2}})

    def test_canonical_url_without_doi_and_combined_s2(self):
        article = "manuscript/article.md"
        s2 = "manuscript/supplements/S2.md"
        uri = "https://example.test/record?version=1&view=full"
        self.write(article, "# Article\n\n[Second supplement](supplements/S2.md)\n\n"
                   '[Back](<#article> "Article heading")\n')
        self.write(build.S1, "# Supplement one\n\nS1 body\n")
        self.write(s2, "# Supplement two\n\n{{EVIDENCE_TABLES}}\n\n[SRC-001](../../research/SRC-001.md)\n")
        self.write("data/derived/evidence.md", "# Evidence tables\n\n## Object history\n\nObservation text\n")
        self.write("data/derived/evidence.csv", "id,observation\n")
        self.write("figures/FIG-001.md", "# Figure\n\n**Figure 1.** Caption\n")
        self.write("research/SRC-001.md", "# SRC-001 · A source\n\nAn unrelated introductory paragraph.\n\n"
                   f"## Citation\n\nAuthor (2026), *Paper*.\n\n## Canonical URL\n\n{uri}\n")
        paper = build.assemble(self.root, [article, build.S1, s2], "v0.3.2 · abc")
        self.assertIn("S1 body", paper)
        self.assertIn("Supplement two", paper)
        self.assertIn("Observation text", paper)
        self.assertIn("(data/derived/evidence.csv)", paper)
        self.assertNotIn("# Evidence tables", paper)
        self.assertNotIn("{{EVIDENCE_TABLES}}", paper)
        self.assertIn(f"Author (2026), *Paper*. [Source](<{uri}>)", paper)
        self.assertIn('[Back](<manuscript/article.md#article> "Article heading")', paper)
        self.assertNotIn("unrelated", paper)
        pdf_article = self.write("paper.md", paper)
        for path in self.root.rglob("*.md"):
            build.make_html(path)
        build.check_html_links(self.root)

        def fake_pdf(command, **kwargs):
            page = Path(unquote(urlsplit(command[-1]).path.lstrip("/") if sys.platform == "win32"
                                else urlsplit(command[-1]).path))
            printable = build.read(page)
            self.assertIn('href="#supplement-two"', printable)
            self.assertIn('href="https://example.test/record?version=1&amp;view=full">SRC-001', printable)
            pdf = next(flag.split("=", 1)[1] for flag in command if flag.startswith("--print-to-pdf="))
            Path(pdf).write_bytes(b"%PDF-1.4\n%%EOF\n")

        with patch.dict(build.os.environ, {"LIFE_BROWSER": sys.executable}), \
                patch.object(build.subprocess, "run", side_effect=fake_pdf):
            build.print_pdf(pdf_article.with_suffix(".html"), {"S2": [s2]})
        self.assertTrue(pdf_article.with_suffix(".pdf").is_file())

    def test_check_html_links_preserves_path_query_and_fragment(self):
        first = self.write("first.md", "# First\n\n[Second](nested/other.md?lang=en#repeated-1)\n")
        second = self.write("nested/other.md", "# Other\n\n## Repeated\n\n## Repeated\n")
        for page in (first, second):
            build.make_html(page)
        build.check_links(self.root, [first, second])
        build.check_html_links(self.root)
        body = build.read(first.with_suffix(".html"))
        self.assertIn('href="nested/other.html?lang=en#repeated-1"', body)
        self.write("first.html", body.replace("repeated-1", "no-such-anchor"))
        with self.assertRaisesRegex(ValueError, "unknown HTML anchor"):
            build.check_html_links(self.root)
        self.write("first.html", '<img src="absent.png">')
        with self.assertRaisesRegex(ValueError, "unresolved link"):
            build.check_html_links(self.root)

    def test_finalize_rolls_back_both_outputs_on_late_failure(self):
        temp = self.root / "transaction"
        old_build = self.write("build/stamp", "old build").parent
        old_release = self.write("dist/v0.3/stamp", "old release").parent
        pending_build = self.write("transaction/build/stamp", "new build").parent
        pending_release = self.write("transaction/release/stamp", "new release").parent
        real_rename = Path.rename

        def fail_final_rename(src, dest):
            if src == pending_release and dest == old_release:
                raise PermissionError("locked release directory")
            return real_rename(src, dest)

        with patch.object(Path, "rename", fail_final_rename), \
                self.assertRaisesRegex(PermissionError, "locked release directory"):
            build.publish_outputs(temp, [(pending_build, old_build), (pending_release, old_release)])
        self.assertEqual(build.read(old_build / "stamp"), "old build")
        self.assertEqual(build.read(old_release / "stamp"), "old release")
        self.assertEqual(build.read(pending_build / "stamp"), "new build")

    def test_incomplete_rollback_keeps_named_backup(self):
        temp = self.root / "transaction"
        destination = self.write("build/stamp", "old").parent
        pending = self.write("transaction/build/stamp", "new").parent
        backup = temp / "previous-0"
        real_rename = Path.rename

        def lock_destination(src, dest):
            if dest == destination:
                raise PermissionError("locked build directory")
            return real_rename(src, dest)

        with patch.object(Path, "rename", lock_destination), \
                self.assertRaisesRegex(build.RollbackFailed, "Recover backups"):
            build.publish_outputs(temp, [(pending, destination)])
        self.assertEqual(build.read(backup / "stamp"), "old")
        self.assertEqual(build.read(pending / "stamp"), "new")

    def test_pdf_failure_keeps_previous_build(self):
        article = "manuscript/article.md"
        self.write(article, "# Article\n")
        self.write(build.S1, "# Supplement\n")
        self.write("figures/FIG-001.md", "# Figure\n\n**Figure 1.** Caption\n")
        stamp = self.write("build/stamp", "Previous verified build")
        self.write("edition.json", json.dumps({"edition": "v0.2", "reading_order": [article, build.S1]}))
        with patch.object(build, "ROOT", self.root), patch.object(sys, "argv", ["build.py", "--pdf"]), \
                patch.object(build, "inputs", return_value=[Path(article), Path(build.S1), build.FIGURE]), \
                patch.object(build, "validate", return_value=""), patch.object(build, "git", side_effect=["abc", ""]), \
                patch("figures.plot_recovery.plot"), patch.object(build, "print_pdf", side_effect=subprocess.CalledProcessError(1, "browser")), \
                self.assertRaises(subprocess.CalledProcessError):
            build.main()
        self.assertEqual(build.read(stamp), "Previous verified build")
        self.assertFalse((stamp.parent / "paper.html").exists())

    def test_cleanup_warning_does_not_invalidate_new_build(self):
        temp = self.root / "transaction"
        old_build = self.write("build/stamp", "old").parent
        pending_build = self.write("transaction/build/stamp", "new").parent
        build.publish_outputs(temp, [(pending_build, old_build)])
        warning = io.StringIO()
        with patch.object(build.shutil, "rmtree", side_effect=PermissionError("locked files")), \
                contextlib.redirect_stderr(warning):
            build.cleanup_temp(temp)
        self.assertIn("could not clean temporary directory", warning.getvalue())
        self.assertEqual(build.read(old_build / "stamp"), "new")

    def test_package_checks_provenance_membership_and_content(self):
        stage = self.root / "stage"
        dist = self.root / "dist"
        dist.mkdir()
        self.write("stage/input.txt", "Declared contents\n")
        manifest = {"inputs": [{"path": "input.txt", "provenance": "Local model", "reuse": "Project code"},
                               {"path": "manifest.json", "provenance": "Local manifest", "reuse": "Project code"}],
                    "external_sources": []}
        self.write("stage/manifest.json", json.dumps(manifest))
        files = [Path("input.txt"), Path("manifest.json")]
        manifest = build.specified_inputs(stage, files, "manifest.json")
        with self.assertRaisesRegex(ValueError, "Missing manifest inputs"):
            build.specified_inputs(stage, [*files, Path("unknown.txt")], "manifest.json")
        for kind in ("paper", "S1", "S2"):
            (stage / f"{kind}.pdf").write_bytes(b"%PDF-1.4\n")
        build.package(stage, dist, "v0.3.2 · abc", ("paper", "S1", "S2"), manifest)
        self.assertTrue((dist / "S2-v0.3.2.pdf").is_file())
        unpacked = self.root / "unpacked"
        with ZipFile(dist / "LIFE-v0.3.2.zip") as archive:
            archive.extractall(unpacked)
        build.verify_package(unpacked)
        declared = json.loads(build.read(unpacked / "INPUTS.json"))
        self.assertEqual(declared["inputs"][0]["sha256"], sha256((stage / "input.txt").read_bytes()).hexdigest())
        self.write("unpacked/input.txt", "Corrupt contents\n")
        with self.assertRaisesRegex(ValueError, "Archive checksum mismatch: input.txt"):
            build.verify_package(unpacked)


if __name__ == "__main__":
    unittest.main()
