"""EC-05 guide built from the same dated rows as the comparison tools."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from urllib.parse import urlencode

PAY_GUIDE = ('https://www.canada.ca/en/public-services-procurement/services/pay-pension/'
             'pay-administration/access-update-pay-details/how-public-service-pay-works.html')
PAY_PERIODS = Decimal('26.088')


def written(iso):
    day = date.fromisoformat(iso)
    return f"{day:%B} {day.day}, {day.year}"


def gross(annual, periods):
    amount = (Decimal(annual) / periods).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return f"${amount:,.2f}"


def comparisons(record, effective, money):
    """Compare the top of one scale with the start of the next on the same day."""
    def rates(level):
        return next((row['amounts'] for row in reversed(record['levels'].get(level, []))
                     if row['date'] <= effective), None)

    pairs = []
    for first, second in [('EC-04', 'EC-05'), ('EC-05', 'EC-06')]:
        a, b = rates(first), rates(second)
        if not a or not b:
            continue
        gap = a[-1] - b[0]
        difference = ('the same as' if gap == 0 else
                      f"{money(abs(gap))} {'more' if gap > 0 else 'less'} than")
        params = urlencode(dict(a=first, sa=len(a), b=second, sb=1, date=effective))
        pairs.append(f'<li><a href="../ranges/?{escape(params)}#pair">Compare {first} and {second}</a>'
                     f'<p>{first} step {len(a)} pays {difference} {second} step 1 per year.</p></li>')
    if not pairs:
        return ''
    return (f'<h2>How does EC-05 compare with other EC levels?</h2>'
            f'<p>Annual rates on {written(effective)}. These comparisons use the highest step of one level and the first step of the next.</p>'
            f'<ul class="ec-pairs">{"".join(pairs)}</ul>')


def salary_intro(record, money):
    row = record['levels']['EC-05'][-1]
    amounts, effective = row['amounts'], row['date']
    start = record['default']['from']
    low, high = money(amounts[0]), money(amounts[-1])
    title = 'EC-05 Salary and Pay Scale – Government of Canada'
    description = (f'EC-05 salaries range from {low} to {high} CAD per year under the '
                   f'{written(effective)} pay scale. Compare all {len(amounts)} steps, gross biweekly pay and the difference between steps.')
    steps = []
    for idx, amount in enumerate(amounts):
        delta = amount - amounts[idx - 1] if idx else None
        gap = '—' if delta is None else ('+' if delta >= 0 else '−') + money(abs(delta))
        params = urlencode({'level': 'EC-05', 'step': idx+1, 'from': start, 'to': effective})
        steps.append(f"""<tr><th scope="row"><a href="../?{escape(params)}">Step {idx+1}</a></th>
<td class="annual">{money(amount)}</td><td class="increase">{gap}</td>
<td class="period"><span>Monthly avg.</span>{gross(amount, 12)}</td>
<td class="period"><span>Biweekly</span>{gross(amount, PAY_PERIODS)}</td></tr>""")
    source = escape(record['sources']['en']['url'])
    intro = f"""<section class="hero ec-hero">
<p class="eyebrow">Government of Canada · {escape(record['family'])}</p>
<h1>EC-05 salary and pay scale</h1>
<p class="ec-range"><strong>{low} – {high}</strong> <span>CAD per year</span></p>
<p class="intro">Rates effective <strong>{written(effective)}</strong>. Agreement end date <strong>{written(record['expiry'])}</strong>.
Check <a href="{source}">Treasury Board</a> for later rates.</p>
{{{{COMMITMENTS}}}}</section>
<section class="guide-panel ec-sheet">
<h2>EC-05 salary by step</h2>
<p>Choose a step to compare its pay across dates. All amounts are before deductions.</p>
<table class="ec-steps" aria-label="EC-05 pay in Canadian dollars effective {written(effective)}">
<thead><tr><th scope="col">Step</th><th scope="col">Annual<span> salary</span></th>
<th scope="col">Increase<span> from prior step</span></th><th scope="col">Monthly average</th><th scope="col">Biweekly</th></tr></thead>
<tbody>{''.join(steps)}</tbody></table>
<details><summary>How these amounts are calculated</summary>
<p>The annual rates come from <a href="{source}">Appendix A of the EC agreement</a>.
Each increase compares two consecutive steps on the same date. Step 1 is the starting rate.</p>
<p>We divide the annual salary by 12 for the monthly average and by {PAY_PERIODS} for
<a href="{PAY_GUIDE}">gross biweekly pay</a>, then round to cents.
Allowances, overtime and deductions can change your paycheque.</p></details>
{comparisons(record, effective, money)}"""
    return title, description, intro
