"""Validate the local Markdown review register and derive approved evidence tables."""
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import re

STAGES = ("v0.3", "v0.3.1", "v0.3.2")
MISSING = {"not reported", "unclear", "unavailable", "not applicable"}
FIELDS = ("system", "unit", "parent_tracking", "breakup", "fragment_identity",
          "function", "timing", "comparator", "data", "time_series", "within_parent")


def load(root):
    text = (Path(root) / "research/records.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```json review\s*\n(.*?)\n```", text, re.S)
    if len(blocks) != 1:
        raise ValueError("Review register requires exactly one json review block")
    return json.loads(blocks[0])


def validate_citation_imports(data, canonical):
    discoveries = defaultdict(dict)
    for candidate in data["candidates"]:
        for source in candidate["discovery"]:
            if source.get("method") != "citation traversal":
                continue
            edges = discoveries[source["input_sha256"]]
            edge = source["edge_sha256"]
            detail = (source["input_row"], canonical[candidate["id"]],
                      source["seed"], source["direction"], source["service"])
            if edges.setdefault(edge, detail) != detail:
                raise ValueError("Citation edge has conflicting provenance or candidate")
            if source["publication_cutoff"] != data["publication_cutoff"]:
                raise ValueError("Citation discovery cutoff differs from review")

    imports = data.get("citation_import_log", [])
    if set(discoveries) - {entry["input_sha256"] for entry in imports}:
        raise ValueError("Citation discoveries lack an import log")
    for entry in imports:
        rows = entry["edge_to_candidate"]
        edges = discoveries[entry["input_sha256"]]
        if (entry["publication_cutoff"] != data["publication_cutoff"]
                or entry["candidate_stage"] not in STAGES
                or len(rows) != entry["edge_count"] or len(edges) != entry["unique_edge_count"]
                or len(rows) != len(edges) or {r["edge_sha256"] for r in rows} != set(edges)
                or len({r["candidate"] for r in rows}) != entry["mapped_candidate_count"]):
            raise ValueError("Citation import scope, mapping or counts do not reconcile")
        for row in rows:
            if edges[row["edge_sha256"]][:2] != (row["input_row"], canonical.get(row["candidate"])):
                raise ValueError("Citation import row differs from candidate provenance")
        expected = Counter(detail[2:] for detail in edges.values())
        counts = entry["lookup_counts"]
        reported = {(r["seed"], r["direction"], r["service"]): r["edge_count"] for r in counts}
        if len(reported) != len(counts) or dict(expected) != reported:
            raise ValueError("Citation lookup counts do not reconcile")


def validate(root, release=False):
    root = Path(root)
    data = load(root)
    if data.get("protocol") != "PROTO-001":
        raise ValueError("Unknown review protocol")
    ids = set()
    groups = {}
    for kind, prefix in (("candidates", "CAN"), ("publications", "SRC"),
                         ("studies", "STU"), ("observations", "OBS")):
        groups[kind] = {}
        for record in data[kind]:
            rid = record["id"]
            if not re.fullmatch(prefix + r"-\d{3,}", rid) or rid in ids:
                raise ValueError(f"Invalid or duplicate review ID: {rid}")
            ids.add(rid)
            groups[kind][rid] = record
    for record in data["candidates"]:
        if record["stage"] not in STAGES or not record.get("discovery"):
            raise ValueError(f"Missing discovery or invalid stage: {record['id']}")
        if record["status"] not in {"pending", "included", "excluded", "awaiting_access", "deferred", "duplicate"}:
            raise ValueError("Invalid candidate status")
        if record["status"] in {"included", "excluded", "duplicate"}:
            if not record.get("reason") or not record.get("decision_stage"):
                raise ValueError("Final decision needs a stage and reason")
            reviews = record.get("assessments", [])
            if len({r.get("reviewer") for r in reviews if r.get("decision") and r.get("date")}) < 2:
                raise ValueError("Final screening requires two independent saved assessments")
        if record.get("publication") and record["publication"] not in groups["publications"]:
            raise ValueError("Unknown candidate publication")
        if record["status"] == "included" and not record.get("publication"):
            raise ValueError("Included candidate needs publication")
        if record["status"] == "duplicate" and record.get("duplicate_of") not in groups["candidates"]:
            raise ValueError("Unknown duplicate target")
        if record.get("duplicate_of") == record['id']:
            raise ValueError("Candidate cannot duplicate itself")
        anchor = record.get("evidence_family_anchor")
        if anchor and anchor not in groups['candidates']:
            raise ValueError("Unknown evidence family anchor")
        for related in record.get('related_candidates', []):
            if (related.get('candidate') not in groups['candidates']
                    or related['candidate'] == record['id']
                    or not related.get('relation') or not related.get('record')):
                raise ValueError("Invalid related candidate relationship")
    canonical = {}
    for candidate in data['candidates']:
        visited = set()
        current = candidate
        while current['status'] == 'duplicate':
            if current['id'] in visited:
                raise ValueError('Cyclic duplicate candidate relationship')
            visited.add(current['id'])
            current = groups['candidates'][current['duplicate_of']]
        canonical[candidate["id"]] = current["id"]
    for record in data["publications"]:
        if not (root / "research" / (record["id"] + ".md")).is_file():
            raise ValueError("Missing source card")
        for related in record.get("related_publications", []):
            if related not in groups["publications"]:
                raise ValueError("Unknown related publication")
        if record["status"] not in {"pending", "partial", "approved", "awaiting_access"}:
            raise ValueError("Invalid publication status")
        if record["status"] in {"approved", "partial"}:
            verification = record.get("verification", {})
            if not record.get("extractor") or not verification.get("reviewer") or verification["reviewer"] == record.get("extractor"):
                raise ValueError("Source requires independent verification")
            if not verification.get("evidence_locations") or not verification.get("date"):
                raise ValueError("Verification needs evidence locations and date")
            if record["status"] == "partial":
                verified = verification.get("approved_series", [])
                approved = {r["id"] for r in data["observations"]
                            if r["publication"] == record["id"] and r["status"] == "approved"}
                if not approved or set(verified) != approved or not verification.get("record"):
                    raise ValueError("Partial verification must identify exactly the approved series and report")
            if len(record.get("s1", [])) != 6 or not all(record["s1"]):
                raise ValueError("Approved source requires all six S1 answers")
            for field in ("citation", "canonical_url", "version", "peer_review", "access", "data_reuse"):
                if not record.get(field):
                    raise ValueError(f"Source lacks {field}")
    for record in data["studies"]:
        if not record.get("publications") or any(p not in groups["publications"] for p in record["publications"]):
            raise ValueError("Study has unknown publication relationship")
        study = record
        visited = {study["id"]}
        while parent := study.get("parent_study"):
            if parent not in groups["studies"]:
                raise ValueError(f"{study['id']} refers to unknown parent study {parent}")
            if parent in visited:
                raise ValueError(f"Cyclic parent study relationship for {record['id']}")
            visited.add(parent)
            study = groups["studies"][parent]
    context_designs = {}
    for record in data.get("context_designs", []):
        rid = record["id"]
        if rid in ids or not re.fullmatch(r"STU-\d{3,}", rid):
            raise ValueError("Invalid or duplicate context design ID")
        ids.add(rid)
        if not record.get("publications") or any(p not in groups["publications"] for p in record["publications"]):
            raise ValueError("Context design has unknown publication relationship")
        context_designs[rid] = record
    for record in data["observations"]:
        if record.get("stage") not in STAGES:
            raise ValueError("Observation requires an experiment-level stage")
        allowed_studies = groups["studies"] | (context_designs if record["status"] == "contextual" else {})
        if record["study"] not in allowed_studies or record["publication"] not in groups["publications"]:
            raise ValueError("Observation has unknown relationship")
        if record["publication"] not in allowed_studies[record["study"]]["publications"]:
            raise ValueError("Observation publication does not belong to study")
        for related in record.get("related_studies", []):
            if related not in groups["studies"] or record["publication"] not in groups["studies"][related]["publications"]:
                raise ValueError("Observation has unknown related study")
        if record["status"] not in {"pending", "approved", "contextual"}:
            raise ValueError("Invalid observation status")
        for field in FIELDS:
            value = record.get(field)
            if not isinstance(value, dict) or not value.get("value"):
                raise ValueError(f"{record['id']} missing {field}")
            if value["value"] not in MISSING and not value.get("location"):
                raise ValueError(f"{record['id']} {field} lacks evidence location")
        if record["status"] == "approved" and groups["publications"][record["publication"]]["status"] not in {"approved", "partial"}:
            raise ValueError("Approved evidence depends on unapproved publication")
    actual = {kind: len(data[kind]) for kind in groups}
    if data.get("counts") != actual:
        raise ValueError(f"Review counts do not reconcile: expected {actual}")
    for imported in data.get("import_log", []):
        mapping = imported["discovery_to_candidate"]
        keys = {(r["database"], r["native_id"]) for r in mapping}
        candidates = {r["candidate"] for r in mapping}
        if (len(mapping) != len(keys) or len(mapping) != imported["discovery_count"]
                or len(candidates) != imported["mapped_candidate_count"]
                or not candidates <= groups["candidates"].keys()):
            raise ValueError("Import discovery counts or candidate relationships do not reconcile")
        if imported["protocol"] != data["protocol"] or imported["publication_cutoff"] != data["publication_cutoff"]:
            raise ValueError("Import protocol or publication cutoff differs from review")
    validate_citation_imports(data, canonical)
    if release:
        edition = json.loads((root / "edition.json").read_text(encoding="utf-8"))["edition"]
        scope = data["stages"].get(edition, {})
        required = ("calibration_complete", "search_complete", "screening_complete", "citation_closure", "review_complete")
        if not all(scope.get(k) is True for k in required) or not data.get("publication_cutoff"):
            raise ValueError(f"Release {edition} blocked: review milestones or cutoff incomplete")
        if any(c["stage"] == edition and c["status"] in {"pending", "awaiting_access", "deferred"} for c in data["candidates"]):
            raise ValueError("Release scope contains unresolved candidates")
        included = {c["publication"] for c in data["candidates"]
                    if c["stage"] == edition and c["status"] == "included"}
        for publication in included:
            if groups["publications"][publication]["status"] != "approved":
                raise ValueError(f"Included publication is not approved: {publication}")
            observations = [r for r in data["observations"] if r["publication"] == publication and r["status"] != "contextual"]
            if not observations or any(r["status"] != "approved" for r in observations):
                raise ValueError(f"Included publication has incomplete observation extraction: {publication}")
        if any(not c.get("resolution") for c in data.get("identity_conflicts", [])):
            raise ValueError("Release contains unresolved publication identity conflicts")
        protocol_text = (root / "research/PROTO-001.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```json literature\s*\n(.*?)\n```", protocol_text, re.S)
        if len(blocks) != 1:
            raise ValueError("Release requires the frozen machine-readable protocol")
        protocol = json.loads(blocks[0])
        if protocol["publication_cutoff"] != data["publication_cutoff"] or protocol["calibration_status"] != "complete":
            raise ValueError("Review and frozen protocol disagree")
        for definition in (q for q in protocol["queries"] if q["stage"] == edition):
            if not any(q.get("definition") == definition and q["status"] == "complete"
                       and q["reported_count"] == q["returned_count"] == q["unique_count"]
                       for entry in data.get("import_log", []) if entry["retrieval_stage"] == edition
                       for q in entry["queries"]):
                raise ValueError(f"No reconciled complete retrieval for {definition['id']}")
    return data


def generate(root):
    root = Path(root)
    data = validate(root)
    rows = [r for r in data["observations"] if r["status"] == "approved"]
    parents = {s["id"]: s["parent_study"] for s in data["studies"] if s.get("parent_study")}
    target = root / "data/derived"
    target.mkdir(parents=True, exist_ok=True)
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=["id", "study", "publication", "stage", *FIELDS, "parent_study"], lineterminator="\n")
    writer.writeheader()
    for record in rows:
        writer.writerow({**{k: record[k] for k in ("id", "study", "publication", "stage")},
                         "parent_study": parents.get(record["study"], ""),
                         **{k: record[k]["value"] + (" [" + record[k]["location"] + "]" if record[k].get("location") else "") for k in FIELDS}})
    (target / "evidence.csv").write_text(output.getvalue(), encoding="utf-8", newline="\n")
    summary = {**data["counts"], "approved_publications": sum(p["status"] == "approved" for p in data["publications"]),
               "approved_observation_series": len(rows),
               "contextual_records": sum(r["status"] == "contextual" for r in data["observations"]),
               "context_designs": len(data.get("context_designs", [])),
               "candidate_status": {status: sum(c["status"] == status for c in data["candidates"])
                                    for status in sorted({c["status"] for c in data["candidates"]})},
               "candidate_stage": {stage: sum(c["stage"] == stage for c in data["candidates"]) for stage in STAGES},
               "approved_series_by_stage": {stage: sum(r["stage"] == stage for r in rows) for stage in STAGES},
               "pending_publications": sum(p["status"] != "approved" for p in data["publications"]),
               "pending_observation_series": sum(r["status"] == "pending" for r in data["observations"]),
               "publication_cutoff": data["publication_cutoff"], "stages": data["stages"]}
    (target / "review-counts.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    tables = ["# Approved evidence tables", "",
              f"The register contains {summary['publications']} publications. "
              f"Independent reviewers have verified extractions for {summary['approved_publications']}. "
              f"Of {summary['observations']} observation records, {len(rows)} are approved, "
              f"{summary['contextual_records']} are contextual and {summary['pending_observation_series']} await verification.",
              "", "Each row is one approved observation series.", ""]
    nested = sorted({(r["study"], parents[r["study"]]) for r in rows if r["study"] in parents})
    if nested:
        tables += ["### Assays within the same study", "",
                   "| Assay | Parent study |", "| --- | --- |"]
        tables.extend(f"| {assay} | {parent} |" for assay, parent in nested)
        tables += ["", "Each listed assay uses material from its parent study. "
                   "The CSV records the link in the parent_study column.", ""]
    for title, columns in (("System and observation unit", ("system", "unit")),
                           ("Parent and breakup", ("parent_tracking", "breakup")),
                           ("Fragment identity", ("fragment_identity",)),
                           ("Function and sampling", ("function", "timing")),
                           ("Comparison", ("comparator",)),
                           ("Data access", ("data",)),
                           ("Suitability for analysis", ("time_series", "within_parent"))):
        tables += ["## " + title, "", "| Series | Source | " + " | ".join(k.replace("_", " ").capitalize() for k in columns) + " |",
                   "| --- | --- | " + " | ".join("---" for _ in columns) + " |"]
        for r in rows:
            tables.append("| " + " | ".join([r["id"], r["publication"] + " (" + r["stage"] + ")", *[r[k]["value"].replace("|", "\\|") for k in columns]]) + " |")
        tables += [""]
    if not rows:
        tables += ["No observation series has completed approval. This is a workflow status, not a finding of absent evidence.", ""]
    (target / "evidence.md").write_text("\n".join(tables), encoding="utf-8", newline="\n")
    return summary
