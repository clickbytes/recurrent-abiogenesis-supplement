#!/usr/bin/env python3
"""Reproducible discovery retrieval. Outputs are working inputs, not review decisions."""

import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
from html.parser import HTMLParser
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


PUBMED = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
OPENALEX = "https://api.openalex.org/works"
EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
CROSSREF = "https://api.crossref.org/works"
OPENALEX_FIELDS = "id,doi,ids,title,publication_year,abstract_inverted_index,authorships,type"
CROSSREF_FIELDS = "DOI,title,abstract,author,published,issued,type,URL"
PUBMED_LIMIT = 10_000
PUBMED_PAGE = 1000
OPENALEX_PAGE = 100
EUROPE_PMC_PAGE = 100
CROSSREF_PAGE = 100
SCHEMA_VERSION = 1
CUTOFF_PLACEHOLDER = "<PUBLICATION_DATE>"
DOCUMENTATION = {
    "pubmed": "https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/",
    "openalex": "https://help.openalex.org/api/paging/",
    "europe_pmc": "https://europepmc.org/RestfulWebService",
    "crossref": "https://api.crossref.org/swagger-ui/index.html",
}
ENDPOINTS = {"pubmed": PUBMED, "openalex": OPENALEX, "europe_pmc": EUROPE_PMC, "crossref": CROSSREF}
CURSOR_KEYS = {"openalex": "cursor", "europe_pmc": "cursorMark", "crossref": "cursor"}


class RetrievalError(Exception):
    """A recoverable or explicitly reported retrieval failure."""

    def __init__(self, message, *, retry_not_before=None):
        super().__init__(message)
        self.retry_not_before = retry_not_before


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def iso_date(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(f"Expected YYYY-MM-DD, got {value!r}")
    return parsed


def normalize_doi(value):
    if not isinstance(value, str):
        return None
    value = unquote(value.strip())
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value, flags=re.I)
    return value.casefold() if re.fullmatch(r"10\.\d{4,9}/[^\s]+", value) else None


def normalize_pmid(value):
    if value is None:
        return None
    value = re.sub(
        r"^(?:https?://(?:pubmed\.ncbi\.nlm\.nih\.gov/|www\.ncbi\.nlm\.nih\.gov/pubmed/)|pmid:\s*)",
        "", str(value).strip(), flags=re.I,
    ).rstrip("/")
    if re.fullmatch(r"[0-9]+", value):
        return value.lstrip("0") or None
    return None


def normalize_openalex(value):
    if not isinstance(value, str):
        return None
    value = re.sub(r"^(?:https?://(?:api\.)?openalex\.org/(?:works/)?|openalex:\s*)",
                   "", value.strip(), flags=re.I).rstrip("/")
    return value.upper() if re.fullmatch(r"W[1-9][0-9]*", value, re.I) else None


def normalize_pmcid(value):
    if not isinstance(value, str):
        return None
    value = re.sub(r"^(?:https?://(?:www\.ncbi\.nlm\.nih\.gov/pmc|pmc\.ncbi\.nlm\.nih\.gov)/articles/|pmcid:\s*)",
                   "", value.strip(), flags=re.I).rstrip("/")
    return value.upper() if re.fullmatch(r"PMC[1-9][0-9]*", value, re.I) else None


def load_protocol(path, stage):
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.casefold() != ".json":
        blocks = re.findall(r"^\x60{3}json literature[ \t]*\n(.*?)^\x60{3}[ \t]*$", raw, re.M | re.S)
        if len(blocks) != 1:
            raise ValueError("Protocol must contain exactly one fenced 'json literature' block")
        raw = blocks[0]
    obj = json.loads(raw)
    protocol = obj["protocol"]
    if not isinstance(protocol, str) or not re.fullmatch(r"PROTO-[0-9]+", protocol):
        raise ValueError("Expected protocol identifier PROTO-<number>")
    if not re.fullmatch(r"v\d+\.\d+(?:\.\d+)?", stage):
        raise ValueError(f"Invalid stage {stage!r}")
    lower = iso_date(obj["earliest_publication_date"])
    cutoff = iso_date(obj["publication_cutoff"]) if obj["publication_cutoff"] is not None else None
    if cutoff and cutoff < lower:
        raise ValueError("Publication cutoff precedes earliest date")
    if obj["calibration_status"] not in ("pending", "complete"):
        raise ValueError("calibration_status must be 'pending' or 'complete'")
    seen = set()
    queries = []
    for query in obj["queries"]:
        qid = query["id"]
        if not isinstance(qid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", qid) or qid in seen:
            raise ValueError(f"Invalid or duplicate query ID {qid!r}")
        seen.add(qid)
        if query["stage"] != stage:
            continue
        database = query["database"]
        if database in ("pubmed", "europe_pmc"):
            if not isinstance(query["term"], str) or not query["term"].strip():
                raise ValueError(f"{qid} needs an exact {database} term")
            if database == "europe_pmc" and re.search(
                r"\b(?:FIRST_PDATE|E_PDATE|P_PDATE|PUB_YEAR):", query["term"], re.I
            ):
                raise ValueError(f"{qid} must leave date bounds to the adapter")
        elif database == "crossref":
            params = query["params"]
            if (not isinstance(params, dict) or not params
                    or set(params) - {"query", "query.title", "query.bibliographic", "filter"}
                    or any(not isinstance(value, str) or not value.strip() for value in params.values())):
                raise ValueError(f"{qid} needs exact Crossref query or filter parameters")
            if re.search(r"(?:^|,)\s*(?:from|until)-(?:(?:print|online)-)?pub-date:",
                         params.get("filter", ""), re.I):
                raise ValueError(f"{qid} must leave date bounds to the adapter")
        elif database == "openalex":
            params = query["params"]
            scoped_search = {"search", "search.title_and_abstract"}
            if (not isinstance(params, dict) or set(params) - (scoped_search | {"filter", "sort"})
                    or not (set(params) & (scoped_search | {"filter"}))
                    or any(not isinstance(value, str) or not value.strip() for value in params.values())):
                raise ValueError(f"{qid} needs OpenAlex search or filter, and optional sort")
            if re.search(r"(?:^|,)\s*!?(?:from_publication_date|to_publication_date):", params.get("filter", "")):
                raise ValueError(f"{qid} must leave date bounds to the adapter")
        else:
            raise ValueError(f"Unknown database {database!r}")
        queries.append(query)
    if not queries:
        raise ValueError(f"No queries for {stage}")
    return {
        "protocol": protocol, "stage": stage, "earliest_publication_date": lower.isoformat(),
        "publication_cutoff": cutoff.isoformat() if cutoff else None,
        "calibration_status": obj["calibration_status"], "queries": queries,
    }


def retry_after(value, current=None):
    if value is None:
        return None
    value = value.strip()
    if re.fullmatch(r"[0-9]+", value):
        return int(value)
    try:
        stamp = parsedate_to_datetime(value)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return max(0, (stamp - (current or datetime.now(timezone.utc))).total_seconds())
    except (ValueError, OverflowError, TypeError):
        return None


class Client:
    def __init__(self, opener=urlopen, sleep=time.sleep, monotonic=time.monotonic, attempts=5, env=None):
        self.opener, self.sleep, self.monotonic, self.attempts = opener, sleep, monotonic, attempts
        self.env = os.environ if env is None else env
        self.last_request = {}
        self.cooldown = {}

    def get(self, endpoint, params, *, xml=False):
        params = dict(params)
        headers = {"User-Agent": "life-3-literature/1", "Accept": "application/xml" if xml else "application/json"}
        if endpoint == OPENALEX:
            key = self.env.get("OPENALEX_API_KEY", "").strip()
            if not key:
                raise RetrievalError("OPENALEX_API_KEY is unset. OpenAlex cursor retrieval was not attempted.")
            headers["Authorization"] = f"Bearer {key}"
            provider, spacing = "openalex", 0.55
        elif endpoint == EUROPE_PMC:
            provider, spacing = "europe_pmc", 1.0
        elif endpoint == CROSSREF or endpoint.startswith(CROSSREF + "/"):
            contact = self.env.get("CROSSREF_MAILTO", "").strip()
            if contact:
                headers["User-Agent"] += f" (mailto:{contact})"
            # The public pool allows one list query per second with one in flight.
            provider, spacing = "crossref", 1.05
        elif endpoint in (PUBMED, EFETCH):
            params["tool"] = "life-3-literature"
            for name, argument in (("NCBI_EMAIL", "email"), ("NCBI_API_KEY", "api_key")):
                if self.env.get(name):
                    params[argument] = self.env[name]
            provider, spacing = "pubmed", 0.35
        else:
            raise ValueError(f"Unknown retrieval endpoint {endpoint!r}")
        deadline = self.cooldown.get(provider)
        if deadline and datetime.fromisoformat(deadline) > datetime.now(timezone.utc):
            raise RetrievalError(f"{provider} is still rate limited until {deadline}.", retry_not_before=deadline)
        encoded = urlencode(params)
        request = (Request(endpoint, data=encoded.encode("ascii"), headers=headers)
                   if provider == "pubmed" and len(encoded) > 1800 else
                   Request(f"{endpoint}?{encoded}" if encoded else endpoint, headers=headers))
        for attempt in range(self.attempts):
            elapsed = self.monotonic() - self.last_request.get(provider, float("-inf"))
            if elapsed < spacing:
                self.sleep(spacing - elapsed)
            self.last_request[provider] = self.monotonic()
            delay = None
            try:
                with self.opener(request, timeout=60) as response:
                    payload = response.read()
                return ET.fromstring(payload) if xml else json.loads(payload)
            except HTTPError as exc:
                # Never save raw URLs or error bodies, which may contain credentials.
                code = exc.code
                delay = retry_after(exc.headers.get("Retry-After") if exc.headers else None)
                exc.close()
                cause = f"HTTP {code}"
                if delay is not None:
                    cause += f" (Retry-After: {delay:g} seconds)"
                if code not in {408, 425, 429, 500, 502, 503, 504}:
                    raise RetrievalError(cause) from None
            except (URLError, OSError, http.client.HTTPException):
                cause = "Network connection or timeout error"
            except (ValueError, ET.ParseError):
                cause = "Invalid response encoding or format"
            # A large Retry-After (such as a daily budget reset) is explicit and resumable.
            if delay is not None and delay > 60:
                stamp = (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat(timespec="microseconds")
                self.cooldown[provider] = stamp
                raise RetrievalError(f"{cause}. Resume after {stamp}.", retry_not_before=stamp) from None
            if attempt + 1 == self.attempts:
                stamp = None
                if delay:
                    stamp = (datetime.now(timezone.utc) + timedelta(seconds=delay)).isoformat(timespec="microseconds")
                    self.cooldown[provider] = stamp
                raise RetrievalError(f"{cause} after {self.attempts} attempts", retry_not_before=stamp) from None
            self.sleep(max(2 ** attempt, delay or 0))
        raise AssertionError("Expected at least one request attempt")


def pubmed_params(query, partition, *, offset=0, size=0):
    fmt = lambda value: value.replace("-", "/")
    term = f'({query["term"]}) AND ({fmt(partition["start"])}:{fmt(partition["end"])}[dp])'
    if partition.get("exclude_through"):
        term += f' NOT ({fmt(partition["root_start"])}:{fmt(partition["exclude_through"])}[dp])'
    return {"db": "pubmed", "term": term, "retmode": "json",
            "sort": "pub_date", "retstart": offset, "retmax": size}


def openalex_params(query, lower, cutoff, cursor):
    params = dict(query["params"])
    dates = f"from_publication_date:{lower},to_publication_date:{cutoff}"
    params["filter"] = ",".join(filter(None, (params.get("filter"), dates)))
    params.update({"cursor": cursor, "per_page": OPENALEX_PAGE, "select": OPENALEX_FIELDS})
    return params


def europe_pmc_params(query, lower, cutoff, cursor):
    return {
        "query": f'({query["term"]}) AND FIRST_PDATE:[{lower} TO {cutoff}]',
        "format": "json", "resultType": "core", "pageSize": EUROPE_PMC_PAGE,
        "cursorMark": cursor, "synonym": "false",
    }


def crossref_params(query, lower, cutoff, cursor):
    params = dict(query["params"])
    dates = f"from-pub-date:{lower},until-pub-date:{cutoff}"
    params["filter"] = ",".join(filter(None, (params.get("filter"), dates)))
    params.update(cursor=cursor, rows=CROSSREF_PAGE, select=CROSSREF_FIELDS)
    return params


CURSOR_PARAMS = {"openalex": openalex_params, "europe_pmc": europe_pmc_params, "crossref": crossref_params}


def query_params(query, config, cursor="*"):
    database = query["database"]
    if database == "pubmed":
        return pubmed_params(query, root_partition(config))
    return CURSOR_PARAMS[database](query, config["earliest_publication_date"],
                                  config["publication_cutoff"] or CUTOFF_PLACEHOLDER, cursor)


def root_partition(config):
    lower, cutoff = config["earliest_publication_date"], config["publication_cutoff"]
    return {"key": "root", "root_start": lower, "start": lower, "end": cutoff or CUTOFF_PLACEHOLDER,
            "exclude_through": None, "count": None, "offset": 0, "status": "pending", "pages": 0}


def new_state(query, config):
    return {
        "status": "pending", "started_at": None, "completed_at": None,
        "errors": [], "reported_count": None, "pages": 0, "returned_count": 0,
        "partitions": [root_partition(config)] if query["database"] == "pubmed" else None,
        "next_cursor": "*" if query["database"] in CURSOR_KEYS else None,
    }


class Checkpoint:
    def __init__(self, output, config, resume):
        self.output = output
        output.mkdir(parents=True, exist_ok=True)
        path = output / "checkpoint.sqlite3"
        if path.exists() and not resume:
            raise ValueError(f"Checkpoint already exists at {path}. Use --resume or a new output directory.")
        if not path.exists() and resume:
            raise ValueError(f"No checkpoint to resume at {path}")
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.execute("PRAGMA synchronous = FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS configuration (
                slot INTEGER PRIMARY KEY CHECK (slot = 1), data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS queries (
                id TEXT PRIMARY KEY, revision INTEGER NOT NULL, state TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS pages (
                id TEXT NOT NULL, page INTEGER NOT NULL, request TEXT NOT NULL,
                received_at TEXT NOT NULL, records TEXT NOT NULL, PRIMARY KEY (id, page));
            CREATE TABLE IF NOT EXISTS metadata (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS metadata_events (event TEXT NOT NULL);
        """)
        serialized = json_text({"schema_version": SCHEMA_VERSION, "config": config})
        with self.db:
            if not resume:
                self.db.execute("INSERT INTO configuration VALUES (1, ?)", (serialized,))
                self.db.executemany("INSERT INTO queries VALUES (?, 0, ?)",
                                    ((q["id"], json_text(new_state(q, config))) for q in config["queries"]))
            elif self.db.execute("SELECT data FROM configuration").fetchone() != (serialized,):
                self.db.close()
                raise ValueError("Checkpoint does not match the protocol, cutoff or adapter schema")

    def state(self, qid):
        revision, state = self.db.execute("SELECT revision, state FROM queries WHERE id = ?", (qid,)).fetchone()
        return revision, json.loads(state)

    def save(self, qid, revision, state, *, request=None, records=None):
        with self.db:
            row = self.db.execute(
                "UPDATE queries SET revision=revision+1, state=? WHERE id=? AND revision=?",
                (json_text(state), qid, revision),
            )
            if row.rowcount != 1:
                raise RetrievalError(f"Concurrent update to {qid}. Use one retrieval process per output directory.")
            if records is not None:
                self.db.execute("INSERT INTO pages VALUES (?, ?, ?, ?, ?)",
                                (qid, state["pages"], json_text(request), now(), json_text(records)))

    def records(self, qid):
        observations = {}
        pages = []
        for number, request, received_at, rows in self.db.execute(
            "SELECT page, request, received_at, records FROM pages WHERE id=? ORDER BY page", (qid,)
        ):
            request = json.loads(request)
            rows = json.loads(rows)
            partition = request.get("partition")
            pages.append({"page": number, "request": request, "received_at": received_at, "returned_count": len(rows)})
            for row in rows:
                key = row["native_id"]
                observation = observations.setdefault(key, {"identifiers": {}, "partitions": set()})
                for kind, identifier in row["identifiers"].items():
                    observation["identifiers"].setdefault(kind, set()).add(identifier)
                if partition:
                    observation["partitions"].add(partition)
                if row.get("metadata") is not None:
                    observation.setdefault("metadata", row["metadata"])
                observation.setdefault("pages", set()).add(number)
        return observations, pages

    def pubmed_metadata(self, ids, event):
        with self.db:
            self.db.executemany("INSERT INTO metadata VALUES (?, ?) ON CONFLICT(id) DO NOTHING",
                                ((row["native_id"], json_text(row)) for row in ids))
            self.db.execute("INSERT INTO metadata_events VALUES (?)", (json_text(event),))

    def close(self):
        self.db.close()

    def restore_cooldown(self, client, config):
        events = {database: [] for database in ENDPOINTS}
        events["pubmed"] = [json.loads(row[0]) for row in self.db.execute("SELECT event FROM metadata_events")]
        for query in config["queries"]:
            _, state = self.state(query["id"])
            events[query["database"]].extend(state["errors"])
        for database, entries in events.items():
            deadline = max((entry.get("retry_not_before") or "" for entry in entries), default="")
            if deadline:
                client.cooldown[database] = deadline


def esearch(client, params):
    obj = client.get(PUBMED, params)
    try:
        raw = obj["esearchresult"]
        if raw.get("error") or raw.get("ERROR"):
            raise RetrievalError("PubMed reported an ESearch error")
        count = int(raw["count"])
        ids = raw.get("idlist", [])
        if "retstart" in raw and int(raw["retstart"]) != params["retstart"]:
            raise RetrievalError("PubMed reported an unexpected result offset")
        if count < 0 or not isinstance(ids, list):
            raise ValueError
        records = []
        for value in ids:
            pmid = normalize_pmid(value)
            if not pmid:
                raise ValueError
            records.append({"native_id": pmid, "identifiers": {"pmid": pmid}})
        info = {field: raw[field] for field in ("querytranslation", "warninglist", "errorlist") if field in raw}
        if info.get("errorlist") and not count:
            # A zero count can be legitimate (e.g. unknown phrases); preserve the API diagnostics.
            info["diagnostic"] = "No results and PubMed reported term diagnostics"
        return count, records, info
    except (TypeError, KeyError, AttributeError, ValueError):
        raise RetrievalError("Invalid PubMed ESearch response") from None


def split(partition):
    start, end = iso_date(partition["start"]), iso_date(partition["end"])
    if start == end:
        raise RetrievalError(f'PubMed exceeds {PUBMED_LIMIT:,} matches on {start}; date splitting cannot continue')
    mid = start + (end - start) // 2
    common = {"root_start": partition["root_start"], "count": None, "offset": 0,
              "status": "pending", "pages": 0}
    # PubMed [dp] can match both online and print dates. Assign a record to its
    # earliest matching interval, so the two child queries are disjoint.
    return [
        {**common, "key": partition["key"] + ".0", "start": start.isoformat(), "end": mid.isoformat(),
         "exclude_through": partition["exclude_through"]},
        {**common, "key": partition["key"] + ".1", "start": (mid + timedelta(days=1)).isoformat(),
         "end": end.isoformat(), "exclude_through": mid.isoformat()},
    ]


def pubmed_step(checkpoint, client, query, revision, state):
    qid = query["id"]
    partitions = state["partitions"]
    part = next((p for p in partitions if p["status"] in ("pending", "paging")), None)
    if part is None:
        leaves = [p for p in partitions if p["status"] == "complete"]
        leaf_total = sum(p["count"] for p in leaves)
        observations, _ = checkpoint.records(qid)
        expected = state["reported_count"]
        state["leaf_reported_count"] = leaf_total
        if expected != leaf_total or leaf_total != len(observations) or leaf_total != state["returned_count"]:
            raise RetrievalError(
                f"PubMed counts do not reconcile: initial {expected}, partition total {leaf_total}, "
                f'returned {state["returned_count"]}, unique {len(observations)}'
            )
        return True
    if part["status"] == "pending":
        params = pubmed_params(query, part)
        state["last_attempt"] = {"partition": part["key"], "params": params}
        count, _, info = esearch(client, params)
        part.update({"count": count, "probe": {"request": params, "received_at": now(), **info}})
        if part["key"] == "root":
            state["reported_count"] = count
        if count > PUBMED_LIMIT:
            children = split(part)
            part["status"] = "split"
            partitions.extend(children)
        else:
            part["status"] = "paging" if count else "complete"
        checkpoint.save(qid, revision, state)
    else:
        offset = part["offset"]
        size = min(PUBMED_PAGE, part["count"] - offset)
        params = pubmed_params(query, part, offset=offset, size=size)
        state["last_attempt"] = {"partition": part["key"], "params": params}
        count, records, info = esearch(client, params)
        if count != part["count"]:
            raise RetrievalError(f'PubMed count changed in partition {part["key"]}: {part["count"]} to {count}')
        if len(records) != size:
            raise RetrievalError(f'PubMed offset {offset} in {part["key"]} requested {size}, returned {len(records)}')
        part["offset"] += size
        part["pages"] += 1
        part["status"] = "complete" if part["offset"] == part["count"] else "paging"
        state["pages"] += 1
        state["returned_count"] += len(records)
        checkpoint.save(qid, revision, state,
                        request={"partition": part["key"], "params": params, "reported_count": count, **info},
                        records=records)
    return False


def openalex_record(row):
    ids = row.get("ids") or {}
    native_id = normalize_openalex(row.get("id"))
    if not native_id:
        raise ValueError("Missing or invalid OpenAlex work identifier")
    identifiers = {"openalex": native_id}
    for kind, value in {
        "doi": normalize_doi(row.get("doi")) or normalize_doi(ids.get("doi")),
        "pmid": normalize_pmid(ids.get("pmid")),
        "pmcid": normalize_pmcid(ids.get("pmcid")),
    }.items():
        if value:
            identifiers[kind] = value
    positional_words = {}
    for word, positions in (row.get("abstract_inverted_index") or {}).items():
        for position in positions:
            if position in positional_words and positional_words[position] != word:
                raise ValueError("Conflicting OpenAlex abstract token positions")
            positional_words[position] = word
    abstract = " ".join(positional_words[pos] for pos in sorted(positional_words))
    metadata = {
        "title": row.get("title"), "year": row.get("publication_year"), "abstract": abstract or None,
        "authors": [a.get("author", {}).get("display_name") for a in row.get("authorships") or []],
        "publication_type": row.get("type"),
    }
    return {"native_id": native_id, "identifiers": identifiers, "metadata": metadata}


def openalex_step(checkpoint, client, config, query, revision, state):
    qid = query["id"]
    cursor = state["next_cursor"]
    if cursor is None:
        observations, _ = checkpoint.records(qid)
        if state["reported_count"] != len(observations) or state["returned_count"] != len(observations):
            raise RetrievalError(
                f'OpenAlex counts do not reconcile: initial {state["reported_count"]}, '
                f'returned {state["returned_count"]}, unique {len(observations)}'
            )
        return True
    params = openalex_params(query, config["earliest_publication_date"], config["publication_cutoff"], cursor)
    state["last_attempt"] = {"params": params}
    response = client.get(OPENALEX, params)
    try:
        meta = response["meta"]
        count = meta["count"]
        rows = response["results"]
        nxt = meta["next_cursor"]
        if (type(count) is not int or count < 0 or not isinstance(rows, list) or len(rows) > OPENALEX_PAGE
                or (nxt is not None and (not isinstance(nxt, str) or not nxt))):
            raise ValueError
        records = [openalex_record(row) for row in rows]
    except (TypeError, KeyError, AttributeError, ValueError):
        raise RetrievalError("Invalid OpenAlex cursor response") from None
    if state["reported_count"] is not None and count != state["reported_count"]:
        raise RetrievalError(f'OpenAlex count changed while paging: {state["reported_count"]} to {count}')
    if nxt is not None:
        if not records:
            raise RetrievalError("OpenAlex returned an empty page with a continuation cursor")
        previous = {json.loads(row[0])["params"]["cursor"] for row in checkpoint.db.execute(
            "SELECT request FROM pages WHERE id=?", (qid,)
        )}
        if nxt == cursor or nxt in previous:
            raise RetrievalError("OpenAlex repeated a cursor")
    state["reported_count"] = count
    state["next_cursor"] = nxt
    state["pages"] += 1
    state["returned_count"] += len(records)
    checkpoint.save(qid, revision, state,
                    request={"params": params, "next_cursor": nxt, "reported_count": count,
                             "translated_query": (meta.get("x_query") or {}).get("oql")}, records=records)
    return False


class MetadataText(HTMLParser):
    """Read plain text from provider-supplied HTML or JATS fragments."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.rsplit(":", 1)[-1] in {"title", "p", "br", "li", "sec"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        self.handle_starttag(tag, [])


def plain_metadata_text(value):
    if not isinstance(value, str) or not value.strip():
        return None
    reader = MetadataText()
    reader.feed(value)
    reader.close()
    return " ".join("".join(reader.parts).split()) or None


def epmc_record(row):
    source, identifier = row["source"], row["id"]
    if (not isinstance(source, str) or not re.fullmatch(r"[A-Z0-9]+", source)
            or not isinstance(identifier, str) or not identifier or any(c.isspace() for c in identifier)):
        raise ValueError("Invalid Europe PMC source or record identifier")
    native = f"{source}:{identifier}"
    identifiers = {"europe_pmc": native}
    for kind, value in {
        "pmid": normalize_pmid(row.get("pmid") or (identifier if source == "MED" else None)),
        "pmcid": normalize_pmcid(row.get("pmcid") or (identifier if source == "PMC" else None)),
        "doi": normalize_doi(row.get("doi")),
    }.items():
        if value:
            identifiers[kind] = value
    author_info = (row.get("authorList") or {}).get("author") or []
    authors = [author["fullName"] for author in author_info if author.get("fullName")]
    if not authors and row.get("authorString"):
        authors = [name.strip() for name in row["authorString"].rstrip(".").split(",") if name.strip()]
    year = str(row.get("pubYear", ""))
    title = plain_metadata_text(row.get("title"))
    abstract = plain_metadata_text(row.get("abstractText"))
    metadata = {
        "title": title, "year": int(year) if re.fullmatch(r"[0-9]{4}", year) else None,
        "abstract": abstract, "authors": authors,
        "publication_type": row.get("pubType") or (row.get("pubTypeList") or {}).get("pubType"),
        "first_publication_date": row.get("firstPublicationDate"),
        "url": f"https://europepmc.org/article/{source}/{quote(identifier, safe='')}",
        "source_fields": {"title": "title" if title else None, "abstract": "abstractText" if abstract else None},
    }
    return {"native_id": native, "identifiers": identifiers, "metadata": metadata}


def crossref_record(row):
    doi = normalize_doi(row.get("DOI"))
    if not doi:
        raise ValueError("Missing or invalid Crossref DOI")
    names = []
    for author in row.get("author") or []:
        name = author.get("name") or " ".join(filter(None, (author.get("given"), author.get("family"))))
        if name:
            names.append(name)
    parts = (row.get("published") or row.get("issued") or {}).get("date-parts") or []
    date_parts = parts[0] if parts else []
    titles = row.get("title") or []
    title = plain_metadata_text(titles[0]) if titles else None
    abstract = plain_metadata_text(row.get("abstract"))
    return {
        "native_id": doi, "identifiers": {"doi": doi},
        "metadata": {
            "title": title, "abstract": abstract, "authors": names,
            "year": date_parts[0] if date_parts else None, "publication_type": row.get("type"),
            "url": row.get("URL") or f"https://doi.org/{quote(doi, safe='/')}",
            "source_fields": {"title": "title[0]" if title else None, "abstract": "abstract" if abstract else None},
        },
    }


def lookup_crossref_doi(client, doi):
    """Fetch an exact DOI. A 404 is a retrieval error, not an eligibility decision."""
    identifier = normalize_doi(doi)
    if not identifier:
        raise ValueError("Expected a valid DOI for Crossref lookup")
    endpoint = f"{CROSSREF}/{quote(identifier, safe='/')}"
    response = client.get(endpoint, {})
    try:
        source = response["message"]
        record = crossref_record(source)
        if response["status"] != "ok" or record["native_id"] != identifier:
            raise ValueError
        references = source.get("reference") or []
        if not isinstance(references, list):
            raise ValueError
        return {**record, "endpoint": endpoint, "retrieved_at": now(), "references": references}
    except (TypeError, KeyError, AttributeError, IndexError, ValueError):
        raise RetrievalError("Invalid or mismatched Crossref DOI response") from None


def indexed_cursor_step(checkpoint, client, config, query, revision, state):
    """Save each validated page and its continuation as a single transaction."""
    qid, database = query["id"], query["database"]
    europe_pmc = database == "europe_pmc"
    label = "Europe PMC" if europe_pmc else "Crossref"
    cursor = state["next_cursor"]
    if cursor is None:
        observations, _ = checkpoint.records(qid)
        if state["reported_count"] != len(observations) or state["returned_count"] != len(observations):
            raise RetrievalError(
                f'{label} counts do not reconcile: initial {state["reported_count"]}, '
                f'returned {state["returned_count"]}, unique {len(observations)}'
            )
        return True
    params = query_params(query, config, cursor)
    state["last_attempt"] = {"params": params}
    response = client.get(ENDPOINTS[database], params)
    try:
        if europe_pmc:
            count, rows = response["hitCount"], response["resultList"]["result"]
            nxt, page_size = response.get("nextCursorMark"), params["pageSize"]
            details = {"provider_version": response.get("version"), "provider_request": response.get("request")}
            parse = epmc_record
        else:
            if response["status"] != "ok":
                raise ValueError
            message = response["message"]
            count, rows = message["total-results"], message["items"]
            nxt, page_size = message.get("next-cursor"), params["rows"]
            details = {"provider_version": response.get("message-version")}
            parse = crossref_record
        if (type(count) is not int or count < 0 or not isinstance(rows, list) or len(rows) > page_size
                or (nxt is not None and (not isinstance(nxt, str) or not nxt))):
            raise ValueError
        records = [parse(row) for row in rows]
    except (TypeError, KeyError, AttributeError, IndexError, ValueError):
        raise RetrievalError(f"Invalid {label} cursor response") from None
    if state["reported_count"] is not None and count != state["reported_count"]:
        raise RetrievalError(f'{label} count changed while paging: {state["reported_count"]} to {count}')
    details["provider_next_cursor"] = nxt
    # Crossref may return a cursor even after the last page. Its short page is
    # the terminal marker. Europe PMC usually omits the cursor on the last page.
    if (not europe_pmc and len(records) < page_size) or (not records and nxt == cursor):
        nxt = None
    if nxt is not None:
        if not records:
            raise RetrievalError(f"{label} returned an empty page with a continuation cursor")
        key = CURSOR_KEYS[database]
        previous = {json.loads(row[0])["params"][key] for row in checkpoint.db.execute(
            "SELECT request FROM pages WHERE id=?", (qid,)
        )}
        if nxt == cursor or nxt in previous:
            raise RetrievalError(f"{label} repeated a cursor")
    state["reported_count"] = count
    state["next_cursor"] = nxt
    state["pages"] += 1
    state["returned_count"] += len(records)
    checkpoint.save(qid, revision, state,
                    request={"params": params, "next_cursor": nxt, "reported_count": count, **details}, records=records)
    return False


def run_query(checkpoint, client, config, query):
    qid = query["id"]
    revision, state = checkpoint.state(qid)
    if state["status"] == "complete":
        return
    deadline = max((error.get("retry_not_before") or "" for error in state["errors"]), default="")
    if deadline and datetime.fromisoformat(deadline) > datetime.now(timezone.utc):
        raise RetrievalError(f"Provider asked to wait until {deadline}. No request was sent.")
    state["status"] = "running"
    state["started_at"] = state["started_at"] or now()
    checkpoint.save(qid, revision, state)
    while True:
        revision, state = checkpoint.state(qid)
        try:
            if query["database"] == "pubmed":
                finished = pubmed_step(checkpoint, client, query, revision, state)
            elif query["database"] == "openalex":
                finished = openalex_step(checkpoint, client, config, query, revision, state)
            else:
                finished = indexed_cursor_step(checkpoint, client, config, query, revision, state)
            if finished:
                state.update(status="complete", completed_at=now())
                checkpoint.save(qid, revision, state)
                return
        except (KeyboardInterrupt, RetrievalError) as exc:
            # A signal may arrive after the current page transaction commits.
            if isinstance(exc, KeyboardInterrupt):
                revision, state = checkpoint.state(qid)
            state["status"] = "interrupted" if isinstance(exc, KeyboardInterrupt) else "partial"
            state["errors"].append({
                "at": now(), "reason": str(exc) or "Interrupted by operator",
                "last_attempt": state.get("last_attempt"), "retry_not_before": getattr(exc, "retry_not_before", None),
            })
            checkpoint.save(qid, revision, state)
            raise


def xml_text(node):
    return ("".join(node.itertext()).strip() or None) if node is not None else None


def pubmed_metadata_records(root):
    roots = {"PubmedArticleSet", "PubmedArticle", "PubmedBookArticle"}
    if root.tag not in roots or root.find(".//ERROR") is not None:
        raise RetrievalError("PubMed EFetch returned an error or an unexpected document")
    nodes = root if root.tag == "PubmedArticleSet" else [root]
    for node in nodes:
        if node.tag == "PubmedArticle":
            citation = node.find("MedlineCitation")
            article = node.find("./MedlineCitation/Article")
            identifier_nodes = node.findall("./PubmedData/ArticleIdList/ArticleId")
            date_path = "./Journal/JournalIssue/PubDate"
        elif node.tag == "PubmedBookArticle":
            citation = article = node.find("BookDocument")
            identifier_nodes = node.findall("./BookDocument/ArticleIdList/ArticleId")
            date_path = "./Book/PubDate"
        else:
            raise RetrievalError("PubMed EFetch returned an unsupported citation record")
        if citation is None or article is None:
            raise RetrievalError("PubMed EFetch returned an incomplete citation record")
        pmid = normalize_pmid(citation.findtext("PMID"))
        if not pmid:
            raise RetrievalError("PubMed EFetch returned a citation without a valid PMID")
        identifiers = {"pmid": pmid}
        raw_ids = {n.get("IdType"): xml_text(n) for n in identifier_nodes}
        raw_doi = raw_ids.get("doi") or xml_text(article.find("./ELocationID[@EIdType='doi']"))
        for kind, value in (("doi", normalize_doi(raw_doi)), ("pmcid", normalize_pmcid(raw_ids.get("pmc")))):
            if value:
                identifiers[kind] = value
        abstract_parts = []
        for part in article.findall("./Abstract/AbstractText"):
            content = xml_text(part)
            if content:
                label = part.get("Label")
                abstract_parts.append(f"{label}: {content}" if label else content)
        year_source = (article.findtext(date_path + "/Year") or article.findtext(date_path + "/MedlineDate")
                       or article.findtext("./ArticleDate/Year") or "")
        year_match = re.search(r"\b\d{4}\b", year_source)
        authors = []
        for author in article.findall("./AuthorList/Author"):
            name = author.findtext("CollectiveName") or " ".join(
                filter(None, (author.findtext("ForeName") or author.findtext("Initials"), author.findtext("LastName")))
            )
            if name:
                authors.append(name)
        yield {
            "native_id": pmid, "identifiers": identifiers,
            "metadata": {
                "title": xml_text(article.find("ArticleTitle")) or xml_text(article.find("./Book/BookTitle")),
                "year": int(year_match.group()) if year_match else None,
                "abstract": "\n".join(abstract_parts) or None, "authors": authors,
                "publication_type": [xml_text(t) for t in article.findall("./PublicationTypeList/PublicationType")],
            },
        }


def fetch_pubmed_metadata(checkpoint, client, config):
    desired = set()
    for query in config["queries"]:
        if query["database"] == "pubmed":
            records, _ = checkpoint.records(query["id"])
            desired.update(records)
    saved = {row[0] for row in checkpoint.db.execute("SELECT id FROM metadata")}
    pending = sorted(desired - saved, key=int)
    events = [json.loads(row[0]) for row in checkpoint.db.execute("SELECT event FROM metadata_events")]
    deadline = max((event.get("retry_not_before") or "" for event in events), default="")
    if pending and deadline and datetime.fromisoformat(deadline) > datetime.now(timezone.utc):
        raise RetrievalError(f"Provider asked to wait until {deadline}. No request was sent.")
    if not pending and not events:
        checkpoint.pubmed_metadata([], {"at": now(), "request": None, "saved_count": 0, "error": None})
    for start in range(0, len(pending), 100):
        batch = pending[start:start + 100]
        request = {"db": "pubmed", "retmode": "xml", "id": ",".join(batch)}
        try:
            rows = list(pubmed_metadata_records(client.get(EFETCH, request, xml=True)))
            returned = Counter(row["native_id"] for row in rows)
            requested = set(batch)
            valid = [r for r in rows if r["native_id"] in requested and returned[r["native_id"]] == 1]
            missing = sorted(requested - {r["native_id"] for r in valid}, key=int)
            unexpected = sorted((set(returned) - requested) | {k for k in returned if returned[k] > 1}, key=int)
            error = f"Missing or ambiguous PMIDs: {missing}; unexpected or repeated PMIDs: {unexpected}" if (
                missing or unexpected) else None
            if unexpected and not missing:
                # Keep the batch retryable if every requested ID was returned but extra IDs were present.
                valid = []
            checkpoint.pubmed_metadata(
                valid, {"at": now(), "request": request, "saved_count": len(valid), "error": error}
            )
        except (RetrievalError, KeyboardInterrupt) as exc:
            checkpoint.pubmed_metadata(
                [], {"at": now(), "request": request, "saved_count": 0, "error": str(exc) or "Interrupted by operator",
                     "retry_not_before": getattr(exc, "retry_not_before", None)}
            )
            raise
        if error:
            raise RetrievalError(error)


def write_atomic(path, chunks):
    temporary = None
    digest = hashlib.sha256()
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            for chunk in chunks:
                encoded = chunk.encode("utf-8")
                handle.write(encoded)
                digest.update(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return digest.hexdigest()


def export(checkpoint, config):
    manifest = {
        "schema_version": SCHEMA_VERSION, "protocol": config["protocol"], "stage": config["stage"],
        "publication_cutoff": config["publication_cutoff"], "earliest_publication_date": config["earliest_publication_date"],
        "calibration_status": config["calibration_status"],
        "status": "complete", "queries": [], "files": {}, "exported_at": now(),
    }
    discoveries = {}
    for query in config["queries"]:
        _, state = checkpoint.state(query["id"])
        records, pages = checkpoint.records(query["id"])
        db = query["database"]
        if state["status"] == "running":
            state["status"] = "interrupted"
            state["errors"].append({"at": now(), "reason": "Process ended before recording a terminal status"})
        if state["status"] != "complete":
            manifest["status"] = "partial"
        initial = query_params(query, config)
        manifest["queries"].append({
            "query": query, "documentation": DOCUMENTATION[db], "endpoint": ENDPOINTS[db],
            **state, "initial_request": initial, "page_log": pages, "unique_count": len(records),
            "duplicate_count": state["returned_count"] - len(records),
        })
        for native_id, record in records.items():
            item = discoveries.setdefault((db, native_id), {"identifiers": {}, "provenance": []})
            path = {"query_id": query["id"], "partitions": sorted(record["partitions"])}
            if db in {"europe_pmc", "crossref"}:
                path["pages"] = sorted(record["pages"])
            item["provenance"].append(path)
            for kind, ids in record["identifiers"].items():
                item["identifiers"].setdefault(kind, set()).update(ids)
            if "metadata" in record:
                item.setdefault("metadata", record["metadata"])
                if db in {"europe_pmc", "crossref"}:
                    item.setdefault("metadata_provenance", {
                        "query_id": query["id"], "page": min(record["pages"]), "endpoint": ENDPOINTS[db],
                    })
    metadata_events = [json.loads(row[0]) for row in checkpoint.db.execute("SELECT event FROM metadata_events")]
    manifest["pubmed_metadata"] = {
        "endpoint": EFETCH, "events": metadata_events, "available_count": 0,
        "requested_input_count": sum(db == "pubmed" for db, _ in discoveries),
        "status": "not_requested" if not metadata_events else "partial",
    }
    for identifier, serialized in checkpoint.db.execute("SELECT id,data FROM metadata"):
        item = discoveries.get(("pubmed", identifier))
        if item is not None:
            data = json.loads(serialized)
            item["metadata"] = data["metadata"]
            for kind, value in data["identifiers"].items():
                item["identifiers"].setdefault(kind, set()).add(value)
            manifest["pubmed_metadata"]["available_count"] += 1
    pm = manifest["pubmed_metadata"]
    if metadata_events and pm["available_count"] == pm["requested_input_count"]:
        pm["status"] = "complete" if not metadata_events[-1]["error"] else "partial"
    if {"pubmed", "europe_pmc"} <= {query["database"] for query in config["queries"]}:
        pubmed_pmids = {identifier for db, identifier in discoveries if db == "pubmed"}
        europe_pmc_hits = [item["identifiers"].get("pmid", set()) for (db, _), item in discoveries.items()
                           if db == "europe_pmc"]
        shared = pubmed_pmids.intersection(set().union(*europe_pmc_hits))
        statuses = [query["status"] for query in manifest["queries"]
                    if query["query"]["database"] in {"pubmed", "europe_pmc"}]
        manifest["pubmed_europe_pmc_overlap"] = {
            "basis": "exact normalized PMID among records retrieved so far",
            "query_status": "complete" if all(status == "complete" for status in statuses) else "partial",
            "shared_distinct_pmid_count": len(shared),
            "europe_pmc_records_with_shared_pmid_count": sum(bool(ids & shared) for ids in europe_pmc_hits),
        }
    public = []
    screening = []
    for (db, identifier), item in sorted(discoveries.items()):
        record = {"database": db, "native_id": identifier,
                  "identifiers": {kind: sorted(ids) for kind, ids in item["identifiers"].items()},
                  "provenance": sorted(item["provenance"], key=lambda path: path["query_id"])}
        public.append(record)
        if "metadata" in item:
            screening.append({"database": db, "native_id": identifier, **item["metadata"]})
            if "metadata_provenance" in item:
                screening[-1]["metadata_provenance"] = item["metadata_provenance"]
    for name, rows in (("records.jsonl", public), ("metadata.jsonl", screening)):
        digest = write_atomic(checkpoint.output / name, (json_text(row) + "\n" for row in rows))
        manifest["files"][name] = {"sha256": digest, "rows": len(rows)}
    manifest["discovery_count"] = len(public)
    write_atomic(checkpoint.output / "manifest.json", (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",))
    return manifest


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, required=True, help="frozen protocol Markdown or JSON")
    parser.add_argument("--stage", required=True, help="edition stage, e.g. v0.3")
    parser.add_argument("--database", choices=DOCUMENTATION, help="run only the selected adapter")
    parser.add_argument("--output-dir", type=Path, help="working output (default: work/literature/<protocol>/<stage>)")
    parser.add_argument("--resume", action="store_true", help="continue from an existing checkpoint")
    parser.add_argument("--dry-run", action="store_true", help="print exact initial adapter requests without network access")
    parser.add_argument("--export-only", action="store_true", help="rebuild reports from an existing checkpoint, without network access")
    parser.add_argument("--metadata", action="store_true", help="look up PubMed screening metadata after discovery")
    return parser.parse_args(argv)


def main(argv=None, *, client=None):
    args = arguments(argv)
    checkpoint = None
    try:
        config = load_protocol(args.protocol, args.stage)
        selected = [q for q in config["queries"] if not args.database or q["database"] == args.database]
        if not selected:
            raise ValueError(f"No {args.database} queries for {args.stage}")
        if args.dry_run:
            for query in selected:
                print(json_text({
                    "query_id": query["id"], "endpoint": ENDPOINTS[query["database"]],
                    "params": query_params(query, config),
                }))
            return 0
        if config["calibration_status"] != "complete" or not config["publication_cutoff"]:
            raise ValueError("Complete protocol calibration and record the actual formal search cutoff before retrieval.")
        output = args.output_dir or Path("work") / "literature" / config["protocol"] / args.stage
        checkpoint = Checkpoint(output, config, args.resume or args.export_only)
        client = client or Client()
        if isinstance(client, Client) and not args.export_only:
            checkpoint.restore_cooldown(client, config)
        exit_code = 0
        try:
            for query in ([] if args.export_only else selected):
                try:
                    run_query(checkpoint, client, config, query)
                except RetrievalError as exc:
                    print(f'{query["id"]}: {exc}', file=sys.stderr)
                    exit_code = 1
            if args.metadata and args.database in (None, "pubmed") and not args.export_only:
                try:
                    fetch_pubmed_metadata(checkpoint, client, config)
                except RetrievalError as exc:
                    print(f"PubMed metadata: {exc}", file=sys.stderr)
                    exit_code = 1
        except KeyboardInterrupt:
            exit_code = 130
        finally:
            manifest = export(checkpoint, config)
            print(f'{manifest["status"]}: {manifest["discovery_count"]} unique database records; {output / "manifest.json"}')
        return exit_code
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, RetrievalError) as exc:
        print(f"Retrieval stopped: {exc}", file=sys.stderr)
        return 2
    finally:
        if checkpoint is not None:
            checkpoint.close()


if __name__ == "__main__":
    sys.exit(main())
