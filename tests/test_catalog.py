import contextlib
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import catalog
import literature
from literature import SCHEMA_VERSION


def discovery(database, native_id, ids, *qids):
    return {"database": database, "native_id": native_id, "identifiers": ids,
            "provenance": [{"query_id": qid, "pages": [1], "partitions": []} for qid in qids or (database,)]}


def citation(entry, *, seed="SRC-001", direction="backward", service="Europe PMC REST", source="MED", **fields):
    return {"seed": seed, "direction": direction, "service": service,
            "retrieved_utc": "2026-12-02T16:30:01+00:00", "cutoff": "2026-12-02",
            "local_raw": "lookup.json", "entry": entry, "source": source, **fields}


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.base = self.root / "register.md"
        self.output = self.root / "proposal.md"
        self.initial = {
            "protocol": "PROTO-001", "publication_cutoff": None,
            "counts": {"candidates": 1, "publications": 0, "observations": 0, "studies": 0},
            "stages": {"v0.3": {"search_complete": False}},
            "candidates": [{"id": "CAN-007", "doi": "10.1000/a", "stage": "v0.3", "status": "deferred",
                            "discovery": [{"method": "seed"}], "assessments": [{"note": "leave unchanged"}]}],
            "publications": [], "studies": [], "observations": [],
        }
        catalog.write_proposal(self.base, self.initial)

    def bundle(self, name, rows, *, metadata=(), stage="v0.3", status="complete", cutoff="2026-12-02"):
        directory = self.root / name
        directory.mkdir()
        queries = {}
        for row in rows:
            for provenance in row["provenance"]:
                qid = provenance["query_id"]
                query = queries.setdefault(qid, {"query": {"id": qid, "database": row["database"], "stage": stage},
                                                 "status": status, "unique_count": 0, "duplicate_count": 0,
                                                 "returned_count": 0, "reported_count": 0})
                for key in ("reported_count", "unique_count", "returned_count"):
                    query[key] += 1
        if not queries:
            queries["pubmed"] = {"query": {"id": "pubmed", "database": "pubmed", "stage": stage},
                                 "status": status, "unique_count": 0, "duplicate_count": 0,
                                 "returned_count": 0, "reported_count": 0}
        if status != "complete":
            for query in queries.values():
                query["reported_count"] += 1
        for query in queries.values():
            query["page_log"] = ([{"page": 1, "returned_count": query["returned_count"]}]
                                 if query["returned_count"] else [])
            query["pages"] = len(query["page_log"])
        files = {}
        for name, items in (("records.jsonl", rows), ("metadata.jsonl", metadata)):
            raw = "".join(json.dumps(item) + "\n" for item in items).encode("utf-8")
            (directory / name).write_bytes(raw)
            files[name] = {"sha256": hashlib.sha256(raw).hexdigest(), "rows": len(items)}
        manifest = {"schema_version": SCHEMA_VERSION, "protocol": "PROTO-001", "stage": stage,
                    "publication_cutoff": cutoff, "status": "complete" if status == "complete" else "partial",
                    "queries": list(queries.values()), "discovery_count": len(rows), "files": files}
        (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return directory

    def run_catalog(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return catalog.main([str(arg) for arg in args])

    def citations(self, name, rows):
        path = self.root / name
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def test_adjudicated_duplicate_and_doi_alias_stay_stable(self):
        self.initial['candidates'].append({
            'id': 'CAN-008', 'doi': '10.1000/a', 'stage': 'v0.3', 'status': 'duplicate',
            'duplicate_of': 'CAN-007', 'discovery': [], 'assessments': []})
        self.initial['counts']['candidates'] = 2
        self.initial['doi_aliases'] = {'10.1000/old': '10.1000/a'}
        catalog.write_proposal(self.base, self.initial)
        directory = self.bundle('aliases', [discovery('crossref', '10.1000/old', {'doi': ['10.1000/old']})])
        self.assertEqual(self.run_catalog('--input', directory, '--register', self.base, '--output', self.output), 0)
        result = catalog.load_register(self.output)
        self.assertEqual(len(result['candidates']), 2)
        self.assertEqual(result['import_log'][0]['discovery_to_candidate'][0]['candidate'], 'CAN-007')
        self.assertEqual(result['identity_conflicts'], [])
        self.assertEqual(result['candidates'][1]['status'], 'duplicate')

    def test_exact_identity_merges_seeds_and_retains_discovery_provenance(self):
        rows = [
            discovery("europe_pmc", "MED:22", {"doi": ["https://doi.org/10.1000/A"], "pmid": ["22"]}, "EPMC-A", "EPMC-B"),
            discovery("pubmed", "22", {"pmid": ["22"]}),
            discovery("crossref", "10.1000/b", {"doi": ["10.1000/b"]}),
        ]
        metadata = [{"database": "pubmed", "native_id": "22", "title": "Title", "abstract": "Private abstract"}]
        directory = self.bundle("search", rows, metadata=metadata, status="partial")
        flags = ("--input", directory, "--output", self.output, "--stage", "v0.3.2")
        original = self.base.read_bytes()
        self.assertEqual(self.run_catalog(*flags, "--register", self.base), 0)
        self.assertEqual(self.base.read_bytes(), original)
        result = catalog.load_register(self.output)
        seed, added = result["candidates"]
        self.assertEqual((seed["id"], seed["stage"], seed["status"]), ("CAN-007", "v0.3", "deferred"))
        self.assertEqual(seed["assessments"], [{"note": "leave unchanged"}])
        self.assertEqual((added["id"], added["stage"], added["status"]), ("CAN-008", "v0.3.2", "pending"))
        self.assertEqual(seed["identifiers"], {"doi": ["10.1000/a", "https://doi.org/10.1000/A"], "pmid": ["22"]})
        self.assertEqual(seed["discovery"][1]["provenance"], rows[0]["provenance"])
        self.assertEqual(seed["discovery"][1]["identifiers"], rows[0]["identifiers"])
        self.assertEqual(seed["discovery"][2]["screening_metadata"]["row"], 1)
        self.assertTrue(seed["discovery"][2]["screening_metadata"]["abstract_available"])
        self.assertNotIn("Private abstract", self.output.read_text(encoding="utf-8"))
        self.assertEqual(result["counts"]["candidates"], 2)
        self.assertFalse(result["stages"]["v0.3"]["search_complete"])
        self.assertEqual(result["publication_cutoff"], "2026-12-02")
        imported = result["import_log"][0]
        self.assertEqual((imported["status"], imported["discovery_count"], imported["mapped_candidate_count"]),
                         ("partial", 3, 2))
        self.assertEqual([pair["candidate"] for pair in imported["discovery_to_candidate"]],
                         ["CAN-008", "CAN-007", "CAN-007"])
        first = self.output.read_bytes()
        self.assertEqual(self.run_catalog(*flags), 0)
        self.assertEqual(self.output.read_bytes(), first)

    def test_bridge_with_conflicting_dois_is_not_merged(self):
        rows = [
            discovery("europe_pmc", "MED:22", {"doi": ["10.1000/a"], "pmid": ["22"]}),
            discovery("pubmed", "22", {"pmid": ["22"], "pmcid": ["PMC33"]}),
            discovery("europe_pmc", "PMC:PMC33", {"doi": ["10.1000/b"], "pmcid": ["PMC33"]}),
            discovery("crossref", "10.1000/b", {"doi": ["10.1000/b"]}),
        ]
        result = catalog.propose(self.initial, [catalog.read_bundle(self.bundle("search", rows))])
        self.assertEqual(len(result["candidates"]), 3)
        self.assertEqual(len(result["identity_conflicts"]), 1)
        conflict = result["identity_conflicts"][0]
        self.assertEqual(conflict["reason"], "conflicting DOI values")
        self.assertEqual(conflict["candidates"], ["CAN-007", "CAN-008", "CAN-009"])
        self.assertEqual(conflict["identifiers"], [
            {"kind": "doi", "value": "10.1000/a"}, {"kind": "doi", "value": "10.1000/b"},
            {"kind": "pmcid", "value": "PMC33"}, {"kind": "pmid", "value": "22"},
        ])

    def test_multiple_stages_keep_candidate_ids_and_queue_assignment(self):
        first = catalog.read_bundle(self.bundle("earlier", [discovery("pubmed", "4", {"pmid": ["4"]})]))
        second = catalog.read_bundle(self.bundle("later", [
            discovery("europe_pmc", "MED:4", {"pmid": ["4"]}),
            discovery("europe_pmc", "PPR:PPR4", {"europe_pmc": ["PPR:PPR4"], "doi": ["10.1000/c"]}),
        ], stage="v0.3.1"))
        result = catalog.propose(self.initial, [second, first])
        self.assertEqual(result, catalog.propose(self.initial, [first, second]))
        self.assertEqual(result, catalog.propose(catalog.propose(self.initial, [first]), [second]))
        self.assertEqual([candidate["stage"] for candidate in result["candidates"]], ["v0.3", "v0.3", "v0.3.1"])

    def test_existing_distinct_candidate_ids_are_not_collapsed(self):
        base = deepcopy(self.initial)
        base["candidates"].append({"id": "CAN-035", "doi": "10.1000/a", "stage": "v0.3.1", "status": "included",
                                   "discovery": [{"method": "seed"}]})
        rows = [discovery("crossref", "10.1000/a", {"doi": ["10.1000/a"]})]
        result = catalog.propose(base, [catalog.read_bundle(self.bundle("duplicates", rows))])
        self.assertEqual([c["id"] for c in result["candidates"]], ["CAN-007", "CAN-035", "CAN-036"])
        self.assertEqual(result["candidates"][1]["status"], "included")
        self.assertEqual(result["identity_conflicts"][0]["reason"], "multiple existing candidate IDs")

    def test_replayed_native_record_keeps_its_id_when_provider_changes_doi(self):
        first = catalog.read_bundle(self.bundle("first", [
            discovery("europe_pmc", "PPR:PPR1", {"doi": ["10.1000/b"]}),
        ]))
        later = catalog.read_bundle(self.bundle("later", [
            discovery("europe_pmc", "PPR:PPR1", {"doi": ["10.1000/c"]}),
        ]))
        result = catalog.propose(catalog.propose(self.initial, [first]), [later])
        self.assertEqual(len(result["candidates"]), 2)
        self.assertEqual(result["candidates"][1]["identifiers"]["doi"], ["10.1000/b", "10.1000/c"])
        self.assertEqual(result["identity_conflicts"][0]["candidates"], ["CAN-008"])
        self.assertEqual(result["import_log"][1]["discovery_to_candidate"][0]["candidate"], "CAN-008")

    def test_sha_and_query_count_mismatch_are_rejected(self):
        directory = self.bundle("search", [discovery("pubmed", "11", {"pmid": ["11"]})])
        records = directory / "records.jsonl"
        before = records.read_bytes()
        records.write_bytes(before + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            catalog.read_bundle(directory)
        records.write_bytes(before)
        path = directory / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["queries"][0].update(unique_count=2, returned_count=2, reported_count=2)
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "manifest counts"):
            catalog.read_bundle(directory)
        self.assertEqual(self.run_catalog("--input", directory, "--output", self.output, "--register", self.base), 1)
        self.assertFalse(self.output.exists())

    def test_stage_cutoff_mismatch_and_authoritative_output_are_rejected(self):
        first = catalog.read_bundle(self.bundle("earlier", [], cutoff="2026-12-01"))
        directory = self.bundle("later", [])
        second = catalog.read_bundle(directory)
        with self.assertRaisesRegex(ValueError, "cutoffs differ"):
            catalog.propose(self.initial, [first, second])
        self.assertEqual(self.run_catalog("--input", directory, "--output", catalog.AUTHORITY), 1)

    def test_imports_a_real_export_from_the_retrieval_pipeline(self):
        protocol = self.root / "protocol.json"
        protocol.write_text(json.dumps({
            "protocol": "PROTO-001", "calibration_status": "complete",
            "publication_cutoff": "2026-12-02", "earliest_publication_date": "2020-01-01",
            "queries": [
                {"id": "PUBMED", "stage": "v0.3", "database": "pubmed", "term": "example[tiab]"},
                {"id": "EPMC", "stage": "v0.3", "database": "europe_pmc", "term": "TITLE_ABS:example"},
            ],
        }), encoding="utf-8")
        export = self.root / "export"

        class Fixture:
            def get(self, endpoint, params):
                if endpoint == literature.PUBMED:
                    return {"esearchresult": {"count": "1", "idlist": ["4"] if params["retmax"] else []}}
                return {"hitCount": 1, "resultList": {"result": [
                    {"source": "MED", "id": "4", "doi": "10.1000/a", "abstractText": "A study."},
                ]}}

        with contextlib.redirect_stdout(io.StringIO()):
            result = literature.main(["--protocol", str(protocol), "--stage", "v0.3", "--output-dir", str(export)],
                                     client=Fixture())
        self.assertEqual(result, 0)
        bundle = catalog.read_bundle(export)
        proposed = catalog.propose(self.initial, [bundle])
        self.assertEqual(proposed["counts"]["candidates"], 1)
        self.assertEqual(proposed["import_log"][0]["status"], "complete")
        self.assertEqual(proposed["import_log"][0]["mapped_candidate_count"], 1)
        self.assertEqual(proposed["import_log"][0]["discovery_count"], 2)

    def test_alias_lookup_routes_keep_both_edges_for_one_target(self):
        target = citation(1, source_id="22", pmid="22")
        rows = [dict(target, seed_route=route, seed_doi=doi) for route, doi in
                [("publisher", "10.1000/a"), ("jstor-alias", "10.1000/b")]]
        path = self.citations("routes.jsonl", rows)
        self.assertEqual(self.run_catalog("--citation-input", path, "--output", self.output,
                                          "--register", self.base), 0)
        result = catalog.load_register(self.output)
        log, = result["citation_import_log"]
        self.assertEqual((log["unique_edge_count"], log["mapped_candidate_count"]), (2, 1))
        routes = [(s["seed_route"], s["seed_doi"]) for c in result["candidates"]
                  for s in c["discovery"] if s.get("method") == "citation traversal"]
        self.assertCountEqual(routes, [(r["seed_route"], r["seed_doi"]) for r in rows])

    def test_repeated_bibliography_positions_preserve_one_candidate(self):
        target = citation(1, source_id="22", pmid="22", direction="backward")
        rows = [dict(target, entry=i, citation_occurrence=i) for i in (50, 51)]
        path = self.citations("positions.jsonl", rows)
        bundle = catalog.read_citations(path)
        result = catalog.propose(self.initial, [], [bundle])
        log, = result["citation_import_log"]
        self.assertEqual((log["unique_edge_count"], log["mapped_candidate_count"]), (2, 1))
        positions = [s["citation_occurrence"] for c in result["candidates"]
                     for s in c["discovery"] if s.get("method") == "citation traversal"]
        self.assertCountEqual(positions, [50, 51])

    def test_citation_only_preserves_seed_stage_assessment_and_edge_provenance(self):
        rows = [
            citation(1, source_id="22", doi="https://doi.org/10.1000/A", pmid="22",
                     title="Seed publication", year=2023, abstract="Do not copy this abstract"),
            citation(2, seed="SRC-002", direction="forward", source_id="22", pmid="22"),
            citation(3, source_id="33", doi="10.1000/b"),
        ]
        path = self.citations("citations.jsonl", rows)
        flags = ("--citation-input", path, "--output", self.output, "--stage", "v0.3.2")
        before = self.base.read_bytes()
        self.assertEqual(self.run_catalog(*flags, "--register", self.base), 0)
        self.assertEqual(self.base.read_bytes(), before)
        result = catalog.load_register(self.output)
        seed, added = result["candidates"]
        self.assertEqual((seed["id"], seed["stage"], seed["status"]), ("CAN-007", "v0.3", "deferred"))
        self.assertEqual(seed["assessments"], [{"note": "leave unchanged"}])
        self.assertEqual((added["id"], added["stage"], added["status"], added["assessments"]),
                         ("CAN-008", "v0.3.2", "pending", []))
        imported = result["citation_import_log"][0]
        self.assertEqual((imported["edge_count"], imported["unique_edge_count"], imported["mapped_candidate_count"]),
                         (3, 3, 2))
        self.assertEqual(sum(r["edge_count"] for r in imported["lookup_counts"]), 3)
        self.assertEqual({r["input_row"] for r in imported["edge_to_candidate"]}, {1, 2, 3})
        by_row = {s["input_row"]: s for s in seed["discovery"] if s["method"] == "citation traversal"}
        self.assertEqual(by_row[1]["title"], "Seed publication")
        for i in (0, 1):
            source = by_row[i+1]
            for key in ("seed", "direction", "service", "retrieved_utc", "source", "source_id", "local_raw", "entry"):
                self.assertEqual(source[key], rows[i][key])
            self.assertEqual(source["publication_cutoff"], rows[i]["cutoff"])
            self.assertEqual(source["edge_sha256"], catalog.citation_key(rows[i]))
            self.assertNotIn("database", source)
            self.assertNotIn("provenance", source)
        self.assertEqual(result["import_log"], [])
        self.assertEqual(result["publication_cutoff"], "2026-12-02")
        self.assertFalse(result["stages"]["v0.3"]["search_complete"])
        proposal = self.output.read_bytes()
        self.assertNotIn(b"Do not copy this abstract", proposal)
        self.assertEqual(self.run_catalog(*flags), 0)
        self.assertEqual(self.output.read_bytes(), proposal)

    def test_citations_and_formal_search_overlap_and_keep_native_ids(self):
        search = catalog.read_bundle(self.bundle("formal", [
            discovery("europe_pmc", "PPR:PPR303", {"europe_pmc": ["PPR:PPR303"], "doi": ["10.1000/b"]}),
            discovery("pubmed", "12", {"pmid": ["12"]}),
        ]))
        rows = [
            citation(17, source_id="ppr303", source="ppr", doi="10.1000/B"),
            citation(22, source_id="12", pmid="12"),
            citation(23, source_id="PPR303", source="PPR", seed="SRC-003"),
        ]
        result = catalog.propose(catalog.propose(self.initial, [search]), [], [
            catalog.read_citations(self.citations("citations.jsonl", rows)),
        ])
        self.assertEqual(result["counts"]["candidates"], 3)
        formal = {r["native_id"]: r["candidate"] for r in result["import_log"][0]["discovery_to_candidate"]}
        found = {r["input_row"]: r["candidate"] for r in result["citation_import_log"][0]["edge_to_candidate"]}
        self.assertEqual((found[1], found[2], found[3]),
                         (formal["PPR:PPR303"], formal["12"], formal["PPR:PPR303"]))

    def test_conflicting_doi_in_citation_does_not_merge_formal_candidate(self):
        formal = catalog.read_bundle(self.bundle("formal", [
            discovery("pubmed", "22", {"pmid": ["22"], "doi": ["10.1000/a"]}),
        ]))
        edges = catalog.read_citations(self.citations("citations.jsonl", [
            citation(1, source_id="22", pmid="22", doi="10.1000/b"),
        ]))
        result = catalog.propose(self.initial, [formal], [edges])
        self.assertEqual([r["id"] for r in result["candidates"]], ["CAN-007", "CAN-008"])
        self.assertEqual(result["import_log"][0]["discovery_to_candidate"][0]["candidate"], "CAN-007")
        self.assertEqual(result["citation_import_log"][0]["edge_to_candidate"][0]["candidate"], "CAN-008")
        self.assertEqual(result["identity_conflicts"][0]["reason"], "conflicting DOI values")
        self.assertEqual(result["identity_conflicts"][0]["candidates"], ["CAN-007", "CAN-008"])

    def test_title_and_bibliography_labels_are_not_publication_identifiers(self):
        rows = [
            citation(1, service="PMC published bibliography", source="PMC bibliography item", source_id="b1", title="A title"),
            citation(2, seed="SRC-002", service="PMC published bibliography", source="PMC bibliography item",
                     source_id="b1", title="A title"),
            citation(3, service="Crossref REST", source="Crossref deposited reference", title="A title"),
        ]
        path = self.citations("citations.jsonl", rows)
        result = catalog.propose(self.initial, [], [catalog.read_citations(path)])
        self.assertEqual(result["counts"]["candidates"], 4)
        id_by_edge = {r["edge_sha256"]: r["candidate"] for r in result["citation_import_log"][0]["edge_to_candidate"]}
        self.assertEqual(len(id_by_edge), 3)
        self.assertEqual(len(set(id_by_edge.values())), 3)
        rows[:2] = [dict(r, entry=r["entry"] + 20, retrieved_utc="2026-12-02T18:01:00Z") for r in rows[:2]]
        reordered = self.citations("reretrieved.jsonl", list(reversed(rows)))
        replay = catalog.propose(result, [], [catalog.read_citations(reordered)])
        self.assertEqual(replay["counts"]["candidates"], 4)
        self.assertEqual({r["edge_sha256"]: r["candidate"] for r in replay["citation_import_log"][1]["edge_to_candidate"]},
                         id_by_edge)

    def test_citation_validation_and_mixed_cutoffs(self):
        duplicated = [citation(1, source_id="22"), citation(2, source_id="22")]
        with self.assertRaisesRegex(ValueError, "duplicate citation edge"):
            catalog.read_citations(self.citations("duplicate.jsonl", duplicated))
        with self.assertRaisesRegex(ValueError, "UTC retrieval"):
            catalog.read_citations(self.citations("not-utc.jsonl", [citation(1, retrieved_utc="2026-12-02T14:00:00+02:00")]))
        formal = catalog.read_bundle(self.bundle("formal", [], cutoff="2026-12-01"))
        path = self.citations("citations.jsonl", [citation(1)])
        with self.assertRaisesRegex(ValueError, "cutoffs differ"):
            catalog.propose(self.initial, [formal], [catalog.read_citations(path)])
        self.assertEqual(self.run_catalog("--citation-input", path, "--output", catalog.AUTHORITY), 1)


if __name__ == "__main__":
    unittest.main()
