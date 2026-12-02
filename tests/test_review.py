import copy
import json
from pathlib import Path
import tempfile
import unittest

import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "research").mkdir()
        self.data = {
            "protocol": "PROTO-001", "publication_cutoff": None,
            "counts": {"candidates": 1, "publications": 2, "studies": 0, "observations": 0},
            "stages": {"v0.3": {}},
            "candidates": [{"id": "CAN-001", "stage": "v0.3", "status": "pending",
                            "publication": "SRC-001", "discovery": [{"method": "test fixture"}]}],
            "publications": [{"id": rid, "status": "pending"} for rid in ("SRC-001", "SRC-002")],
            "studies": [], "observations": [],
        }
        for pub in self.data["publications"]:
            (self.root / "research" / (pub["id"] + ".md")).write_text("# Source\n", encoding="utf-8")
        (self.root / "edition.json").write_text('{"edition":"v0.3"}', encoding="utf-8")

    def save(self):
        (self.root / "research/records.md").write_text("# Register\n\n```json review\n" + json.dumps(self.data) + "\n```\n", encoding="utf-8")

    def observation(self):
        self.data["studies"] = [{"id": "STU-001", "publications": ["SRC-001"]}]
        self.data["observations"] = [{"id": "OBS-001", "publication": "SRC-001", "study": "STU-001", "status": "pending", "stage": "v0.3",
                                       **{k: {"value": "not reported"} for k in review.FIELDS}}]
        self.data["counts"].update(studies=1, observations=1)

    def test_pending_builds_but_cannot_release(self):
        self.save()
        summary = review.generate(self.root)
        self.assertEqual(summary["approved_observation_series"], 0)
        with self.assertRaisesRegex(ValueError, "blocked"):
            review.validate(self.root, release=True)

    def test_duplicate_and_counts(self):
        self.data["candidates"].append(copy.deepcopy(self.data["candidates"][0]))
        self.save()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            review.validate(self.root)
        self.data["candidates"].pop()
        self.data["counts"]["candidates"] = 3
        self.save()
        with self.assertRaisesRegex(ValueError, "reconcile"):
            review.validate(self.root)

    def test_partial_source_only_contributes_independently_verified_series(self):
        self.observation()
        publication = self.data["publications"][0]
        publication.update(status="partial", extractor="B", s1=["answer"] * 6,
                           citation="Paper", canonical_url="https://example.org/paper",
                           version="published", peer_review="reviewed", access="partial", data_reuse="unclear",
                           verification={"reviewer": "A", "date": "2026-12-02", "record": "report",
                                         "evidence_locations": ["Table 1"], "approved_series": ["OBS-001"]})
        self.data["observations"][0]["status"] = "approved"
        self.save()
        summary = review.generate(self.root)
        self.assertEqual((summary["approved_publications"], summary["approved_observation_series"]), (0, 1))
        publication["verification"]["approved_series"] = ["OBS-002"]
        self.save()
        with self.assertRaisesRegex(ValueError, "exactly the approved series"):
            review.validate(self.root)

    def test_citation_import_reconciles_row_and_lookup(self):
        lookup = {"seed": "SRC-001", "direction": "backward", "service": "Crossref REST"}
        self.data["publication_cutoff"] = "2026-12-02"
        self.data["candidates"][0]["discovery"] = [{
            **lookup, "method": "citation traversal", "edge_sha256": "edge", "input_sha256": "bundle",
            "publication_cutoff": "2026-12-02", "input_row": 1,
        }]
        row = {"edge_sha256": "edge", "input_row": 1, "candidate": "CAN-001"}
        count = {**lookup, "edge_count": 1}
        self.data["citation_import_log"] = [{
            "input_sha256": "bundle", "candidate_stage": "v0.3", "publication_cutoff": "2026-12-02",
            "edge_count": 1, "unique_edge_count": 1, "mapped_candidate_count": 1,
            "edge_to_candidate": [row], "lookup_counts": [count],
        }]
        self.save()
        review.validate(self.root)
        row["input_row"] = 2
        self.save()
        with self.assertRaisesRegex(ValueError, "candidate provenance"):
            review.validate(self.root)
        row["input_row"] = 1
        count["direction"] = "forward"
        self.save()
        with self.assertRaisesRegex(ValueError, "lookup counts"):
            review.validate(self.root)

    def test_missingness_and_positive_locator(self):
        self.observation()
        self.save()
        review.validate(self.root)
        self.data["observations"][0]["breakup"] = {"value": "observed"}
        self.save()
        with self.assertRaisesRegex(ValueError, "evidence location"):
            review.validate(self.root)

    def test_nested_assay_requires_an_acyclic_parent_link(self):
        self.observation()
        nested = {"id": "STU-002", "publications": ["SRC-001"], "parent_study": "STU-001"}
        self.data["studies"].append(nested)
        self.data["counts"]["studies"] = 2
        self.save()
        review.validate(self.root)
        nested["parent_study"] = "STU-003"
        self.save()
        with self.assertRaisesRegex(ValueError, "unknown parent study"):
            review.validate(self.root)
        nested["parent_study"] = "STU-001"
        self.data["studies"][0]["parent_study"] = "STU-002"
        self.save()
        with self.assertRaisesRegex(ValueError, "Cyclic parent study"):
            review.validate(self.root)

    def test_relationship(self):
        self.observation()
        self.data["observations"][0]["publication"] = "SRC-002"
        self.save()
        with self.assertRaisesRegex(ValueError, "does not belong"):
            review.validate(self.root)

    def test_candidate_version_relationships(self):
        candidate = self.data['candidates'][0]
        candidate['evidence_family_anchor'] = 'CAN-999'
        self.save()
        with self.assertRaisesRegex(ValueError, 'Unknown evidence family'):
            review.validate(self.root)
        candidate['evidence_family_anchor'] = 'CAN-001'
        candidate['related_candidates'] = [{'candidate': 'CAN-999', 'relation': 'shared figures', 'record': 'identity.md'}]
        self.save()
        with self.assertRaisesRegex(ValueError, 'Invalid related candidate'):
            review.validate(self.root)
        self.data['candidates'].append({'id': 'CAN-002', 'stage': 'v0.3', 'status': 'pending', 'discovery': [{'method': 'fixture'}]})
        self.data['counts']['candidates'] = 2
        candidate['related_candidates'][0]['candidate'] = 'CAN-002'
        self.save()
        review.validate(self.root)

    def test_duplicate_cycle_is_rejected(self):
        first = self.data['candidates'][0]
        first.update(status='duplicate', duplicate_of='CAN-002', reason='identity fixture',
                     decision_stage='identity', assessments=[{'reviewer': name, 'decision': 'duplicate', 'date': '2026-12-02'} for name in ('A','B')])
        second = copy.deepcopy(first)
        second.update(id='CAN-002', duplicate_of='CAN-001')
        self.data['candidates'].append(second)
        self.data['counts']['candidates'] = 2
        self.save()
        with self.assertRaisesRegex(ValueError, 'Cyclic duplicate'):
            review.validate(self.root)
        second['status'] = 'pending'
        second.pop('duplicate_of')
        self.save()
        review.validate(self.root)

    def test_approval_requires_independent_review(self):
        self.data["publications"][0].update(status="approved", extractor="A", verification={"reviewer": "A"})
        self.save()
        with self.assertRaisesRegex(ValueError, "independent"):
            review.validate(self.root)

    def test_release_flags_do_not_override_pending_extraction(self):
        self.data["publication_cutoff"] = "2026-12-02"
        self.data["stages"]["v0.3"] = dict.fromkeys(
            ("calibration_complete", "search_complete", "screening_complete", "citation_closure", "review_complete"), True)
        self.data["candidates"][0].update(
            status="included", reason="eligible", decision_stage="full text",
            assessments=[{"reviewer": name, "decision": "include", "date": "2026-12-02"} for name in ("A", "B")])
        self.save()
        with self.assertRaisesRegex(ValueError, "not approved"):
            review.validate(self.root, release=True)

    def test_generated_data_uses_lf(self):
        self.save()
        review.generate(self.root)
        for name in ("evidence.csv", "evidence.md", "review-counts.json"):
            self.assertNotIn(b"\r", (self.root / "data/derived" / name).read_bytes())

    def test_import_mapping_reconciles(self):
        self.data["import_log"] = [{"discovery_to_candidate": [
            {"database": "pubmed", "native_id": "1", "candidate": "CAN-999"}],
            "discovery_count": 1, "mapped_candidate_count": 1}]
        self.save()
        with self.assertRaisesRegex(ValueError, "Import discovery"):
            review.validate(self.root)

    def test_release_requires_actual_query_completion(self):
        self.data["candidates"] = []
        self.data["counts"]["candidates"] = 0
        self.data["publication_cutoff"] = "2026-12-02"
        self.data["stages"]["v0.3"] = dict.fromkeys(
            ("calibration_complete", "search_complete", "screening_complete", "citation_closure", "review_complete"), True)
        definition = {"id": "TEST", "stage": "v0.3", "database": "pubmed", "term": "test"}
        protocol = {"publication_cutoff": "2026-12-02", "calibration_status": "complete", "queries": [definition]}
        (self.root / "research/PROTO-001.md").write_text(
            "# Protocol\n\n```json literature\n" + json.dumps(protocol) + "\n```\n", encoding="utf-8")
        self.save()
        with self.assertRaisesRegex(ValueError, "No reconciled complete retrieval"):
            review.validate(self.root, release=True)


if __name__ == "__main__":
    unittest.main()
