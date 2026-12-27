# Pay Grid

[Pay Grid](https://coolcode.ca/paygrid/) compares historical annual salary rates in the Canadian core public administration. The [range chart](https://coolcode.ca/paygrid/ranges/) places each published step on one dollar scale.

<!-- coolcode:guide -->
Try $100,000 on June 20, 2025. One nursing step comes within $34. Compare nearby steps on either side of your target with the chart of levels that reach it. Search by a job word such as customs or by a code such as FB-03. Each level links to its complete schedule and the English and French tables.
<!-- /coolcode:guide -->

## Find and compare a salary

Type a job or code into the finder and select a result using the keyboard or pointer. A new search result opens step 1 and that group’s example dates. The finder shows the final annual range and effective date for each level in the saved agreement. The search itself stays local. **Last change** picks the last two distinct effective dates, **First to last** selects both ends of the rate history and **One day** uses the second date twice.

[Compare EC-05 step 1 by pay period](https://coolcode.ca/paygrid/?level=EC-05&step=1&from=2024-06-22&to=2025-06-22&period=biweekly#comparison). Choose annual salary, average month or estimated gross biweekly pay. The selected unit follows a comparison link. Rate history and the JSON export always give the underlying annual figures. Changes are calculated before rounding. The step buttons use the second date and show the distance to the next and highest published steps.

[Compare two jobs on one date](https://coolcode.ca/paygrid/ranges/?a=EC-05&sa=5&b=EC-06&sb=1&date=2025-06-22#pair). Swap both levels and steps together. The two bars start at zero with the higher rate filling its bar. Changing a date can put a level outside the agreement. Check the replacement level if a message appears. Both comparisons can export a two-row CSV containing the dates, annual rates, derived estimates, agreement end dates and links to the corresponding Treasury Board tables.

## Reading the results

The saved schedules cover 90 levels in 17 groups from eight Treasury Board agreements. Open a level for direct bilingual links to its pay appendix. [June 20, 2025](https://coolcode.ca/paygrid/ranges/?date=2025-06-20&target=100000#near) is the last day covered by all eight. Later dates drop expired agreements. The last saved expiry is September 30, 2026. Verify any subsequent terms with the publisher.

- IT and EC cover information technology, economics and social science services.
- PA includes selected AS, PM, CR and IS levels. AS-08 and PM-07 have ranges without fixed steps.
- [Border Services](https://coolcode.ca/paygrid/fb-03/) and [Correctional Services](https://coolcode.ca/paygrid/cx-01/) cover FB and CX.
- SP covers selected agriculture, biological sciences, chemistry and physical sciences levels. NR adds engineering. Level 01 in these groups uses a range and is omitted.
- Health Services includes hospital and community health nursing, medical officers, medical specialists and psychology. The two nursing codes share one table. Search either NU-HOS or NU-CHN. The separate nurse practitioner grid and transfer timing are outside the comparison.

The site uses two-digit levels. Only reviewed annual scales with fixed numbered steps and explicit effective dates are included. Developmental scales, separate agencies, RCMP addenda and unlisted groups are outside coverage. Keyword suggestions help locate a classification. Check the job posting for its actual code.

An as-of date takes the last applicable row on or before that date, up to the stated expiry. The date comparison retains intermediate adjustments in source order, including adjustments on the same day. For example, IT-02 step 1 on December 22, 2024 moves from $85,640 to $85,854. The percentage uses the earlier rate as denominator. The source check date is separate from effective dates and agreement expiry. Check Treasury Board for any newer terms.

The range chart compares the two selected steps on one date. Dividing the annual gap by 12 gives a monthly average. The chart highlights the first qualifying step. The nearest list instead takes the closest published step per level, ranks by absolute dollar gap on either side of the target and keeps ties through fifth place. The search and target leave both comparison selectors available. Steps and levels are specific to their group. The figures cannot determine pay progression, entitlement, take-home pay, overtime, allowances or retroactive amounts.

The [EC-05 guide](https://coolcode.ca/paygrid/ec-05/) shows annual base salaries and differences between adjacent steps on the same effective date. Monthly averages divide the annual rate by 12. Gross biweekly estimates use the [federal public service divisor of 26.088](https://www.canada.ca/en/public-services-procurement/services/pay-pension/pay-administration/access-update-pay-details/how-public-service-pay-works.html), rounded to cents. These figures exclude overtime, allowances and deductions. A step link opens the date comparison. The adjacent-level links compare the top of one scale with the first step of the next on the EC-05 rate date.

## Expand or customize

Each salary schedule puts its own job group first in the list of levels. The hiring and wage links are ordinary HTML below the comparison or pay table. When updating `COMPETITION_GUIDES` in `scripts/pay_pages.py`, check the [Federal Competitions directory](https://coolcode.ca/federalcompetitions/classifications/) for a published guide before adding a level. Other levels link to the job search. Wage Window opens a regional nurse comparison, a software developer example or the inflation calculator. These links do not send your pay settings.

Keep the original IT edition at the root of `config/it.json`. Add a family under `also` with its name, agreement title, exact agreement code string, expiry, English and French URLs, common appendix anchor, complete list of supported levels, explicit exclusions and default level, step and dates. Review the annual captions and row formats in both languages. Extend the parser and fixtures for unfamiliar tables. Preserve previous editions separately before changing a covered agreement period.

Edit the occupation synonyms in `web/model.mjs` and examples in `web/index.html` when adding groups. The finder and annual tables derive all options from the rates file. Keep `web/salary.mjs` and `scripts/ec_salary.py` aligned with the cited federal conversion rule. The display, text and label fonts are Fraunces, DM Sans and IBM Plex Mono, served locally under their accompanying OFL terms in `web/fonts/`. The parser accepts bilingual date order, shared hospital and community nursing captions and the CX annual unit above its tables. It omits the nursing transfer footnotes only. Do not infer dates for signing-dependent rates or substitute a range endpoint for a step.

Run `python3 scripts/collect.py` to refresh. The collector downloads each document once. It checks agreement identity, expiry, level coverage, step headings, amounts and the order of effective dates in both languages before replacing `web/data/rates.json`. Missing previous rows or changed step counts require review. The file retains IT at the root for existing readers. Each entry under `also` follows the same structure with dated rows, bilingual labels, whole-dollar salaries, source links and full-document SHA-256 hashes. All share the UTC check time. The [monthly workflow](.github/workflows/refresh.yml) runs on day 4 at 09:41 UTC and accepts manual dispatch. The schedule guard and independent hub watchdog monitor the collector.

## Test and publish

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Install `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py`. The build is offline. Successful main builds publish the comparison, range chart, level pages and sitemap. Maintainer commits use `911357+jsdyer@users.noreply.github.com` for both identities. Update hub metadata, links and monitoring when scope changes.

The browser computes selections locally. Shareable URLs include the selected dates, levels, steps and any range search or target, so these may appear in browser history, shared links or site requests. The standard CoolCode counter records tool opens. No inputs are sent to Treasury Board.
