# Pay Grid

[Pay Grid](https://coolcode.ca/paygrid/) compares historical annual salary rates in the Canadian core public administration. The [range chart](https://coolcode.ca/paygrid/ranges/) places each published step on one dollar scale.

<!-- coolcode:guide -->
Try the $100,000 target to see which steps reach six figures. Compare two levels on the same date, or stay at one step and follow its adjustments over time. The chart starts on June 20, 2025, the last day covered by all three saved agreements. Move ahead two days to see the new EC rates and why the earlier administration tables drop out. Each level links to its complete schedule and the official English and French tables.
<!-- /coolcode:guide -->

## Reading the results

The [IT agreement](https://www.canada.ca/en/treasury-board-secretariat/topics/pay/collective-agreements/it.html#rates-it) supplies five information technology levels. The [EC agreement](https://www.canada.ca/en/treasury-board-secretariat/topics/pay/collective-agreements/ec.html#rates-ec) adds eight economics and social science levels. The [Program and Administrative Services agreement](https://www.canada.ca/en/treasury-board-secretariat/topics/pay/collective-agreements/pa.html#rates-as) adds seven Administrative Services, six Programme Administration and seven Clerical and Regulatory levels. The site uses two-digit level numbers throughout. Only reviewed annual scales with numbered fixed steps are included. AS-08 and PM-07 have ranges without fixed steps. Developmental scales, separate agencies, the RCMP SPS-ICT addendum and other groups are outside coverage.

An as-of date takes the last applicable row on or before that date, up to the stated expiry. The date comparison retains intermediate adjustments in source order, including adjustments on the same day. For example, IT-02 step 1 on December 22, 2024 moves from $85,640 to $85,854. The percentage uses the earlier rate as denominator. The source check date is separate from effective dates and agreement expiry. Check Treasury Board for any newer terms.

The range chart compares the two selected steps on one date. Dividing the annual gap by 12 gives a monthly average. A target filters levels by the first qualifying step. Steps and levels are specific to their group. The figures cannot determine pay progression, entitlement, take-home pay, overtime, allowances or retroactive amounts.

## Expand or customize

Keep the original IT edition at the root of `config/it.json`. Add a family under `also` with its name, agreement title, exact agreement code string, expiry, English and French URLs, common appendix anchor, complete list of supported levels, explicit exclusions and default level, step and dates. Review the annual captions and row formats in both languages. Extend the parser and fixtures for unfamiliar tables. Preserve previous editions separately before changing a covered agreement period.

Run `python3 scripts/collect.py` to refresh. The collector downloads each document once. It checks agreement identity, expiry, level coverage, step headings, amounts and the order of effective dates in both languages before replacing `web/data/rates.json`. Missing previous rows or changed step counts require review. The file retains IT at the root for existing readers. Each entry under `also` follows the same structure with dated rows, bilingual labels, whole-dollar salaries, source links and full-document SHA-256 hashes. All share the UTC check time. The [monthly workflow](.github/workflows/refresh.yml) runs on day 4 at 09:41 UTC and accepts manual dispatch. The schedule guard and independent hub watchdog monitor the collector.

## Test and publish

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Install `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py`. The build is offline. Successful main builds publish the comparison, range chart, level pages and sitemap. Maintainer commits use `911357+jsdyer@users.noreply.github.com` for both identities. Update hub metadata, links and monitoring when scope changes.

The browser computes selections locally. Shareable URLs include the selected dates, levels, steps and any target, so these may appear in browser history, shared links or site requests. The standard CoolCode counter records tool opens. No inputs are sent to Treasury Board.
