"""Prepare two saved Factpipe Greenhouse JSON exports locally; never uploads."""
import argparse
import json
import sys
from pathlib import Path
import re
from urllib.parse import urlsplit

QUERY_KEYS = {"keywords", "keywordMatch", "keywordScope", "locations", "ats", "remote",
              "maxResults", "includeDescription", "sinceLastRun"}
HOSTS = {"boards.greenhouse.io", "job-boards.greenhouse.io", "job-boards.eu.greenhouse.io"}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key.")
    return obj


def nonfinite(_):
    raise ValueError("Non-finite JSON number.")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique_object, parse_constant=nonfinite)


def display(value):
    if not isinstance(value, str):
        raise ValueError("Expected text.")
    return value.strip(" ")


def project(row):
    if row["ats"] != "greenhouse":
        raise ValueError("Expected a Greenhouse row.")
    url = row["job_url"]
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if (not isinstance(url, str) or not re.fullmatch(r"https://[a-z0-9.-]+/[A-Za-z0-9][A-Za-z0-9_-]*/jobs/[0-9]+/?", url)
            or parts.scheme != "https" or parts.netloc not in HOSTS or parts.query or parts.fragment
            or len(path) != 3 or path[1] != "jobs" or not path[2].isascii()
            or not path[2].isdigit() or row["job_id"] != f"greenhouse:{path[0]}:{path[2]}"):
        raise ValueError("Expected a matching direct Greenhouse job ID and URL.")
    if not isinstance(row["locations"], list) or not isinstance(row["country_codes"], list):
        raise ValueError("Expected separate location and country arrays.")
    if row.get("posted_at") is not None and not isinstance(row["posted_at"], str):
        raise ValueError("Expected a source posting timestamp or null.")
    if not isinstance(row["fetched_at"], str):
        raise ValueError("Expected a source fetch timestamp.")
    name = row["company_name"]
    return {"id": row["job_id"], "title": display(row["title"]),
            "company": {"name": display(name)} if name is not None else {},
            "url": url, "postedAt": row.get("posted_at"), "fetchedAt": row["fetched_at"],
            "locations": [{"raw": display(x)} for x in row["locations"]]
                         + [{"countryCode": display(x)} for x in row["country_codes"]]}


def snapshot(query, rows, captured_at, status):
    if (not isinstance(query, dict) or query.keys() - QUERY_KEYS
            or query.get("keywordScope") != "title" or query.get("ats") != ["greenhouse"]
            or query.get("includeDescription") is not False or query.get("sinceLastRun") is not False):
        raise ValueError("Use only the documented indexed Greenhouse query profile.")
    keywords, countries, cap = query.get("keywords"), query.get("locations"), query.get("maxResults", 100)
    if (not isinstance(keywords, list) or not 1 <= len(keywords) <= 20
            or any(not isinstance(x, str) or not 1 <= len(x.strip()) <= 80 for x in keywords)
            or not isinstance(countries, list) or not countries or any(x not in ("DE", "AT", "CH") for x in countries)
            or type(cap) is not int or not 1 <= cap <= 500
            or query.get("keywordMatch", "any") != "any" or query.get("remote", "any") != "any"):
        raise ValueError("Unsupported query fields.")
    if status not in ("ok", "partial", "failed"):
        raise ValueError("Expected export status ok, partial or failed.")
    if rows is None:
        if status == "ok":
            raise ValueError("Successful exports need an array, even if empty.")
        jobs = None
    else:
        if not isinstance(rows, list) or len(rows) > 500:
            raise ValueError("Expected an export array of at most 500 rows.")
        jobs = [project(row) for row in rows]
    return {"factpipeQuery": query, "capturedAt": captured_at, "status": status, "jobs": jobs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ("previous", "current"):
        parser.add_argument("--" + side, nargs=4, required=True,
                            metavar=("QUERY", "EXPORT", "CAPTURED_AT", "STATUS"))
    args = parser.parse_args()
    try:
        payload = {}
        for side in ("previous", "current"):
            query, export, stamp, status = getattr(args, side)
            payload[side] = snapshot(read(query), read(export), stamp, status)
        # Project only; the hosted Actor performs complete query and row validation.
        result = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        parser.exit(1, "Invalid export or unsupported query. No payload produced.\n")
    print(result)


if __name__ == "__main__":
    main()
