# Pay Grid

[Pay Grid](https://coolcode.ca/paygrid/) compares annual base salary rates in Appendix A of the Treasury Board of Canada Secretariat’s Information Technology (IT) collective agreement. Select a level, a pay step and two dates. No account or API key is required.

<!-- coolcode:guide -->
Pay Grid reads both official language versions of Treasury Board’s IT annual salary tables. Choose IT-01 through IT-05, keep the same step, and compare two dates from December 22, 2020 through the agreement’s stated expiry on December 21, 2025. Each result shows the source rows in order. For IT-02 step 1, December 22, 2024 lists $85,640 followed by a wage adjustment to $85,854. The IT-05 reference table includes its ninth step. Share the selection or export a JSON receipt with both sources and the date checked.
<!-- /coolcode:guide -->

## Reading the result

The two figures are Canadian-dollar annual pay rates for the selected classification and step. An as-of date uses the last applicable row on or before that date. Each comparison includes the full sequence from the effective date of the earlier result to the selected later date, including earlier adjustments sharing the same day. The change is the later annual rate minus the earlier annual rate, with the earlier rate as the percentage denominator. These two rates cannot establish the amount earned over the period, personal entitlement, pay increment dates, deductions, allowances, overtime or retroactive payments.

[English Appendix A](https://www.canada.ca/en/treasury-board-secretariat/topics/pay/collective-agreements/it.html#rates-it) and [French Appendix A](https://www.canada.ca/fr/secretariat-conseil-tresor/sujets/remuneration/conventions-collectives/it.html#rates-it) provide the figures. The pilot covers code 303 core public administration IT annual tables. It excludes separate agencies, other agreement groups, the RCMP SPS-ICT addendum, and hourly, daily or weekly pay tables. Each level has a static table of every step and effective row at `/paygrid/it-01/` through `/paygrid/it-05/`. The source-check date is separate from effective dates and the expiry stated in the agreement.

## Expand or customize

`config/it.json` records the source pair, reviewed group code, covered levels, expiry, Appendix anchor and default comparison. Values, date limits, step counts and same-day rows are derived from the official tables. A change in agreement identity, level coverage, lost source rows, differing official-language values, or malformed cells stops collection for review. To add a level, verify its explicitly captioned annual table in both languages and extend the reviewed levels list. Add a different agreement as its own dated edition, preserving its predecessor and avoiding ambiguous overlapping periods.

Run `python3 scripts/collect.py` to compare the English and French tables and write `web/data/rates.json` only after validation. Each source has a complete-document SHA-256. The public `data/rates.json` includes `checked_at` in UTC, `expiry`, the sources, bilingual row labels, ordered effective dates and whole-dollar annual rates. The [monthly workflow](.github/workflows/refresh.yml) checks on day 4 at 09:41 UTC and accepts manual dispatch; the [schedule guard](.github/workflows/schedule-guard.yml) monitors the collector and itself. A newer agreement requires an explicit coverage review before replacing this edition.

## Test and publish

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Install `tests/browser-requirements.txt` and Chromium, then run `python3 tests/browser_smoke.py` to check mobile and desktop, date boundaries, the ninth step, same-day order, persisted links and export provenance. The build is offline. Successful main-branch builds deploy Pages with the working comparison, five reference pages, canonical URLs and sitemap. Native maintainer commits use `911357+jsdyer@users.noreply.github.com` for author and committer. The hub owns catalogue registration and independent freshness monitoring.

The browser computes selections locally without persistent storage. The share URL contains the selected level, step and dates. The standard CoolCode counter records tool opens. None of the visitor’s inputs are sent to Treasury Board.

Each level page lists the final annual rates as step links above the historical table. A link opens the same step in the date comparison. The effective date and agreement expiry bound what the saved rates can answer.
