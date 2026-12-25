# Check a Google Trends anchor before merging CSV files

Two Google Trends charts can contain the same keyword and still disagree about how to put their values on one scale. A quick check is to compare the shared keyword on several matching dates, rather than multiplying every value by one average ratio.

[Google explains](https://support.google.com/trends/answer/4365533) that Trends reports relative interest on a 0–100 scale, using sampled searches. Make sure both exports use the same location, dates, time resolution, category, search property and keyword or topic identity. Use the original exports, not charts that have already been rescaled.

If you already downloaded CSV charts, the [local preparation tool](../tools/prepare-trends.html) packages them for the full audit without needing Python or an account. Download the raw HTML and open it on your computer. This free preparation step does not upload data, start a run or establish scale compatibility.

## Try it in a spreadsheet

Here are two fictional observations of the same anchor:

| Date | Chart A | Chart B | Lower factor | Upper factor |
| --- | ---: | ---: | ---: | ---: |
| Day 1 | 40 | 80 | 0.4907 | 0.5094 |
| Day 2 | 60 | 100 | 0.5920 | 0.6080 |

Suppose both charts observe the same underlying relative interest, with nearest-integer rounding as the only difference after rescaling. If Chart B is to be multiplied onto Chart A's scale, a displayed pair `a,b` permits a factor from `(a−0.5)/(b+0.5)` to `(a+0.5)/(b−0.5)`.

Put the two original integer values in columns B and C. For valid **positive integer** observations, use these formulas in D2 and E2, then fill down:

```
=(B2-0.5)/(C2+0.5)
=(B2+0.5)/(C2-0.5)
```

Leave both result cells blank for a skipped row. Skip zero, `<1`, missing values and unfinished periods rather than treating them as comparable numbers. If no valid paired observations remain, stop; there is no usable anchor evidence.

For the two example rows, `=MAX(D2:D3)` gives 0.5920 and `=MIN(E2:E3)` gives 0.5094 (rounded for display). The lower limit exceeds the upper limit. An average factor would still produce a chart, but no single factor fits both observations under this model.

Replace 60 with 50 and the limits overlap. That does not prove the charts are accurate; it only means the assumed model has not been contradicted by these paired values. Sampling variation and different settings can cause disagreements, so an inconsistent result is a reason to inspect the exports, not proof of bad data. Relative interest is not absolute search volume.

For three or more charts, a pair can pass this test while the full network of shared terms still contains a contradiction. The [Google Trends Scale Audit example](https://apify.com/infengqwq/trends-scale-audit/examples/check-google-trends-anchors-before-merging-csv-charts) illustrates that problem without checking each overlap by hand. The Actor uses your existing exports; it does not fetch Google. Its current price is $0.02 per completed report.

If you already have access to Google's [consistently scaled Trends API alpha](https://developers.google.com/search/apis/trends), this independent-chart rescaling step is not needed for compatible API outputs.
