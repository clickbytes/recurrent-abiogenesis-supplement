import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET

import literature


PUBMED_QUERY = {"id": "PUBMED-PG", "database": "pubmed", "stage": "v0.3", "term": "photogranule*[tiab]"}
OPENALEX_QUERY = {
    "id": "OPENALEX-PG", "database": "openalex", "stage": "v0.3",
    "params": {"search.title_and_abstract": "photogranule", "filter": "type:article"},
}
EUROPE_PMC_QUERY = {
    "id": "EPMC-PG", "database": "europe_pmc", "stage": "v0.3",
    "term": "TITLE_ABS:photogranule*",
}
CROSSREF_QUERY = {
    "id": "CROSSREF-PG", "database": "crossref", "stage": "v0.3",
    "params": {"query.bibliographic": "photogranule"},
}


def esearch(count, ids=()):
    return {"esearchresult": {"count": str(count), "idlist": [str(i) for i in ids], "querytranslation": "translated"}}


def work(wid, pmid=None):
    return {
        "id": f"https://openalex.org/W{wid}", "publication_year": 2018, "title": f"Work {wid}",
        "ids": {"pmid": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"} if pmid else {},
        "doi": f"https://doi.org/10.1000/a{wid}", "abstract_inverted_index": {"study": [1], "A": [0]},
    }


def oa_page(count, nxt, *works):
    return {"meta": {"count": count, "next_cursor": nxt, "x_query": {"oql": "get works"}}, "results": list(works)}


def epmc_page(count, nxt, *rows):
    response = {"hitCount": count, "resultList": {"result": list(rows)}, "version": "6.9"}
    if nxt:
        response["nextCursorMark"] = nxt
    return response


def crossref_work(number):
    return {
        "DOI": f"10.1000/a{number}", "title": [f"Work {number}"],
        "published": {"date-parts": [[2020, 1, 2]]}, "type": "journal-article",
        "abstract": "<jats:p>An <jats:italic>abstract</jats:italic>.</jats:p>",
        "author": [{"given": "A", "family": "Researcher"}],
    }


def crossref_page(count, nxt, *rows):
    return {"status": "ok", "message": {"total-results": count, "next-cursor": nxt, "items": list(rows)}}


class FixtureClient:
    def __init__(self, respond):
        self.respond = respond
        self.requests = []

    def get(self, endpoint, params, *, xml=False):
        self.requests.append((endpoint, params))
        return self.respond(endpoint, params)


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.protocol = self.root / "PROTO-001.md"
        self.output = self.root / "output"
        self.config = {
            "protocol": "PROTO-001", "calibration_status": "complete",
            "earliest_publication_date": "2020-01-01", "publication_cutoff": "2020-01-04",
            "queries": [PUBMED_QUERY],
        }

    def run_literature(self, client, *flags):
        self.protocol.write_text("# Protocol\n\n```json literature\n" + json.dumps(self.config) + "\n```\n",
                                 encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return literature.main(["--protocol", str(self.protocol), "--stage", "v0.3",
                                    "--output-dir", str(self.output), *flags], client=client)

    def manifest(self):
        return json.loads((self.output / "manifest.json").read_text(encoding="utf-8"))

    def rows(self, file="records.jsonl"):
        return [json.loads(line) for line in (self.output / file).read_text(encoding="utf-8").splitlines()]

    def test_interrupted_pubmed_resume_is_lossless(self):
        self.config["queries"] = [PUBMED_QUERY, {**PUBMED_QUERY, "id": "PUBMED-SECOND"}]

        def responder(endpoint, p):
            self.assertEqual(endpoint, literature.PUBMED)
            end = p["retstart"] + p["retmax"]
            return esearch(1001, range(p["retstart"] + 1, end + 1))

        def interrupted(endpoint, p):
            if p["retstart"]:
                raise KeyboardInterrupt
            return responder(endpoint, p)

        first = FixtureClient(interrupted)
        self.assertEqual(self.run_literature(first), 130)
        partial = self.manifest()
        self.assertEqual(partial["queries"][0]["status"], "interrupted")
        self.assertEqual(partial["queries"][0]["unique_count"], 1000)
        self.assertEqual(partial["queries"][1]["status"], "pending")
        self.assertEqual(len(self.rows()), 1000)
        (self.output / "records.jsonl").unlink()
        no_calls = FixtureClient(lambda *_: self.fail("unexpected network request"))
        self.assertEqual(self.run_literature(no_calls, "--export-only"), 0)
        self.assertEqual(len(self.rows()), 1000)
        second = FixtureClient(responder)
        self.assertEqual(self.run_literature(second, "--resume"), 0)
        self.assertEqual([p["retstart"] for _, p in second.requests], [1000, 0, 0, 1000])
        manifest = self.manifest()
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(manifest["discovery_count"], 1001)
        self.assertEqual(manifest["queries"][0]["errors"][0]["reason"], "Interrupted by operator")
        rows = self.rows()
        self.assertEqual(len(rows), len({r["native_id"] for r in rows}))
        self.assertEqual(len(rows[0]["provenance"]), 2)
        self.assertEqual(manifest["files"]["records.jsonl"]["sha256"],
                         hashlib.sha256((self.output / "records.jsonl").read_bytes()).hexdigest())
        self.assertEqual(self.run_literature(FixtureClient(responder)), 2)
        self.config["publication_cutoff"] = "2020-01-05"
        self.assertEqual(self.run_literature(FixtureClient(responder), "--resume"), 2)

    def test_pubmed_split_is_disjoint_and_reconciles(self):
        partitions = {
            ("2020/01/01", "2020/01/04"): (0, 10002),
            ("2020/01/01", "2020/01/02"): (0, 5001),
            ("2020/01/03", "2020/01/04"): (5001, 10002),
        }

        def responder(endpoint, p):
            start_day, end_day = re.search(r"(\d{4}/\d\d/\d\d):(\d{4}/\d\d/\d\d)\[dp\]", p["term"]).groups()
            start, end = partitions[(start_day, end_day)]
            self.assertLessEqual(p["retstart"] + p["retmax"], literature.PUBMED_LIMIT)
            if start == 5001:
                # This exclusion prevents double counting an online-first / print-date match.
                self.assertIn("NOT (2020/01/01:2020/01/02[dp])", p["term"])
            return esearch(end - start, range(start + p["retstart"] + 1, start + p["retstart"] + p["retmax"] + 1))

        self.assertEqual(self.run_literature(FixtureClient(responder)), 0)
        query = self.manifest()["queries"][0]
        self.assertEqual(query["reported_count"], 10002)
        self.assertEqual(query["leaf_reported_count"], 10002)
        self.assertEqual(query["unique_count"], 10002)
        self.assertEqual(query["duplicate_count"], 0)

    def test_pubmed_single_day_saturation_is_not_complete(self):
        self.config["publication_cutoff"] = "2020-01-01"
        self.assertEqual(self.run_literature(FixtureClient(lambda *_: esearch(10001))), 1)
        query = self.manifest()["queries"][0]
        self.assertEqual(query["status"], "partial")
        self.assertEqual(query["reported_count"], 10001)
        self.assertIn("date splitting cannot continue", query["errors"][0]["reason"])

    def test_duplicate_ids_cannot_be_reported_as_complete(self):
        self.assertEqual(self.run_literature(FixtureClient(
            lambda _, p: esearch(2, [1, 1] if p["retmax"] else [])
        )), 1)
        query = self.manifest()["queries"][0]
        self.assertEqual((query["status"], query["returned_count"], query["duplicate_count"]), ("partial", 2, 1))
        self.assertEqual(len(self.rows()), 1)

    def test_openalex_cursor_interrupt_then_resume(self):
        self.config["queries"] = [OPENALEX_QUERY]

        def responder(endpoint, p):
            self.assertEqual(endpoint, literature.OPENALEX)
            self.assertEqual(p["search.title_and_abstract"], "photogranule")
            self.assertEqual(p["filter"], "type:article,from_publication_date:2020-01-01,to_publication_date:2020-01-04")
            if p["cursor"] == "*":
                return oa_page(2, "p2", work(1, pmid=18))
            if p["cursor"] == "p2":
                return oa_page(2, "end", work(2))
            return oa_page(2, None)

        def interrupted(endpoint, p):
            if p["cursor"] != "*":
                raise KeyboardInterrupt
            return responder(endpoint, p)

        self.assertEqual(self.run_literature(FixtureClient(interrupted)), 130)
        self.assertEqual(self.manifest()["queries"][0]["next_cursor"], "p2")
        continued = FixtureClient(responder)
        self.assertEqual(self.run_literature(continued, "--resume"), 0)
        self.assertEqual([p["cursor"] for _, p in continued.requests], ["p2", "end"])
        self.assertEqual(self.rows()[0]["identifiers"], {"doi": ["10.1000/a1"], "openalex": ["W1"], "pmid": ["18"]})
        self.assertEqual(self.rows("metadata.jsonl")[0]["abstract"], "A study")
        self.assertEqual(self.manifest()["queries"][0]["unique_count"], 2)

    def test_europe_pmc_cursor_resume_and_pubmed_overlap(self):
        self.config["queries"] = [PUBMED_QUERY, EUROPE_PMC_QUERY]

        def responder(endpoint, p):
            if endpoint == literature.PUBMED:
                return esearch(1, [18] if p["retmax"] else [])
            self.assertEqual(endpoint, literature.EUROPE_PMC)
            self.assertEqual(p["query"], "(TITLE_ABS:photogranule*) AND FIRST_PDATE:[2020-01-01 TO 2020-01-04]")
            self.assertEqual(p["resultType"], "core")
            if p["cursorMark"] == "*":
                return epmc_page(2, "epmc-2", {"source": "MED", "id": "18", "pmcid": "PMC12",
                                                "doi": "10.1000/A", "title": "A <i>study</i>",
                                                "abstractText": "<p>Results &amp; analysis.</p>", "pubYear": "2020"})
            return epmc_page(2, None, {"source": "PPR", "id": "PPR123", "title": "Preprint"})

        def interrupted(endpoint, p):
            if p.get("cursorMark") == "epmc-2":
                raise KeyboardInterrupt
            return responder(endpoint, p)

        self.assertEqual(self.run_literature(FixtureClient(interrupted)), 130)
        first = self.manifest()
        self.assertEqual(first["queries"][1]["next_cursor"], "epmc-2")
        self.assertEqual(first["queries"][1]["returned_count"], 1)
        self.assertEqual(first["pubmed_europe_pmc_overlap"]["query_status"], "partial")
        restored = FixtureClient(responder)
        self.assertEqual(self.run_literature(restored, "--resume"), 0)
        self.assertEqual([p["cursorMark"] for _, p in restored.requests], ["epmc-2"])
        manifest = self.manifest()
        self.assertEqual(manifest["queries"][1]["unique_count"], 2)
        self.assertEqual(manifest["pubmed_europe_pmc_overlap"]["shared_distinct_pmid_count"], 1)
        self.assertEqual(manifest["pubmed_europe_pmc_overlap"]["query_status"], "complete")
        self.assertEqual(self.rows()[0]["native_id"], "MED:18")
        self.assertEqual(self.rows()[0]["identifiers"],
                         {"doi": ["10.1000/a"], "europe_pmc": ["MED:18"], "pmcid": ["PMC12"], "pmid": ["18"]})
        self.assertEqual(self.rows()[0]["provenance"][0]["pages"], [1])
        metadata = self.rows("metadata.jsonl")
        self.assertEqual(metadata[0]["title"], "A study")
        self.assertEqual(metadata[0]["abstract"], "Results & analysis.")
        self.assertEqual(metadata[0]["source_fields"]["abstract"], "abstractText")
        self.assertEqual(metadata[0]["metadata_provenance"]["page"], 1)
        self.assertIsNone(metadata[1]["abstract"])

    def test_crossref_short_page_with_cursor_completes_after_resume(self):
        self.config["queries"] = [CROSSREF_QUERY]

        def responder(endpoint, p):
            self.assertEqual(endpoint, literature.CROSSREF)
            self.assertEqual(p["filter"], "from-pub-date:2020-01-01,until-pub-date:2020-01-04")
            self.assertEqual(p["query.bibliographic"], "photogranule")
            if p["cursor"] == "*":
                return crossref_page(3, "crossref-2", crossref_work(1), crossref_work(2))
            self.assertEqual(p["cursor"], "crossref-2")
            return crossref_page(3, "unused", crossref_work(3))

        def interrupted(endpoint, p):
            if p["cursor"] != "*":
                raise KeyboardInterrupt
            return responder(endpoint, p)

        with patch.object(literature, "CROSSREF_PAGE", 2):
            self.assertEqual(self.run_literature(FixtureClient(interrupted)), 130)
            self.assertEqual(self.manifest()["queries"][0]["unique_count"], 2)
            restored = FixtureClient(responder)
            self.assertEqual(self.run_literature(restored, "--resume"), 0)
        self.assertEqual([p["cursor"] for _, p in restored.requests], ["crossref-2"])
        query = self.manifest()["queries"][0]
        self.assertEqual((query["reported_count"], query["returned_count"], query["unique_count"]), (3, 3, 3))
        page = query["page_log"][-1]["request"]
        self.assertIsNone(page["next_cursor"])
        self.assertEqual(page["provider_next_cursor"], "unused")
        self.assertEqual(self.rows("metadata.jsonl")[2]["abstract"], "An abstract.")
        self.assertEqual(self.rows("metadata.jsonl")[2]["authors"], ["A Researcher"])

    def test_crossref_duplicates_and_missing_rows_are_partial(self):
        self.config["queries"] = [CROSSREF_QUERY]

        def responder(_, p):
            if p["cursor"] == "*":
                return crossref_page(4, "crossref-2", crossref_work(1), crossref_work(2))
            return crossref_page(4, None, crossref_work(2))

        with patch.object(literature, "CROSSREF_PAGE", 2):
            self.assertEqual(self.run_literature(FixtureClient(responder)), 1)
        query = self.manifest()["queries"][0]
        self.assertEqual(query["status"], "partial")
        self.assertEqual((query["reported_count"], query["returned_count"], query["unique_count"]), (4, 3, 2))
        self.assertEqual(query["duplicate_count"], 1)
        self.assertIn("counts do not reconcile", query["errors"][0]["reason"])

    def test_europe_pmc_changed_reported_count_leaves_previous_page_resumable(self):
        self.config["queries"] = [EUROPE_PMC_QUERY]

        def responder(_, p):
            if p["cursorMark"] == "*":
                return epmc_page(2, "epmc-2", {"source": "MED", "id": "18"})
            return epmc_page(3, None, {"source": "MED", "id": "19"})

        self.assertEqual(self.run_literature(FixtureClient(responder)), 1)
        query = self.manifest()["queries"][0]
        self.assertEqual(query["reported_count"], 2)
        self.assertEqual(query["returned_count"], 1)
        self.assertEqual(query["next_cursor"], "epmc-2")
        self.assertIn("count changed", query["errors"][0]["reason"])

    def test_crossref_filter_only_query_is_reproducible(self):
        self.config["queries"] = [{**CROSSREF_QUERY, "params": {"filter": "doi:10.1000/a1"}}]
        client = FixtureClient(lambda _, p: crossref_page(1, "unused", crossref_work(1)))
        self.assertEqual(self.run_literature(client, "--database", "crossref", "--metadata"), 0)
        self.assertEqual(len(client.requests), 1)
        self.assertEqual(client.requests[0][1]["filter"],
                         "doi:10.1000/a1,from-pub-date:2020-01-01,until-pub-date:2020-01-04")

    def test_pubmed_metadata_progress_is_separate_and_resumes(self):
        def responder(endpoint, p):
            if endpoint == literature.PUBMED:
                return esearch(2, [11, 12] if p["retmax"] else [])
            pmid = p["id"].split(",")[0]
            return ET.fromstring(f"""
                <PubmedArticleSet><PubmedArticle><MedlineCitation>
                    <PMID>{pmid}</PMID><Article>
                    <ArticleTitle>A <i>study</i></ArticleTitle>
                    <Abstract><AbstractText Label="METHOD">Some <i>results</i>.</AbstractText></Abstract>
                    <Journal><JournalIssue><PubDate><MedlineDate>2015 Winter</MedlineDate></PubDate>
                    </JournalIssue></Journal>
                    </Article></MedlineCitation>
                    <PubmedData><ArticleIdList><ArticleId IdType="doi">10.1000/{pmid}</ArticleId></ArticleIdList></PubmedData>
                </PubmedArticle></PubmedArticleSet>
                """)

        self.assertEqual(self.run_literature(FixtureClient(responder), "--metadata"), 1)
        self.assertEqual(self.manifest()["status"], "complete")
        self.assertEqual(self.manifest()["pubmed_metadata"]["status"], "partial")
        self.assertEqual(self.manifest()["pubmed_metadata"]["available_count"], 1)
        continued = FixtureClient(responder)
        self.assertEqual(self.run_literature(continued, "--resume", "--metadata"), 0)
        self.assertEqual(continued.requests, [(literature.EFETCH, {"db": "pubmed", "retmode": "xml", "id": "12"})])
        self.assertEqual(self.manifest()["pubmed_metadata"]["status"], "complete")
        self.assertEqual(self.rows()[0]["identifiers"], {"doi": ["10.1000/11"], "pmid": ["11"]})
        self.assertEqual(self.rows("metadata.jsonl")[0]["title"], "A study")
        self.assertEqual(self.rows("metadata.jsonl")[0]["abstract"], "METHOD: Some results.")
        self.assertEqual(self.rows("metadata.jsonl")[0]["year"], 2015)

    def test_calibration_pending_allows_dry_run_only(self):
        self.config.update(calibration_status="pending", publication_cutoff=None)
        no_calls = FixtureClient(lambda *_: self.fail("unexpected network request"))
        self.assertEqual(self.run_literature(no_calls, "--dry-run"), 0)
        self.assertEqual(self.run_literature(no_calls), 2)
        self.assertFalse(self.output.exists())

    def test_absent_openalex_key_is_resumable(self):
        self.config["queries"] = [OPENALEX_QUERY]
        client = literature.Client(env={}, opener=lambda *_: self.fail("unexpected network request"))
        self.assertEqual(self.run_literature(client), 1)
        query = self.manifest()["queries"][0]
        self.assertEqual(query["status"], "partial")
        self.assertEqual(query["unique_count"], 0)
        self.assertIn("OPENALEX_API_KEY", query["errors"][0]["reason"])

    def test_long_retry_after_persists_over_resume(self):
        self.config["queries"] = [OPENALEX_QUERY, {**OPENALEX_QUERY, "id": "OPENALEX-SECOND"}]
        requests = []

        def opener(request, timeout):
            requests.append(request)
            raise HTTPError(request.full_url, 429, "Too Many Requests", {"Retry-After": "3600"}, None)

        client = literature.Client(env={"OPENALEX_API_KEY": "secret"}, opener=opener,
                                   sleep=lambda *_: self.fail("unexpected sleep"))
        self.assertEqual(self.run_literature(client), 1)
        self.assertEqual(len(requests), 1)
        errors = self.manifest()["queries"][0]["errors"]
        self.assertIn("HTTP 429", errors[0]["reason"])
        self.assertIsNotNone(errors[0]["retry_not_before"])
        self.assertEqual(errors[0]["last_attempt"]["params"]["cursor"], "*")
        client = literature.Client(env={"OPENALEX_API_KEY": "secret"},
                                   opener=lambda *_: self.fail("unexpected network request"))
        self.assertEqual(self.run_literature(client, "--resume"), 1)
        self.assertEqual(self.manifest()["queries"][0]["errors"], errors)


class ClientTest(unittest.TestCase):
    def test_crossref_and_europe_pmc_access_without_credentials(self):
        calls = []

        def opener(request, timeout):
            calls.append(request)
            return io.BytesIO(b'{}')

        client = literature.Client(opener=opener, env={"NCBI_API_KEY": "secret", "NCBI_EMAIL": "ncbi@example.test"})
        client.get(literature.CROSSREF, {"rows": 100})
        client.get(literature.EUROPE_PMC, {"query": "TITLE:survey"})
        self.assertEqual([parse_qs(urlsplit(req.full_url).query) for req in calls],
                         [{"rows": ["100"]}, {"query": ["TITLE:survey"]}])
        self.assertTrue(all(req.get_header("Authorization") is None for req in calls))

    def test_crossref_lookup_keeps_doi_provenance_and_references(self):
        row = {**crossref_work(1), "reference": [{"DOI": "10.1000/a2"}, {"unstructured": "Reference 2"}]}
        client = FixtureClient(lambda *_: {"status": "ok", "message": row})
        record = literature.lookup_crossref_doi(client, "https://doi.org/10.1000/A1")
        self.assertEqual(client.requests, [(literature.CROSSREF + "/10.1000/a1", {})])
        self.assertEqual(record["identifiers"], {"doi": "10.1000/a1"})
        self.assertEqual(record["references"], row["reference"])
        with self.assertRaisesRegex(literature.RetrievalError, "mismatched"):
            literature.lookup_crossref_doi(client, "10.1000/a2")

    def test_retry_after_then_success_no_key_in_url(self):
        calls = []

        def opener(request, timeout):
            calls.append(request)
            if len(calls) == 1:
                raise HTTPError(request.full_url, 429, "Too Many Requests", {"Retry-After": "9"}, None)
            return io.BytesIO(b'{"meta": {}}')

        sleeps = []
        client = literature.Client(opener=opener, sleep=sleeps.append, env={"OPENALEX_API_KEY": "secret"})
        self.assertEqual(client.get(literature.OPENALEX, {"cursor": "*"}), {"meta": {}})
        self.assertEqual(sleeps[0], 9)
        self.assertNotIn("secret", calls[0].full_url)
        self.assertEqual(calls[0].get_header("Authorization"), "Bearer secret")

    def test_http_date_retry_after(self):
        stamp = datetime(2026, 12, 2, 0, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(literature.retry_after("Wed, 02 Dec 2026 00:01:10 GMT", stamp), 70)
        self.assertIsNone(literature.retry_after("not a rate limit"))

    def test_long_pubmed_request_uses_post(self):
        requests = []

        def opener(request, timeout):
            requests.append(request)
            return io.BytesIO(b'{}')

        client = literature.Client(env={}, opener=opener)
        client.get(literature.PUBMED, {"term": "a" * 2000, "retmode": "json"})
        self.assertEqual(requests[0].get_method(), "POST")
        self.assertEqual(requests[0].full_url, literature.PUBMED)
        self.assertIn(b"retmode=json", requests[0].data)

    def test_id_normalization(self):
        self.assertEqual(literature.normalize_doi("HTTPS://DX.DOI.ORG/10.0001%2FABc "), "10.0001/abc")
        self.assertEqual(literature.normalize_pmid("https://pubmed.ncbi.nlm.nih.gov/01234/"), "1234")
        self.assertEqual(literature.normalize_openalex("https://api.openalex.org/works/w123"), "W123")
        self.assertEqual(literature.normalize_pmcid("https://pmc.ncbi.nlm.nih.gov/articles/PMC123/"), "PMC123")
        self.assertIsNone(literature.normalize_doi("not a doi"))


if __name__ == "__main__":
    unittest.main()
