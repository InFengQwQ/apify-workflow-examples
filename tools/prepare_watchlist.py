"""Turn selected Find a Tender notice references into the existing Actor input.

Only exact public notice identifiers are looked up. No token, subscription,
Actor run, crawl, or persistent watchlist is created.
"""
import argparse
import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HOST = "www.find-tender.service.gov.uk"
BASE = f"https://{HOST}/api/1.0/ocdsReleasePackages/"
NOTICE = re.compile(r"[0-9]{6}-[0-9]{4}")
OCID = re.compile(r"ocds-h6vhtk-[0-9a-f]{6}")
PRINTED = re.compile(r"([0-9]{4})/S 000-([0-9]{6})")
MAX_ITEMS = 10
MAX_ONE = 2 * 1024**2
MAX_TOTAL = 16 * 1024**2
MIN_INTERVAL = 1.0


class PreparationError(ValueError):
    """Fixed diagnostics; do not repeat pasted values or query strings."""


def parse_reference(value):
    if not isinstance(value, str) or not value or len(value) > 2048:
        raise PreparationError("Expected a bounded notice reference or OCID.")
    # Reject rather than normalize control characters (urlsplit removes some).
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise PreparationError("Notice references cannot contain control characters.")
    value = value.strip(" ")
    if OCID.fullmatch(value):
        return "ocid", value
    if NOTICE.fullmatch(value):
        return "notice", value
    printed = PRINTED.fullmatch(value)
    if printed:
        return "notice", f"{printed[2]}-{printed[1]}"
    try:
        parts = urlsplit(value)
    except ValueError:
        raise PreparationError("Invalid Find a Tender notice reference.") from None
    if parts.scheme == "https" and parts.netloc == HOST:
        match = re.fullmatch(r"/Notice/([0-9]{6}-[0-9]{4})(?:/PDF)?/?", parts.path)
        if match:
            # Query/fragment (e.g. search navigation) are never used or forwarded.
            return "notice", match[1]
    raise PreparationError("Use a Find a Tender notice ID, official notice URL, printed notice number, or OCID.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_notice(notice, limit):
    if not NOTICE.fullmatch(notice):
        raise PreparationError("Invalid notice identifier.")
    # A fixed read-only official path; no user URL, query or credentials forwarded.
    request = Request(BASE + notice, headers={"Accept": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=20) as response:
            if response.status != 200 or response.geturl() != BASE + notice:
                raise PreparationError("Unexpected official notice response.")
            if response.headers.get_content_type() != "application/json":
                raise PreparationError("Expected an official OCDS JSON response.")
            data = response.read(limit + 1)
    except HTTPError as exc:
        if exc.code in (429, 503):
            raise PreparationError("Official service is rate-limited or unavailable; stop and retry later (respect Retry-After).") from None
        raise PreparationError("Official notice request failed; no further requests were made.") from None
    except (URLError, TimeoutError, OSError):
        raise PreparationError("Official notice could not be retrieved.") from None
    if len(data) > limit:
        raise PreparationError("Official notice response exceeds the local size budget.")
    return data


def unique_object(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise PreparationError("Official notice JSON has duplicate object keys.")
    return out


def nonfinite(_):
    raise PreparationError("Official notice JSON contains a non-finite number.")


def resolve_package(notice, data):
    try:
        pkg = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_object, parse_constant=nonfinite)
    except PreparationError:
        raise
    except (ValueError, RecursionError):
        raise PreparationError("Invalid official notice JSON.") from None
    if not isinstance(pkg, dict) or (pkg.get("links") is not None and pkg.get("links") != {}):
        raise PreparationError("Unexpected package or pagination for an individual notice.")
    releases = pkg.get("releases")
    if (not isinstance(releases, list) or len(releases) != 1 or not isinstance(releases[0], dict)
            or releases[0].get("id") != notice):
        raise PreparationError("Official response does not identify exactly the requested notice.")
    oid = releases[0].get("ocid")
    if not isinstance(oid, str) or not OCID.fullmatch(oid):
        raise PreparationError("Notice contains no supported Find a Tender procurement OCID.")
    return oid


def prepare(references, since_reviewed=False, *, fetch=fetch_notice, pause=time.sleep):
    if not isinstance(references, (list, tuple)) or not 1 <= len(references) <= MAX_ITEMS:
        raise PreparationError("Supply 1–10 references.")
    parsed = [parse_reference(ref) for ref in references]
    if since_reviewed and any(kind != "notice" for kind, _ in parsed):
        raise PreparationError("A reviewed baseline needs an actual notice reference for every procurement.")
    # Pre-check every input before making any public request.
    identities, watchlist = {}, {}
    remaining, requested = MAX_TOTAL, False
    for kind, value in parsed:
        if kind == "ocid":
            oid, baseline = value, None
        else:
            if value not in identities:
                if remaining <= 0:
                    raise PreparationError("Combined official response exceeds the local size budget.")
                if requested:
                    pause(MIN_INTERVAL)
                limit = min(remaining, MAX_ONE)
                data = fetch(value, limit)
                requested = True
                if not isinstance(data, bytes) or len(data) > limit:
                    raise PreparationError("Official notice response exceeds the local size budget.")
                remaining -= len(data)
                identities[value] = resolve_package(value, data)
            oid, baseline = identities[value], value if since_reviewed else None
        if oid in watchlist and watchlist[oid].get("baseline") != baseline:
            raise PreparationError("Several different reviewed notices belong to one procurement; choose one baseline.")
        watchlist[oid] = {"ocid": oid, **({"baseline": baseline} if baseline is not None else {})}
    return {"watchlist": list(watchlist.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", nargs="+", metavar="NOTICE_OR_OCID")
    parser.add_argument("--since-reviewed", action="store_true",
                        help="Use each supplied notice as an explicit baseline only if already reviewed.")
    args = parser.parse_args()
    try:
        data = prepare(args.references, args.since_reviewed)
    except PreparationError as exc:
        parser.exit(1, f"{exc} No watchlist prepared.\n")
    # Only the small Actor input is emitted; no source bodies or filenames.
    print(json.dumps(data, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
