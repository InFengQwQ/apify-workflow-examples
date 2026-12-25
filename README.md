# Apify workflow examples

Four small, ready-to-run inputs for auditing job exports, UK procurement notice changes and Google Trends comparisons. No scraping setup is required for the three saved-export examples.

| Workflow | Input | Expected result | Price per completed report |
| --- | --- | --- | --- |
| [DACH Job Brief](https://apify.com/infengqwq/dach-job-brief) | [Synthetic job exports](examples/dach-job-changes.json) | One added job, one changed job, one missing listing; duplicates are collapsed. | $0.02 |
| [DACH Job Brief: Factpipe](https://apify.com/infengqwq/dach-job-brief#compare-two-factpipe-exports) | [Synthetic Greenhouse exports](examples/dach-factpipe.json) | One added job, one changed job, one not returned; one company is unknown. | $0.02 |
| [UK Find a Tender Audit](https://apify.com/infengqwq/uk-tender-watchlist-audit) | [Public procurement identifier](examples/uk-tender-notices.json) | A chronological audit of published notice changes, including recorded deadlines. Results depend on the current source. | $0.01 |
| [Google Trends Scale Audit](https://apify.com/infengqwq/trends-scale-audit) | [Synthetic comparison exports](examples/trends-scale-audit.json) | An inconsistent rounding model: the three charts cannot share the assumed scale relationships. | $0.02 |

## Compare two recruiting exports

Save earlier and later [Career Site Jobs](https://apify.com/eurojobdata/career-site-jobs) exports for the same search in Germany, Austria or Switzerland. Preserve the query, capture time, collection status and jobs. Replace the fictional records in the example. A missing listing means it is absent from that export, not necessarily that hiring has stopped. Use complete, comparable exports and omit personal data, signed URLs and job descriptions.

[Run the example on Apify](https://apify.com/infengqwq/dach-job-brief/examples/compare-two-dach-data-engineer-job-exports).

### Compare Factpipe Greenhouse exports

Try the [prepared fictional payload](examples/dach-factpipe.json) in the Actor's full JSON input editor without collecting jobs. No upstream account is needed for this fictional input; the Actor run itself requires an Apify account and can be charged. It produces one new, one changed and one not-returned job. An unknown company stays unknown.

For your own exports, save the original INPUT and complete JSON array from each [Factpipe ATS Jobs Feed](https://apify.com/factpipe/ats-jobs-feed) search. Use matching title-only Greenhouse queries with ISO DACH country filters, the same cap, and `includeDescription: false` and `sinceLastRun: false`. No live, rolling or incremental filters. See the [supported profile](https://apify.com/infengqwq/dach-job-brief#compare-two-factpipe-exports).

Prepare the exports locally with the standard-library [file helper](prepare_factpipe.py). Here are entirely fictional original files: [query](examples/factpipe-query.json), [earlier rows](examples/factpipe-earlier.json), [later rows](examples/factpipe-later.json).

```sh
python prepare_factpipe.py \
  --previous examples/factpipe-query.json examples/factpipe-earlier.json 2026-12-21T12:00:00Z ok \
  --current examples/factpipe-query.json examples/factpipe-later.json 2026-12-22T12:00:00Z ok > ../factpipe-upload.json
```

Replace the files and timestamps with your own. Keep private source exports and generated payloads outside the repository. Mark incomplete or failed exports accordingly; never upload raw Factpipe arrays, descriptions, snippets, personal data or credentials. The helper keeps only the report fields and drops unused metadata; it does not fetch URLs, prove provenance or replace the Actor's full input validation. Inspect the output locally, then paste it into the full JSON input editor. Upstream collection is separate and can incur charges; the comparison is $0.02 per completed report. Not returned does not mean closed.

## Audit UK tender notice changes

Replace the sample OCID with 1–10 identifiers from Find a Tender. The report reads published release history rather than searching for new opportunities. The example uses a public procurement identifier from Find a Tender. Source: [UK Government open contracting data](https://www.gov.uk/government/publications/open-contracting), [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).

Historical example: ESPO moved a tender’s submission deadline from [22 January 2026](https://www.find-tender.service.gov.uk/Notice/084772-2025) to [26 January 2026](https://www.find-tender.service.gov.uk/Notice/086076-2025). The audit returns the change alongside linked evidence and a report on the notice history examined.

[Run the example on Apify](https://apify.com/infengqwq/uk-tender-watchlist-audit/examples/check-uk-tender-deadline-changes).

### Prepare a watchlist from notice numbers or links

Use the free [notice-to-watchlist helper](tools/prepare_watchlist.py) (Python 3.10+, standard library only). Download the file and run this command from the containing directory:

```sh
python prepare_watchlist.py \
  'https://www.find-tender.service.gov.uk/Notice/086076-2025' \
  '026729-2026' > ../watchlist-input.json
```

These historical references produce `{"watchlist":[{"ocid":"ocds-h6vhtk-051bce"},{"ocid":"ocds-h6vhtk-059100"}]}`. The tool accepts 1–10 saved references: notice IDs, printed numbers such as `2025/S 000-084772`, official HTTPS notice/PDF links or exact OCIDs. Multiple notices from the same procurement are deduplicated. If you already reviewed a specific notice, explicitly select it as a baseline:

```sh
python prepare_watchlist.py --since-reviewed '2025/S 000-084772'
```

This returns `{"watchlist":[{"ocid":"ocds-h6vhtk-051bce","baseline":"084772-2025"}]}`. The tool never assumes a baseline and refuses different reviewed baselines for the same procurement. A known OCID needs no network request in full-history mode.

The helper makes a bounded, read-only request to the [official individual notice API](https://www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages/084772-2025) for each distinct notice (at least one second apart; at most 2 MiB per response and 16 MiB total). It does not follow submitted URLs or redirects, forward URL query strings or fragments, use credentials, retain source responses or start an Actor. Ambiguous or failed responses produce no partial watchlist. It is not a tender search or ongoing monitoring tool.

Inspect your prepared JSON locally, then paste it into the [Actor input](https://apify.com/infengqwq/uk-tender-watchlist-audit/input) when ready to run the full audit. The preparation tool is free; a separate Actor run costs $0.01 per completed report for up to 10 distinct procurement IDs. Incomplete reports do not trigger the report fee. Keep your own watchlist outside public repositories.

## Check Google Trends exports before merging

Paste two or more saved comparison CSVs with matching settings and time coverage into the input, and identify their original scope. Shared nonzero terms can constrain relative chart scales. The sample is deliberately inconsistent under the declared integer-rounding model; weak connectivity or unknown scope can leave a comparison unresolved. The audit does not collect data or recover absolute search volumes.

[Run the anchor-check example](https://apify.com/infengqwq/trends-scale-audit/examples/check-google-trends-anchors-before-merging-csv-charts) or [compare keyword rankings](https://apify.com/infengqwq/trends-scale-audit/examples/compare-keyword-rankings-across-google-trends-csv-exports).

### Prepare your own CSV files without Python

Open the [standalone CSV preparation tool](tools/prepare-trends.html) file page, download the raw file as `prepare-trends.html`, then open it on your computer.

Choose 2–12 original **Interest over time** CSV exports (up to 5 keyword series per chart). The page checks matching category, geography, frequency and observation dates. Supply the original query property and requested time window when known, and leave uncertain scope as assumed. Review and download the prepared JSON. The page works locally, without login or network requests, and does not normalize charts or determine whether their scales are compatible.

Paste the JSON into the [Actor input](https://apify.com/infengqwq/trends-scale-audit/input) only if you want to run the full audit. This is a separate $0.02-per-completed-report run; the preparation tool is free and starts no run. Incomplete reports do not trigger the report fee. Keep private exports off public repositories.

[Check a shared anchor in a spreadsheet](guides/check-google-trends-anchor-scale.md) before stitching saved charts together.

## Run from Python

Requires Python 3.10+ and no third-party packages. Run these commands from the repository root.

```bash
python run_example.py dach
python run_example.py dach-factpipe
python run_example.py uk
python run_example.py trends
```

These commands only preview inputs. To actually start one potentially chargeable run, set `APIFY_TOKEN` from [Apify Console API settings](https://console.apify.com/settings/integrations) in your local environment and add the explicit `--run` flag:

```bash
python run_example.py dach --run
```

A successful run prints its JSON report. The requests set a pay-per-event charge cap: $0.02 for the job and Trends reports, $0.01 for the UK report. Check the linked Actor's pricing before running. An incomplete input may produce no billable report. If a run takes longer than the local polling window, use the printed run ID to inspect it; do not automatically submit it again. Never commit your API token or private exports.

### Use your own prepared JSON

The same [Python runner](run_example.py) also accepts a local file instead of a bundled example. Use the JSON prepared by the notice, CSV or Factpipe helper above:

```bash
python run_example.py uk --input ../watchlist-input.json
python run_example.py trends --input ../trends-input.json
python run_example.py dach-factpipe --input ../factpipe-upload.json
```

These are free local previews: no login, API token or network request. The runner prints the selected Actor, charge cap and parsed input. It accepts UTF-8 JSON objects up to 8 MiB and rejects malformed JSON, duplicate keys, non-finite values and gross input-profile mismatches. The Actor still performs the full input validation. Do not share preview output containing your private data.

After reviewing the preview, use the same command with `--run` only if you want to start a potentially chargeable report using your own locally configured `APIFY_TOKEN`. For example:

```bash
python run_example.py uk --input ../watchlist-input.json --run
```

The existing charge caps remain $0.01 for UK and $0.02 for DACH and Trends. There is no automatic resubmission. Keep prepared files outside public repositories.

## Run from a shell

The equivalent single DACH request uses the official [Apify run endpoint](https://docs.apify.com/api/v2/actors-runs-post):

```bash
curl --fail-with-body -X POST \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H 'Content-Type: application/json' \
  --data-binary @examples/dach-job-changes.json \
  'https://api.apify.com/v2/acts/infengqwq~dach-job-brief/runs?maxTotalChargeUsd=0.02&waitForFinish=60'
```

To inspect the run, copy its `data.id` into `RUN_ID`. When the status is `SUCCEEDED`, copy `data.defaultKeyValueStoreId` into `STORE_ID` and retrieve the report:

```bash
curl --fail-with-body -H "Authorization: Bearer $APIFY_TOKEN" \
  "https://api.apify.com/v2/actor-runs/$RUN_ID"

curl --fail-with-body -H "Authorization: Bearer $APIFY_TOKEN" \
  "https://api.apify.com/v2/key-value-stores/$STORE_ID/records/OUTPUT"
```

API references: [get a run](https://docs.apify.com/api/v2/actor-run-get), [get a key-value store record](https://docs.apify.com/api/v2/key-value-store-record-get).

## License

The original example code and synthetic inputs are available under the [MIT License](LICENSE). The UK example references a public Find a Tender notice; source data retains its own licensing terms.
