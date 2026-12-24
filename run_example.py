"""Preview a public example, or explicitly run one Actor with a charge cap."""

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
    parser.add_argument("--run", action="store_true", help="Start one potentially chargeable run")
    args = parser.parse_args()
    slug, filename, cap = EXAMPLES[args.example]
    payload = json.loads((ROOT / "examples" / filename).read_text(encoding="utf-8"))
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
