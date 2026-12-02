#!/usr/bin/env python3
"""Verify discovery exports and propose a candidate register without screening them."""

import argparse
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import sys

import literature
from review import STAGES


ROOT = Path(__file__).resolve().parent
AUTHORITY = ROOT / "research" / "records.md"
DEFAULT_PROPOSAL = ROOT / "work" / "proposed-register.md"
DATA_FILES = ("records.jsonl", "metadata.jsonl")
REVIEW_GROUPS = ("candidates", "publications", "studies", "observations")
QUERY_STATUSES = {"pending", "running", "interrupted", "partial", "complete"}


def fail(message):
    raise ValueError(message)


def record_key(record):
    database, native_id = record["database"], record["native_id"]
    if database not in literature.ENDPOINTS or not isinstance(native_id, str) or not native_id.strip():
        fail("Invalid discovery database or native identifier")
    return database, native_id


def identifier_sets(values):
    if not isinstance(values, dict):
        fail("Identifiers must be an object")
    result = {}
    for kind, ids in values.items():
        if (not kind or not isinstance(ids, list) or not ids
                or not all(isinstance(value, str) and value.strip() for value in ids)):
            fail(f"Invalid values for identifier kind {kind!r}")
        result[kind] = set(ids)
    return result


def read_jsonl(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected["sha256"]:
        fail(f"{path}: SHA-256 does not match the manifest")
    lines = raw.decode("utf-8").removesuffix("\n").split("\n") if raw else []
    rows = [json.loads(line) for line in lines]
    if type(expected["rows"]) is not int or len(rows) != expected["rows"]:
        fail(f"{path}: row count does not match the manifest")
    return rows


@dataclass(frozen=True)
class Bundle:
    digest: str
    manifest: dict
    records: dict
    metadata: dict
    stage: str


@dataclass(frozen=True)
class CitationBundle:
    digest: str
    filename: str
    cutoff: str
    edges: dict
    stage: str


def read_bundle(directory, stage=None):
    directory = Path(directory)
    raw = (directory / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    if manifest["schema_version"] != literature.SCHEMA_VERSION:
        fail(f"{directory}: unsupported literature export schema")
    if manifest["stage"] not in STAGES or (stage and stage not in STAGES):
        fail(f"{directory}: invalid retrieval or candidate stage")
    literature.iso_date(manifest["publication_cutoff"])
    if set(manifest["files"]) != set(DATA_FILES):
        fail(f"{directory}: unexpected discovery data files")
    rows, metadata = (read_jsonl(directory / filename, manifest["files"][filename]) for filename in DATA_FILES)
    queries = {}
    for item in manifest["queries"]:
        query = item["query"]
        qid = query["id"]
        if (qid in queries or query["stage"] != manifest["stage"]
                or query["database"] not in literature.ENDPOINTS or item["status"] not in QUERY_STATUSES):
            fail(f"{directory}: invalid or duplicate manifest query {qid!r}")
        queries[qid] = item
    expected_status = "complete" if queries and all(q["status"] == "complete" for q in queries.values()) else "partial"
    if not queries or manifest["status"] != expected_status:
        fail(f"{directory}: manifest status does not reconcile with query statuses")
    discoveries, query_counts = {}, defaultdict(int)
    for row in rows:
        key = record_key(row)
        if key in discoveries:
            fail(f"{directory}: duplicate discovery record {key!r}")
        identifier_sets(row["identifiers"])
        qids = set()
        if not isinstance(row["provenance"], list) or not row["provenance"]:
            fail(f"{directory}: discovery record {key!r} has no query provenance")
        for provenance in row["provenance"]:
            qid = provenance["query_id"]
            query = queries.get(qid)
            if not query or qid in qids or query["query"]["database"] != key[0]:
                fail(f"{directory}: inconsistent query provenance for {key!r}")
            if "pages" in provenance:
                pages = provenance["pages"]
                if (not isinstance(pages, list) or not pages
                        or any(type(page) is not int or not 1 <= page <= query["pages"] for page in pages)
                        or len(pages) != len(set(pages))):
                    fail(f"{directory}: invalid query pages for {key!r}")
            qids.add(qid)
            query_counts[qid] += 1
        discoveries[key] = row
    if len(discoveries) != manifest["discovery_count"]:
        fail(f"{directory}: discovery count does not reconcile")
    for qid, query in queries.items():
        unique, returned, duplicates = (query[x] for x in ("unique_count", "returned_count", "duplicate_count"))
        page_log = query["page_log"]
        counts = [page["returned_count"] for page in page_log]
        if (any(type(n) is not int or n < 0 for n in (unique, returned, duplicates))
                or unique != query_counts[qid] or returned != unique + duplicates
                or type(query["pages"]) is not int or query["pages"] != len(page_log)
                or any(type(n) is not int or n < 0 for n in counts) or sum(counts) != returned
                or [page["page"] for page in page_log] != list(range(1, len(page_log) + 1))
                or (query["status"] == "complete" and (duplicates or returned != query["reported_count"]))):
            fail(f"{directory}: {qid} manifest counts do not reconcile")
    metadata_rows = {}
    for line, row in enumerate(metadata, start=1):
        key = record_key(row)
        if key not in discoveries or key in metadata_rows:
            fail(f"{directory}: duplicate or unrecognized screening metadata {key!r}")
        metadata_rows[key] = (line, row)
    return Bundle(hashlib.sha256(raw).hexdigest(), manifest, discoveries, metadata_rows, stage or manifest["stage"])


def load_register(path):
    blocks = re.findall(r"^\x60{3}json review[ \t]*\n(.*?)^\x60{3}[ \t]*$", path.read_text(encoding="utf-8"),
                        re.M | re.S)
    if len(blocks) != 1:
        fail(f"{path}: expected exactly one fenced json review block")
    data = json.loads(blocks[0])
    counts = {name: len(data[name]) for name in REVIEW_GROUPS}
    if data["counts"] != counts:
        fail(f"{path}: counts do not reconcile")
    identifiers = [candidate["id"] for candidate in data["candidates"]]
    if (len(set(identifiers)) != len(identifiers)
            or any(not re.fullmatch(r"CAN-[0-9]{3,}", identifier) for identifier in identifiers)
            or len({int(identifier[4:]) for identifier in identifiers}) != len(identifiers)):
        fail(f"{path}: invalid or duplicate candidate identifiers")
    return data


def normalize_epmc(value):
    if not re.fullmatch(r"[a-zA-Z0-9]+:[^\s]+", value):
        return None
    source, identifier = value.split(":", maxsplit=1)
    return f"{source.upper()}:{identifier}"


NORMALIZERS = {
    "doi": literature.normalize_doi,
    "pmid": literature.normalize_pmid,
    "pmcid": literature.normalize_pmcid,
    "openalex": literature.normalize_openalex,
    "europe_pmc": normalize_epmc,
}


def normalized_pairs(values):
    for kind, identifiers in values.items():
        if kind in NORMALIZERS:
            for value in identifiers:
                normalized = NORMALIZERS[kind](value)
                if normalized:
                    yield kind, normalized


def accumulate(target, source):
    for kind, ids in source.items():
        target.setdefault(kind, set()).update(ids)


def candidate_identifiers(candidate):
    values = identifier_sets(candidate.get("identifiers", {}))
    if candidate.get("doi"):
        values.setdefault("doi", set()).add(candidate["doi"])
    return values


def citation_key(row):
    """Identify a lookup edge independently of date, enrichment and row order."""
    location = [row["source"], row["source_id"]] if row.get("source_id") else [row["local_raw"], row["entry"]]
    lookup = [row["seed"], row["direction"], row["service"], location]
    if row.get("seed_route") or row.get("seed_doi"):
        lookup.extend([row.get("seed_route"), row.get("seed_doi")])
    if "citation_occurrence" in row:
        lookup.append({"bibliography_position": row["citation_occurrence"]})
    return hashlib.sha256(literature.json_text(lookup).encode("utf-8")).hexdigest()


def citation_identifiers(row):
    values = {}
    for kind in ("doi", "pmid", "pmcid", "openalex"):
        if row.get(kind):
            values[kind] = [row[kind]]
    if row["service"] == "Europe PMC REST" and row.get("source") and row.get("source_id"):
        values["europe_pmc"] = [f'{row["source"]}:{row["source_id"]}']
    return values


def read_citations(path, stage=None):
    path = Path(path)
    if stage and stage not in STAGES:
        fail(f"{path}: invalid citation queue stage")
    raw = path.read_bytes()
    cutoffs, edges = set(), {}
    for number, line in enumerate(raw.decode("utf-8").splitlines(), start=1):
        location = f"{path}:{number}"
        row = json.loads(line)
        if not isinstance(row, dict):
            fail(f"{location}: citation row must be an object")
        seed, direction, service = (row.get(k) for k in ("seed", "direction", "service"))
        if (not isinstance(seed, str) or not re.fullmatch(r"SRC-[0-9]{3,}", seed)
                or direction not in ("forward", "backward")
                or not isinstance(service, str) or not service.strip()):
            fail(f"{location}: invalid citation seed, direction or service")
        if (not isinstance(row.get("local_raw"), str) or not row["local_raw"].strip()
                or type(row.get("entry")) is not int or row["entry"] < 1):
            fail(f"{location}: citation row is missing a source location")
        for field in ("source", "source_id", "title", "doi", "pmid", "pmcid", "openalex"):
            if row.get(field) is not None and (not isinstance(row[field], str) or not row[field].strip()):
                fail(f"{location}: invalid citation field {field!r}")
        if row.get("source_id") and not row.get("source"):
            fail(f"{location}: citation source ID requires a source namespace")
        if "citation_occurrence" in row and (direction != "backward"
                or type(row["citation_occurrence"]) is not int or row["citation_occurrence"] < 1):
            fail(f"{location}: expected a positive bibliography position on a backward citation")
        retrieved = row.get("retrieved_utc")
        if (not isinstance(retrieved, str) or "T" not in retrieved
                or datetime.fromisoformat(retrieved).utcoffset() != timedelta(0)):
            fail(f"{location}: expected a UTC retrieval timestamp")
        cutoffs.add(literature.iso_date(row["cutoff"]).isoformat())
        edge = citation_key(row)
        if edge in edges:
            fail(f"{location}: duplicate citation edge {edge}")
        edges[edge] = (number, row)
    if len(cutoffs) != 1:
        fail(f"{path}: citation input needs rows with one shared cutoff")
    return CitationBundle(hashlib.sha256(raw).hexdigest(), path.name, next(iter(cutoffs)), edges, stage or STAGES[0])


class IdentityGroups:
    def __init__(self, values):
        self.parents = {node: node for node in values}
        self.anchors = {node: {node[1]} if node[0] == "candidate" else set() for node in values}
        self.dois = {node: {value for kind, value in normalized_pairs(ids) if kind == "doi"}
                     for node, ids in values.items()}

    def root(self, node):
        while node != self.parents[node]:
            self.parents[node] = self.parents[self.parents[node]]
            node = self.parents[node]
        return node

    def combine(self, sources):
        root, *others = sorted({self.root(node) for node in sources})
        for other in others:
            self.parents[other] = root
            self.anchors[root].update(self.anchors[other])
            self.dois[root].update(self.dois[other])
        return root

    def conflict(self, sources):
        roots = {self.root(node) for node in sources}
        anchors = set().union(*(self.anchors[root] for root in roots))
        dois = set().union(*(self.dois[root] for root in roots))
        if len(dois) > 1:
            return "conflicting DOI values"
        if len(anchors) > 1:
            return "multiple existing candidate IDs"
        return None


def shared_keys(groups, values, same_doi):
    keys = defaultdict(set)
    for node, ids in values.items():
        for kind, value in normalized_pairs(ids):
            if (kind == "doi") == same_doi:
                keys[kind, value].add(groups.root(node))
    return keys


def connected_groups(edges):
    """Return all roots linked by any common identifier, including bridges."""
    links = defaultdict(set)
    evidence = defaultdict(set)
    for key, nodes in edges.items():
        if len(nodes) > 1:
            first = min(nodes)
            for node in nodes:
                links[first].add(node)
                links[node].add(first)
                evidence[node].add(key)
    for seed in sorted(links):
        if seed not in links:
            continue
        stack, component, keys = [seed], set(), set()
        while stack:
            node = stack.pop()
            if node in component:
                continue
            component.add(node)
            keys.update(evidence[node])
            stack.extend(links.pop(node) - component)
        yield component, keys


def propose(base, bundles, citation_bundles=()):
    data = deepcopy(base)
    candidates = {c["id"]: c for c in data["candidates"]}
    def canonical_candidate(cid):
        visited = set()
        while candidates[cid].get("status") == "duplicate":
            if cid in visited or candidates[cid].get("duplicate_of") not in candidates:
                fail("Invalid or cyclic duplicate candidate relationship")
            visited.add(cid)
            cid = candidates[cid]["duplicate_of"]
        return cid
    import_log = data.setdefault("import_log", [])
    seen = {(entry["manifest_sha256"], entry["candidate_stage"]) for entry in import_log}
    cutoffs = {entry["publication_cutoff"] for entry in import_log}
    citation_log = data.get("citation_import_log", [])
    citation_seen = {(entry["input_sha256"], entry["candidate_stage"]) for entry in citation_log}
    cutoffs.update(entry["publication_cutoff"] for entry in citation_log)
    if data["publication_cutoff"]:
        cutoffs.add(data["publication_cutoff"])
    unique_bundles = {}
    for bundle in bundles:
        if bundle.manifest["protocol"] != data["protocol"]:
            fail("Discovery bundle protocol differs from review register")
        cutoffs.add(bundle.manifest["publication_cutoff"])
        bundle_key = bundle.digest, bundle.stage
        if bundle_key not in seen:
            unique_bundles[bundle_key] = bundle
    unique_citations = {}
    for bundle in citation_bundles:
        cutoffs.add(bundle.cutoff)
        bundle_key = bundle.digest, bundle.stage
        if bundle_key not in citation_seen:
            unique_citations[bundle_key] = bundle
    if len(cutoffs) > 1:
        fail("Discovery publication cutoffs differ; reconcile protocol revisions manually")
    if cutoffs:
        data["publication_cutoff"] = next(iter(cutoffs))
    if not unique_bundles and not unique_citations:
        return data
    bundles = sorted(unique_bundles.values(), key=lambda b: (STAGES.index(b.stage), b.digest))
    citation_bundles = sorted(unique_citations.values(), key=lambda b: (STAGES.index(b.stage), b.digest))

    values = {("candidate", cid): candidate_identifiers(c) for cid, c in candidates.items()}
    native_anchors = defaultdict(set)
    for cid, candidate in candidates.items():
        for source in candidate["discovery"]:
            if "database" in source and "native_id" in source:
                native_anchors[("discovery", *record_key(source))].add(canonical_candidate(cid))
            if source.get("method") == "citation traversal" and "edge_sha256" in source:
                native_anchors[("citation", source["edge_sha256"])].add(canonical_candidate(cid))
    occurrences = defaultdict(list)
    for bundle in bundles:
        for key, row in bundle.records.items():
            node = ("discovery", *key)
            accumulate(values.setdefault(node, {}), identifier_sets(row["identifiers"]))
            occurrences[node].append(bundle)
    for bundle in citation_bundles:
        for edge, (_, row) in bundle.edges.items():
            node = ("citation", edge)
            accumulate(values.setdefault(node, {}), identifier_sets(citation_identifiers(row)))
            occurrences[node].append(bundle)

    aliases = data.get("doi_aliases", {})
    for identifiers in values.values():
        revised = set()
        for value in identifiers.get("doi", []):
            current = literature.normalize_doi(value)
            visited = set()
            while current in aliases:
                if current in visited or not literature.normalize_doi(aliases[current]):
                    fail("Invalid or cyclic DOI alias")
                visited.add(current)
                current = literature.normalize_doi(aliases[current])
            revised.add(current if visited else value)
        if "doi" in identifiers:
            identifiers["doi"] = revised
    groups = IdentityGroups(values)
    for cid in candidates:
        retained = canonical_candidate(cid)
        if retained != cid:
            root = groups.combine((("candidate", cid), ("candidate", retained)))
            # The duplicate decision is already adjudicated; preserve its ID
            # as a record but route future discoveries to the retained record.
            groups.anchors[groups.root(("candidate", retained))] = {retained}
    conflicts = []
    for node in sorted(occurrences):
        anchors = native_anchors[node]
        if anchors:
            # A replay is the same discovery. It does not authorize combining
            # two pre-existing candidate IDs, even if an old register linked both.
            selected = ("candidate", min(anchors))
            groups.combine((node, selected))
            if len(anchors) > 1:
                evidence = {(node[1], node[2])} if node[0] == "discovery" else {("citation_edge", node[1])}
                reason = "native record" if node[0] == "discovery" else "citation edge"
                conflicts.append((f"multiple existing candidate IDs for one {reason}",
                                  {("candidate", cid) for cid in anchors}, evidence))

    # First merge exact DOI equivalences. Then try the other durable identifiers.
    # A bridge with conflicting endpoints is flagged as a group rather than
    # attaching the DOI-less record to whichever DOI happened to sort first.
    for same_doi in (True, False):
        for nodes, identifiers in connected_groups(shared_keys(groups, values, same_doi)):
            reason = groups.conflict(nodes)
            if reason:
                roots = {groups.root(node) for node in nodes}
                identifiers |= {("doi", doi) for root in roots for doi in groups.dois[root]}
                conflicts.append((reason, nodes, identifiers))
            else:
                groups.combine(nodes)
    for node in occurrences:
        root = groups.root(node)
        if len(groups.dois[root]) > 1:
            reason = "native record" if node[0] == "discovery" else "citation edge"
            conflicts.append((f"conflicting DOI values for one {reason}", {root},
                              {("doi", doi) for doi in groups.dois[root]}))

    grouped = defaultdict(list)
    for node in occurrences:
        grouped[groups.root(node)].append(node)
    def stage_of(nodes):
        return min(b.stage for node in nodes for b in occurrences[node])
    next_id = max((int(cid[4:]) for cid in candidates), default=0) + 1
    root_to_candidate = {groups.root(("candidate", cid)): canonical_candidate(cid) for cid in candidates}
    for group, nodes in sorted(grouped.items(), key=lambda item: (stage_of(item[1]), min(item[1]))):
        cid = root_to_candidate.get(group)
        if cid is None:
            cid = f"CAN-{next_id:03d}"
            next_id += 1
            candidates[cid] = {"id": cid, "stage": stage_of(nodes), "status": "pending", "discovery": [],
                               "assessments": []}
            root_to_candidate[group] = cid
        candidate = candidates[cid]
        identifiers = candidate_identifiers(candidate)
        for node in nodes:
            accumulate(identifiers, values[node])
        for kind, value in list(normalized_pairs(identifiers)):
            identifiers[kind].add(value)
        candidate["identifiers"] = {kind: sorted(ids) for kind, ids in sorted(identifiers.items())}
        if "doi" not in candidate and len(groups.dois[group]) == 1:
            candidate["doi"] = next(iter(groups.dois[group]))

    for bundle in bundles:
        mapping = []
        for key, row in sorted(bundle.records.items()):
            cid = root_to_candidate[groups.root(("discovery", *key))]
            database, native_id = key
            source = {"method": "database search", "database": database, "native_id": native_id,
                      "manifest_sha256": bundle.digest, "identifiers": row["identifiers"],
                      "provenance": row["provenance"]}
            if key in bundle.metadata:
                line, metadata = bundle.metadata[key]
                source["screening_metadata"] = {
                    "file": "metadata.jsonl", "row": line, "sha256": bundle.manifest["files"]["metadata.jsonl"]["sha256"],
                    **{field: metadata[field] for field in ("title", "year", "url", "source_fields", "metadata_provenance")
                       if field in metadata},
                    "abstract_available": bool(metadata.get("abstract")),
                }
            if source not in candidates[cid]["discovery"]:
                candidates[cid]["discovery"].append(source)
            mapping.append({"database": database, "native_id": native_id, "candidate": cid})
        manifest = bundle.manifest
        import_log.append({
            "manifest_sha256": bundle.digest, "protocol": manifest["protocol"],
            "retrieval_stage": manifest["stage"], "candidate_stage": bundle.stage,
            "publication_cutoff": manifest["publication_cutoff"], "status": manifest["status"],
            "discovery_count": len(mapping), "mapped_candidate_count": len({row["candidate"] for row in mapping}),
            "queries": [{"id": item["query"]["id"], "database": item["query"]["database"], "definition": item["query"],
                         **{key: item[key] for key in ("status", "reported_count", "returned_count",
                                                       "unique_count", "duplicate_count", "errors") if key in item}}
                        for item in manifest["queries"]],
            "discovery_to_candidate": mapping,
        })

    for bundle in citation_bundles:
        mapping, lookup_counts = [], defaultdict(int)
        for edge, (line, row) in sorted(bundle.edges.items()):
            cid = root_to_candidate[groups.root(("citation", edge))]
            fields = ("seed", "direction", "service", "retrieved_utc", "source", "source_id",
                      "local_raw", "entry", "title", "year", "date_state", "seed_route", "seed_doi",
                      "citation_occurrence")
            source = {"method": "citation traversal", "edge_sha256": edge, "publication_cutoff": bundle.cutoff,
                      "identifiers": citation_identifiers(row), "input_sha256": bundle.digest,
                      "input_row": line, **{key: row[key] for key in fields if row.get(key) is not None}}
            if source not in candidates[cid]["discovery"]:
                candidates[cid]["discovery"].append(source)
            mapping.append({"edge_sha256": edge, "input_row": line, "candidate": cid})
            lookup_counts[row["seed"], row["direction"], row["service"]] += 1
        citation_log.append({
            "input_sha256": bundle.digest, "input_file": bundle.filename,
            "publication_cutoff": bundle.cutoff, "candidate_stage": bundle.stage,
            "edge_count": len(bundle.edges), "unique_edge_count": len(mapping),
            "mapped_candidate_count": len({row["candidate"] for row in mapping}),
            "lookup_counts": [{"seed": seed, "direction": direction, "service": service, "edge_count": count}
                              for (seed, direction, service), count in sorted(lookup_counts.items())],
            "edge_to_candidate": mapping,
        })
    if citation_bundles:
        data["citation_import_log"] = citation_log

    existing_conflicts = {literature.json_text(entry): entry for entry in data.get("identity_conflicts", [])}
    for reason, nodes, identifiers in conflicts:
        entry = {"reason": reason, "candidates": sorted({root_to_candidate[groups.root(node)] for node in nodes}),
                 "identifiers": [{"kind": kind, "value": value} for kind, value in sorted(identifiers)]}
        existing_conflicts[literature.json_text(entry)] = entry
    data["identity_conflicts"] = [existing_conflicts[key] for key in sorted(existing_conflicts)]
    data["candidates"] = sorted(candidates.values(), key=lambda candidate: int(candidate["id"][4:]))
    data["counts"] = {name: len(data[name]) for name in REVIEW_GROUPS}
    return data


def write_proposal(path, data):
    heading = ("# Proposed review register\n\n"
               "This working import verifies literature files and proposes identity matches. "
               "It does not authorize screening decisions, conflict resolution or release. "
               "Titles are retained for routing. Screening abstracts remain in local working inputs.\n\n")
    block = json.dumps(data, ensure_ascii=False, indent=2)
    literature.write_atomic(path, (heading, "\x60\x60\x60json review\n", block, "\n\x60\x60\x60\n"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, action="append", default=[], help="directory with verified literature exports")
    parser.add_argument("--citation-input", type=Path, action="append", default=[],
                        help="local JSONL containing citation traversal edges")
    parser.add_argument("--output", type=Path, default=DEFAULT_PROPOSAL, help="proposal path, never the authoritative register")
    parser.add_argument("--register", type=Path, help="base register (default: existing proposal, otherwise research/records.md)")
    parser.add_argument("--stage", choices=STAGES,
                        help="queue for new candidates (default: manifest stage for database exports, v0.3 for citations)")
    args = parser.parse_args(argv)
    try:
        if not (args.input or args.citation_input):
            fail("Provide --input and/or --citation-input")
        output = args.output.resolve()
        if output == AUTHORITY.resolve():
            fail("Catalog import cannot overwrite the authoritative review register")
        register = args.register or (output if output.is_file() else AUTHORITY)
        base = load_register(register)
        proposed = propose(base, [read_bundle(path, args.stage) for path in args.input],
                           [read_citations(path, args.stage) for path in args.citation_input])
        output.parent.mkdir(parents=True, exist_ok=True)
        write_proposal(output, proposed)
        print(f'{proposed["counts"]["candidates"]} proposed candidates in {output}')
        return 0
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        print(f"Catalog import stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
