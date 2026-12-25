"""Preview an example or local input file, or explicitly run one Actor with a charge cap."""

import argparse
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
API = "https://api.apify.com/v2"
EXAMPLES = {
    "dach": ("dach-job-brief", "dach-job-changes.json", "0.02"),
    "dach-factpipe": ("dach-job-brief", "dach-factpipe.json", "0.02"),
    "uk": ("uk-tender-watchlist-audit", "uk-tender-notices.json", "0.01"),
    "trends": ("trends-scale-audit", "trends-scale-audit.json", "0.02"),
}
ACTIVE = {"READY", "RUNNING", "TIMING-OUT", "ABORTING"}
MAX_LOCAL_INPUT = 8 * 1024 * 1024


class InputError(ValueError):
    """Fixed local input diagnostic; never include filenames or content."""


def unique_pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise InputError("Input JSON contains duplicate object keys.")
    return result


def nonfinite(_):
    raise InputError("Input JSON contains a non-finite number.")


def read_input(path):
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_LOCAL_INPUT + 1)
        if len(raw) > MAX_LOCAL_INPUT:
            raise InputError("Input file exceeds the local 8 MiB size limit.")
        payload = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_pairs,
                             parse_constant=nonfinite)
        # JSON permits exponents beyond the float range in some parsers.
        json.dumps(payload, allow_nan=False)
    except InputError:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError):
        raise InputError("Cannot read a valid local UTF-8 JSON input object.") from None
    if not isinstance(payload, dict):
        raise InputError("Expected a top-level JSON object, not an array or scalar.")
    return payload


def check_input_profile(slug, payload):
    if slug == "dach-job-brief":
        valid = isinstance(payload.get("previous"), dict) and isinstance(payload.get("current"), dict)
    elif slug == "uk-tender-watchlist-audit":
        valid = isinstance(payload.get("watchlist"), list) and bool(payload["watchlist"])
    elif slug == "trends-scale-audit":
        csv_profile = payload.get("csvExports")
        valid = (isinstance(csv_profile, dict) and isinstance(csv_profile.get("exports"), list)
                 and bool(csv_profile["exports"])) or (
            isinstance(payload.get("batches"), list) and bool(payload["batches"]))
    else:
        valid = False
    if not valid:
        raise InputError("Input does not match the selected Actor\u2019s top-level profile.")



class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(path, token, payload=None, *, timeout=75):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = Request(API + path, data=data, headers=headers)
    with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
        return json.load(response)


def run_example(slug, cap, payload, token, *, request=request_json):
    query = urlencode({"maxTotalChargeUsd": cap, "waitForFinish": 60})
    actor = quote(f"infengqwq~{slug}", safe="~")
    run = request(f"/acts/{actor}/runs?{query}", token, payload)["data"]
    run_id = quote(run["id"], safe="")
    print(f"Run ID: {run['id']}", file=sys.stderr)
    deadline = time.monotonic() + 120
    while run["status"] in ACTIVE:
        if time.monotonic() >= deadline:
            raise RuntimeError("Still running; inspect the run ID above.")
        time.sleep(3)
        run = request(f"/actor-runs/{run_id}", token, timeout=30)["data"]
    if run["status"] != "SUCCEEDED":
        raise RuntimeError(f"Run ended with status {run['status']}.")
    store = quote(run["defaultKeyValueStoreId"], safe="")
    return request(f"/key-value-stores/{store}/records/OUTPUT", token, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", choices=EXAMPLES)
    parser.add_argument("--input", type=Path, metavar="FILE",
                        help="Use a local prepared JSON file instead of the included example")
    parser.add_argument("--run", action="store_true", help="Start one potentially chargeable run")
    args = parser.parse_args()
    slug, filename, cap = EXAMPLES[args.example]
    try:
        payload = read_input(args.input if args.input is not None else ROOT / "examples" / filename)
        check_input_profile(slug, payload)
    except InputError as error:
        parser.exit(2, f"{error}\nNo Actor run was started.\n")
    if not args.run:
        result = {"actor": f"infengqwq/{slug}", "maxTotalChargeUsd": cap, "input": payload}
    else:
        token = os.environ.get("APIFY_TOKEN")
        if not token:
            parser.error("Set APIFY_TOKEN before running.")
        try:
            result = run_example(slug, cap, payload, token)
        except (HTTPError, URLError, TimeoutError, RuntimeError, ValueError, KeyError) as error:
            parser.exit(1, f"Run not completed: {error}\nDo not automatically resubmit.\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
