"""Capture and cross-check the two official-language IT annual rate grids."""
import datetime as dt
import hashlib
from html import unescape
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MONTHS = ('janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre')


def clean(text):
    return ' '.join(unescape(re.sub('<[^>]+>', ' ', text)).split())


def parsed_date(value, lang):
    if lang == 'en':
        return dt.datetime.strptime(value, '%B %d, %Y').date().isoformat()
    day, month, year = value.split()
    return dt.date(int(year), MONTHS.index(month.lower())+1, int(day)).isoformat()


def parse_agreement(raw, lang, config):
    html = raw.decode('utf-8-sig')
    expiry_pattern = (r'Code:\s*(\d+)\s+Expiry date:\s*([A-Za-z]+ \d+, \d{4})' if lang=='en' else
                      r'Code\s*:\s*(\d+)\s+Date d[’\x27]expiration\s*:\s*(?:le )?(\d+ [\wéû]+ \d{4})')
    scope = re.search(expiry_pattern, clean(html), re.I)
    if not scope or scope[1]!=config['code'] or parsed_date(scope[2],lang)!=config['expiry']:
        raise ValueError('Agreement identity or expiry changed. Review the edition and retain the earlier pay history.')
    if not re.search(r'id=["\x27]'+re.escape(config['anchor'])+r'["\x27]', html):
        raise ValueError('Appendix A annual-rate anchor missing')
    levels = {}
    for table in re.findall(r'<table\b[^>]*>(.*?)</table>',html,re.S|re.I):
        cap = re.search(r'<caption\b[^>]*>(.*?)</caption>',table,re.S|re.I)
        if not cap:
            continue
        pattern = (r'(IT-\d+)\s*:\s*annual rates of pay \(in dollars\)' if lang=='en' else
                   r'(IT-\d+)\s*-\s*Taux de rémunération annuels? \(en dollars\)')
        match = re.fullmatch(pattern, clean(cap[1]),re.I)
        if not match:
            continue
        level = match[1]
        if level in levels:
            raise ValueError('Duplicate annual pay table '+level)
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>',table,re.S|re.I)
        def cells(row, tag): return [clean(s) for s in re.findall(fr'<{tag}\b[^>]*>(.*?)</{tag}>',row,re.S|re.I)]
        headers = cells(rows[0],'th')[1:]
        if not headers or headers != [f'{"Step" if lang=="en" else "Échelon"} {i}' for i in range(1,len(headers)+1)]:
            raise ValueError('Unexpected step headings for '+level)
        records = []
        for row in rows[1:]:
            labels, values = cells(row,'th'), cells(row,'td')
            if len(labels)!=1 or len(values)!=len(headers):
                raise ValueError('Incomplete pay row for '+level)
            label = re.fullmatch(r'([A-Z\d$]+)\)\s+(.+?)(?:\s+[–—-]\s+(.+))?', labels[0])
            if not label:
                raise ValueError('Unknown effective-date row '+labels[0])
            amount_pattern = r'\d{1,3}(?:,\d{3})+' if lang=='en' else r'\d{1,3}(?: \d{3})+'
            if not all(re.fullmatch(amount_pattern,x) for x in values):
                raise ValueError('Invalid or empty annual dollar amount')
            amounts = [int(x.replace(',','').replace(' ','')) for x in values]
            effective = parsed_date(label[2],lang)
            if records and effective < records[-1]['date']:
                raise ValueError('Pay schedule out of date order')
            records.append(dict(date=effective, code=label[1], label=label[3] or ('Published rate' if lang=='en' else 'Taux publié'), amounts=amounts))
        if not records or len({r['code'] for r in records})!=len(records):
            raise ValueError('Missing or duplicated annual pay rows')
        levels[level] = records
    if set(levels)!=set(config['levels']):
        raise ValueError('Annual rate level coverage changed')
    return levels


def capture(config, contents, checked):
    grids = {lang:parse_agreement(contents[lang],lang,config) for lang in ('en','fr')}
    for level, rows in grids['en'].items():
        french = grids['fr'][level]
        if len(rows)!=len(french):
            raise ValueError('Official language tables have different row counts')
        for row, other in zip(rows,french):
            if any(row[key]!=other[key] for key in ['date','code','amounts']):
                raise ValueError('Official language grids disagree on '+level+' '+row['code'])
            row['label_fr'] = other['label']
    return {'schema':1,'agreement':config['agreement'],'group_code':config['code'],'expiry':config['expiry'],
            'checked_at':checked,'currency':'CAD','unit':'annual salary','default':config['default'],
            'sources':{lang:{'url':config[lang]+'#'+config['anchor'],'sha256':hashlib.sha256(raw).hexdigest()} for lang,raw in contents.items()},
            'levels':grids['en']}


def refresh():
    config = json.loads((ROOT/'config/it.json').read_text())
    contents = {}
    for lang in ('en','fr'):
        req = Request(config[lang],headers={'User-Agent':'CoolCode Pay Grid source check (https://coolcode.ca/paygrid/)'})
        with urlopen(req,timeout=60) as resp:
            contents[lang] = resp.read()
    result = capture(config,contents,dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'))
    path = ROOT/'web/data/rates.json'
    if path.exists():
        old = json.loads(path.read_text())
        for level, previous in old['levels'].items():
            before = [(r['date'],r['code']) for r in previous]
            after = [(r['date'],r['code']) for r in result['levels'][level]]
            if any(x not in after for x in before):
                raise ValueError('Published grid lost earlier rows. Review before replacing the saved edition.')
    staged = path.with_suffix('.tmp')
    staged.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    staged.replace(path)


if __name__ == '__main__':
    refresh()
