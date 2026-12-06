from html import escape as h
import json
import re


def money(amount):
    return f'${amount:,}'


def display_page(stage, tool, template, render_page):
    record = json.loads((stage/'data/rates.json').read_text())
    defaults = record['default']
    level = defaults['level']
    step = defaults['step']
    table = record['levels'][level]
    checked = record['checked_at'][:10]
    start, end = [next(r for r in reversed(table) if r['date'] <= defaults[k]) for k in ('from','to')]
    delta = end['amounts'][step-1]-start['amounts'][step-1]
    sign = '+' if delta > 0 else '−' if delta < 0 else ''
    def nav(prefix):
        return ' '.join(f'<a href="{prefix}{k.lower()}/">{k}</a>' for k in record['levels'])
    def opt(value, label, selected):
        return f'<option value="{value}"'+(' selected' if selected else '')+'>'+h(str(label))+'</option>'
    def lines(when, row):
        return f'<div><span class="scope" id="{when}-label">{defaults[when]}</span><strong class="amount" id="{when}-amount">{money(row["amounts"][step-1])}</strong><span class="sub" id="{when}-effective">Effective {row["date"]}</span></div>'
    def tr(row):
        return f'<tr><td>{row["date"]}</td><td class="source-code">{h(row["code"])}</td><td>{h(row["label"])}</td><td class="money">{money(row["amounts"][step-1])}</td></tr>'
    rows = ''.join(tr(r) for r in table if start['date']<=r['date']<=defaults['to'])
    markup = f'''<div class="rates"><p class="eyebrow">Annual salary · CAD</p><h2 id="result-title">{level} · Step {step}</h2>
<div class="amounts">{lines('from',start)}{lines('to',end)}</div><p class="delta" id="change">Change in annual rate: {sign}{money(abs(delta))} ({sign}{abs(delta)/start['amounts'][step-1]*100:.2f}%)</p></div>
<div class="ledger"><h3>Published rows behind this comparison</h3><p class="small">Rows sharing a date appear in Treasury Board order. The final row for each date is the rate used.</p>
<div class="scroll"><table><thead><tr><th scope="col">Effective date</th><th scope="col">Code</th><th scope="col">Adjustment</th><th scope="col" class="money">Annual CAD</th></tr></thead><tbody id="rows">{rows}</tbody></table></div>
<div class="actions"><button type="button" id="copy" disabled>Copy comparison link</button><button type="button" id="download" disabled>Download comparison</button></div><p id="action-status" role="status"></p></div>'''
    values = {'level-options':''.join(opt(k,k,k==level) for k in record['levels']),
              'step-options':''.join(opt(i,i,i==step) for i in range(1,len(table[0]['amounts'])+1)),
              'bounds':table[0]['date']+' to '+record['expiry'],'result':markup,
              'checked':checked+' (UTC)','guides':nav('./'),
              'rate-data':'<script type="application/json" id="rate-data">'+json.dumps(record,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'}
    for key,val in values.items():
        template = template.replace('<!-- '+key+' -->',val)
    for key in ('from','to'):
        # Dates and range limits in the prefilled controls come from the same saved agreement.
        template = re.sub(fr'(<input id="{key}" type="date" required) [^>]+>',lambda m:m[1]+f' value="{defaults[key]}" min="{table[0]["date"]}" max="{record["expiry"]}">',template)
    (stage/'index.html').write_text(render_page(template,tool,'./'))
    urls = ['https://coolcode.ca'+tool['url']]
    for grade, rows in record['levels'].items():
        steps = len(rows[0]['amounts'])
        final = rows[-1]
        title = f"{grade} federal salary by step | Canada, {final['date'][:4]} rates"
        description = (f"Treasury Board lists {money(final['amounts'][0])} to {money(final['amounts'][-1])} CAD "
                       f"per year across {steps} {grade} steps effective {final['date']}. "
                       f"See each salary and earlier adjustments in the agreement expiring {record['expiry']}.")
        head = ''.join(f'<th scope="col" class="money">Step {i}</th>' for i in range(1,steps+1))
        body = ''.join('<tr><th scope="row">'+r['date']+' · '+h(r['code'])+'</th><td>'+h(r['label'])+'</td>'+''.join('<td class="money">'+money(a)+'</td>' for a in r['amounts'])+'</tr>' for r in rows)
        links = ''.join(
            f'<li><a href="../?level={grade}&amp;step={i}&amp;from={defaults["from"]}&amp;to={final["date"]}">'
            f'<span>Step {i}</span><strong>{money(value)}</strong></a></li>'
            for i, value in enumerate(final['amounts'], 1))
        detail = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Pay Grid</title><meta name="description" content="{{{{DESCRIPTION}}}}"><link rel="stylesheet" href="../style.css">{{{{VISIT_COUNTER}}}}</head>
<body data-tool-id="{{{{TOOL_ID}}}}"><header><div><a class="wordmark" href="../">{{{{TITLE}}}}</a></div><a href="https://coolcode.ca/">CoolCode</a></header><main>
<section class="hero"><p class="eyebrow">Core public administration · Canada</p><h1>{grade} annual pay rates</h1><p class="intro">{description}</p>{{{{COMMITMENTS}}}}</section>
<section class="guide-panel"><h2>{grade} annual salaries by step</h2>
<p>These are the final rates in this agreement. For dates after {record['expiry']}, check the <a href="{h(record['sources']['en']['url'])}">Treasury Board pay table</a> for a later agreement.</p>
<p>Choose your step to compare the same step across dates. You can change both dates in Pay Grid.</p>
<ul class="step-list" aria-label="Annual CAD effective {final['date']}">{links}</ul>
<h2>{grade} salary schedule</h2>
<a class="primary" href="../?level={grade}&amp;step=1&amp;from={defaults['from']}&amp;to={defaults['to']}">Compare two dates for {grade}</a>
<p>Read down one step column. When two rows share a date, the last applicable row gives the adjusted rate.</p>
<div class="scroll" tabindex="0" aria-label="Scrollable {grade} annual rates table"><table class="guide-table"><thead><tr><th scope="col">Effective date · code</th><th scope="col">Adjustment</th>{head}</tr></thead><tbody>{body}</tbody></table></div></section>
<section class="reference"><h2>Other IT levels</h2><nav>{nav('../')}</nav></section><section id="sources"><h2>Source and dates</h2><p>English and French annual tables checked {checked} (UTC). These are annual salary rates for this classification and agreement. An individual’s actual pay depends on their employer, level and step.</p>
<p><a href="{h(record['sources']['en']['url'])}">Treasury Board Appendix A (English)</a> · <a lang="fr" href="{h(record['sources']['fr']['url'])}">Annexe A (français)</a></p></section></main><footer><a href="{{{{SOURCE_URL}}}}">Source code</a>{{{{ISSUE_LINK}}}}</footer></body></html>"""
        folder=stage/grade.lower()
        folder.mkdir()
        dest=tool['url']+grade.lower()+'/'
        (folder/'index.html').write_text(render_page(detail,dict(tool,description=description,url=dest),'../'))
        urls.append('https://coolcode.ca'+dest)
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')
