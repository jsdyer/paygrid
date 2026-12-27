from html import escape as h
import json
import re

from ec_salary import PAY_GUIDE, salary_intro


def money(amount):
    return f'${amount:,}'


SCOPE = ('Coverage varies by agreement. We include reviewed levels with fixed steps and explicit dates. '
         'Some entry levels use ranges, including level 01 in the selected science and engineering groups. '
         'AS-08, PM-07, developmental scales, separate agencies and unlisted groups are outside coverage. '
         'Nursing shows the shared NU-HOS and NU-CHN rates once under NU-HOS. '
         'Check the agreement for transfers to the separate nurse practitioner grid and for allowances.')


# Federal Competitions publishes individual guides only for levels with enough
# reported applications. Keep these reviewed routes independent of salary coverage.
COMPETITION_GUIDES = frozenset("""
    AS-01 AS-02 AS-03 AS-04 AS-05 AS-06 AS-07 BI-02 BI-03 CR-04 CR-05 CX-02
    EC-02 EC-03 EC-04 EC-05 EC-06 EC-07 EN-ENG-03 EN-ENG-04 EN-ENG-05
    FB-03 FB-04 FB-05 IS-03 IS-04 IS-05 IS-06 IT-02 IT-03 IT-04
    PC-02 PC-03 PC-04 PM-01 PM-02 PM-03 PM-04 PM-05 PM-06
""".split())


def pay_context(grade=''):
    hiring = ('federalcompetitions/classifications/', 'Compare federal job applications by level')
    if grade in COMPETITION_GUIDES:
        slug = grade.lower().replace('en-eng-', 'eneng-')
        hiring = (f'federalcompetitions/classifications/{slug}/', f'See application counts for {grade} jobs')
    elif grade:
        hiring = ('federalcompetitions/#lookup', 'Search federal job postings by title or level')

    wages = ('wagewindow/#raise-form', 'Check a raise against inflation in your province')
    if grade.startswith('NU-HOS-'):
        wages = ('wagewindow/nurse-wages-halifax-lower-mainland.html',
                 'Compare nurse wages in Halifax and the Lower Mainland')
    elif grade.startswith('IT-'):
        wages = ('wagewindow/occupations/software-developers-21232/',
                 'Compare software developer wages by province')

    links = ''.join(f'<a href="https://coolcode.ca/{h(path)}"><span class="eyebrow">{name}</span>'
                    f'{h(label)}</a>' for name, (path, label) in [
                        ('Federal Competitions', hiring), ('Wage Window', wages)])
    return f'<nav class="pay-context" aria-label="Hiring and wages">{links}</nav>'


def job_filter(prefix):
    return ('<div hidden><label for="lookup">Find a job or code</label>'
            '<input id="lookup" type="search" placeholder="Try customs, nurse, software or FB3">'
            '<p id="found" role="status"></p></div>'
            f'<script type="module" src="{prefix}filter.mjs"></script>')


def display_page(stage, tool, template, render_page):
    record = json.loads((stage/'data/rates.json').read_text())
    groups = [record,*record.get('also',[])]
    defaults = record['default']
    level = defaults['level']
    step = defaults['step']
    table = record['levels'][level]
    checked = record['checked_at'][:10]
    start, end = [next(r for r in reversed(table) if r['date'] <= defaults[k]) for k in ('from','to')]
    delta = end['amounts'][step-1]-start['amounts'][step-1]
    sign = '+' if delta > 0 else '−' if delta < 0 else ''
    def nav(prefix, current=None):
        ordered = sorted(groups, key=lambda g: current not in g['levels'])
        return ''.join('<div class="level-set"><strong>'+h(g['family'])+'</strong>'+''.join(
            f'<a href="{prefix}{k.lower()}/">{k}</a>' for k in g['levels'])+'</div>' for g in ordered)
    def opt(value, label, selected):
        return f'<option value="{value}"'+(' selected' if selected else '')+'>'+h(str(label))+'</option>'
    def lines(when, row):
        return f'<div><span class="scope" id="{when}-label">{defaults[when]}</span><strong class="amount" id="{when}-amount">{money(row["amounts"][step-1])}</strong><span class="sub" id="{when}-effective">Effective {row["date"]}</span></div>'
    def tr(row):
        return f'<tr><td>{row["date"]}</td><td class="source-code">{h(row["code"])}</td><td>{h(row["label"])}</td><td class="money">{money(row["amounts"][step-1])}</td></tr>'
    rows = ''.join(tr(r) for r in table if start['date']<=r['date']<=defaults['to'])
    markup = f'''<div class="rates"><div class="result-head"><div><p class="eyebrow" id="basis">Annual salary · CAD</p><h2 id="result-title">{level} · Step {step}</h2></div>
<a href="#pay-form" id="edit-position">Edit job &amp; dates ↓</a><div id="period" hidden role="group" aria-label="Pay period"><button type="button" data-period="annual" aria-pressed="true">Annual</button><button type="button" data-period="monthly" aria-pressed="false">Monthly</button><button type="button" data-period="biweekly" aria-pressed="false">Biweekly</button></div></div>
<div class="amounts">{lines('from',start)}{lines('to',end)}</div><p class="delta" id="change">Change in annual rate {sign}{money(abs(delta))} ({sign}{abs(delta)/start['amounts'][step-1]*100:.2f}%)</p>
<p class="small" id="formula" hidden><span></span> <a href="{PAY_GUIDE}">How federal pay works ↗</a></p>
</div>
<div class="ledger">
<div class="actions"><button type="button" id="copy" disabled>Copy comparison link</button><button type="button" id="csv" disabled>Save CSV</button><a id="selected-range" href="./ranges/?a={level}#pair">Compare another job →</a></div>
<p id="action-status" role="status"></p><input id="copy-link" aria-label="Comparison link" readonly hidden>
<p class="small source-links"><a id="selected-guide" href="./{level.lower()}/">Full schedule</a> · <a id="selected-source" href="{h(record['sources']['en']['url'])}">{h(record['family'])} pay table</a> · <a id="selected-fr" lang="fr" href="{h(record['sources']['fr']['url'])}">Français</a></p></div>
<section class="ledger history"><div class="heading"><h3>Annual rate history</h3><button type="button" id="download" disabled>Save JSON</button></div><p class="small">Rows sharing a date appear in Treasury Board order. The final row for each date is the rate used.</p>
<div class="scroll" tabindex="0" aria-label="History in annual dollars"><table><thead><tr><th scope="col">Effective date</th><th scope="col">Code</th><th scope="col">Adjustment</th><th scope="col" class="money">Annual CAD</th></tr></thead><tbody id="rows">{rows}</tbody></table></div>
</section>'''
    values = {'scope':SCOPE, 'levels-count':str(sum(len(g['levels']) for g in groups)), 'filter':job_filter('./'), 'level-options':''.join(opt(k,k,k==level) for k in record['levels']),
              'step-options':''.join(opt(i,i,i==step) for i in range(1,len(table[0]['amounts'])+1)),
              'bounds':table[0]['date']+' to '+record['expiry'],'result':markup,
              'checked':checked+' (UTC)','guides':nav('./'),'pay-context':pay_context(),
              'rate-data':'<script type="application/json" id="rate-data">'+json.dumps(record,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'}
    values['groups']=''.join(opt(g['default']['level'],g['family'],g is record) for g in groups)
    values['sources']=''.join(f"""<p>{h(g['family'])} · agreement expires {g['expiry']} · <a href="{h(g['sources']['en']['url'])}">English</a> · <a lang="fr" href="{h(g['sources']['fr']['url'])}">Français</a></p>""" for g in groups)
    for key,val in values.items():
        template = template.replace('<!-- '+key+' -->',val)
    for key in ('from','to'):
        # Dates and range limits in the prefilled controls come from the same saved agreement.
        template = re.sub(fr'(<input id="{key}" type="date" required) [^>]+>',lambda m:m[1]+f' value="{defaults[key]}" min="{table[0]["date"]}" max="{record["expiry"]}">',template)
    (stage/'index.html').write_text(render_page(template,tool,'./'))
    urls = ['https://coolcode.ca'+tool['url']]
    range_dir = stage/'ranges'
    range_dir.mkdir()
    range_template = (stage/'ranges.html').read_text()
    range_template = range_template.replace('<!-- pay-context -->', values['pay-context'])
    (stage/'ranges.html').unlink()
    latest = ''.join(f'<li><a href="../{k.lower()}/">{k}</a> · {money(rows[-1]["amounts"][0])} to {money(rows[-1]["amounts"][-1])} effective {rows[-1]["date"]}</li>' for g in groups for k,rows in g['levels'].items())
    range_template = range_template.replace('<!-- scope -->',SCOPE).replace('<!-- latest -->',latest).replace('<!-- sources -->',values['sources']).replace('<!-- rate-data -->',values['rate-data']).replace('<!-- checked -->',checked)
    (range_dir/'index.html').write_text(render_page(range_template,dict(tool,url=tool['url']+'ranges/',description='Compare historical Canadian federal salary ranges on one date. Search by job or code. Find the steps nearest your target, see which levels reach it and compare two rates.'),'../'))
    urls.append('https://coolcode.ca'+tool['url']+'ranges/')
    for group in groups:
        write_levels(stage,tool,render_page,group,nav,urls)
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')


def write_levels(stage,tool,render_page,record,nav,urls):
    defaults=record['default']
    checked=record['checked_at'][:10]
    for grade, rows in record['levels'].items():
        steps = len(rows[0]['amounts'])
        final = rows[-1]
        title = f"{grade} federal salary by step | Canada, {final['date'][:4]} rates"
        description = (f"Treasury Board lists {money(final['amounts'][0])} to {money(final['amounts'][-1])} CAD "
                       f"per year across {steps} {grade} steps effective {final['date']}. "
                       f"See each salary and earlier adjustments in the agreement ending {record['expiry']}.")
        head = ''.join(f'<th scope="col" class="money">Step {i}</th>' for i in range(1,steps+1))
        body = ''.join('<tr><th scope="row">'+r['date']+' · '+h(r['code'])+'</th><td>'+h(r['label'])+'</td>'+''.join('<td class="money">'+money(a)+'</td>' for a in r['amounts'])+'</tr>' for r in rows)
        links = ''.join(
            f'<li><a href="../?level={grade}&amp;step={i}&amp;from={defaults["from"]}&amp;to={final["date"]}">'
            f'<span>Step {i}</span><strong>{money(value)}</strong></a></li>'
            for i, value in enumerate(final['amounts'], 1))
        note=''
        if grade.startswith('NU-HOS-'):
            alias=grade.replace('NU-HOS-','NU-CHN-')
            note=(f'<p><strong>{alias} shares this table.</strong> Treasury Board lists the hospital and community health nursing rates together. '
                  'Nurse practitioners should check the separate NU-PRA grid and transfer provisions in the agreement.</p>')
        compare_url = f'../ranges/?a={grade}'
        extra_css = ''
        if grade == 'EC-05':
            title, description, intro = salary_intro(record, money)
            if 'EC-06' in record['levels']:
                compare_url += f"&amp;b=EC-06&amp;date={final['date']}#pair"
            extra_css = '<link rel="stylesheet" href="../ec-05.css">'
        else:
            intro = f"""<section class="hero"><p class="eyebrow">{h(record["family"])} · Canada</p><h1>{grade} annual pay rates</h1><p class="intro">{description}</p>{{{{COMMITMENTS}}}}</section>
<section class="guide-panel"><h2>{grade} annual salaries by step</h2>{note}
<p>These are the final rates in this agreement. For dates after {record['expiry']}, check the <a href="{h(record['sources']['en']['url'])}">Treasury Board pay table</a> for a later agreement.</p>
<p>Choose your step to compare the same step across dates. You can change both dates in Pay Grid.</p>
<ul class="step-list" aria-label="Annual CAD effective {final['date']}">{links}</ul>"""
        detail = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Pay Grid</title><meta name="description" content="{{{{DESCRIPTION}}}}"><link rel="stylesheet" href="../style.css">{extra_css}{{{{VISIT_COUNTER}}}}</head>
<body data-tool-id="{{{{TOOL_ID}}}}" data-no-coolcode-discovery><header><div><a class="wordmark" href="../">{{{{TITLE}}}}</a></div><a href="https://coolcode.ca/">CoolCode</a></header><main>
{intro}
<h2>{grade} salary schedule</h2>
<a class="primary" href="../?level={grade}&amp;step=1&amp;from={defaults['from']}&amp;to={defaults['to']}">Compare two dates for {grade}</a>
<p>Read down one step column. When two rows share a date, the last applicable row gives the adjusted rate.</p>
<div class="scroll" tabindex="0" aria-label="Scrollable {grade} annual rates table"><table class="guide-table"><thead><tr><th scope="col">Effective date · code</th><th scope="col">Adjustment</th>{head}</tr></thead><tbody>{body}</tbody></table></div></section>
{pay_context(grade)}
<section class="reference"><h2>Other salary levels</h2><a href="{compare_url}">Compare {grade} with another level</a>{job_filter('../')}<nav aria-label="Salary levels">{nav('../', grade)}</nav></section><section id="sources"><h2>Source and dates</h2><p>English and French annual tables checked {checked} (UTC). These are annual salary rates for this classification and agreement. An individual’s actual pay depends on their employer, level and step.</p>
<p><a href="{h(record['sources']['en']['url'])}">Treasury Board pay table (English)</a> · <a lang="fr" href="{h(record['sources']['fr']['url'])}">Taux de rémunération (français)</a></p></section></main><footer><a href="{{{{SOURCE_URL}}}}">Source code</a>{{{{ISSUE_LINK}}}}</footer></body></html>"""
        folder=stage/grade.lower()
        folder.mkdir()
        dest=tool['url']+grade.lower()+'/'
        (folder/'index.html').write_text(render_page(detail,dict(tool,description=description,url=dest),'../'))
        urls.append('https://coolcode.ca'+dest)
