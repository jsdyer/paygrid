"""Capture and cross-check the two official-language annual rate grids."""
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
    return dt.date(int(year), MONTHS.index(month.lower())+1, int("1" if day=="1er" else day)).isoformat()


def parse_agreement(raw, lang, config):
    html = raw.decode('utf-8-sig')
    expiry_pattern = (r'Codes?:\s*([\d/]+)\s+Expiry date:\s*([A-Za-z]+ \d+, \d{4})' if lang=='en' else
                      r'Codes?\s*:\s*([\d/]+)\s+Date d[’\x27]expiration\s*:\s*(?:le )?((?:1er|\d+) [\wéû]+ \d{4})')
    scope = re.search(expiry_pattern, clean(html), re.I)
    if not scope or scope[1]!=config['code'] or parsed_date(scope[2],lang)!=config['expiry']:
        raise ValueError('Agreement identity or expiry changed. Review the edition and retain the earlier pay history.')
    if not re.search(r'id=["\x27]'+re.escape(config['anchor'])+r'["\x27]', html):
        raise ValueError('Appendix A annual-rate anchor missing')
    prefix = config['levels'][0].rsplit('-',1)[0]
    if prefix=='CX':
        unit = 'annual rates of pay (in dollars)' if lang=='en' else 'taux de rémunération annuels (en dollars)'
        if not any('CX' in clean(h) and unit in clean(h).lower() for h in re.findall(r'<h3\b[^>]*>(.*?)</h3>',html,re.S|re.I)):
            raise ValueError('Correctional services annual dollar heading missing')
    levels = {}
    for table in re.findall(r'<table\b[^>]*>(.*?)</table>',html,re.S|re.I):
        cap = re.search(r'<caption\b[^>]*>(.*?)</caption>',table,re.S|re.I)
        if not cap:
            continue
        suffix = 'annual rates of pay' if lang=='en' else 'taux de rémunération(?: annuels?)?'
        title = clean(cap[1]).translate(str.maketrans('‐‑–—','----'))
        # CX prints the annual dollar unit above the tables. Nursing shares one
        # published schedule under two codes, so count each numbered level once.
        pattern = re.escape(prefix)+r'[- ](\d+)'
        if prefix == 'NU-HOS':
            pattern += r'\s*/\s*NU-CHN-\1'
        if prefix != 'CX':
            pattern += r'\s*[:,\-]?\s*'+suffix+r' \(\w+ dollars\)'
        match = re.fullmatch(pattern,title,re.I)
        if not match:
            continue
        level = f'{prefix}-{int(match[1]):02}'
        if level in config.get('exclude',[]):
            continue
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
            if (prefix=='NU-HOS' and not labels and len(values)==1 and 'NU-PRA' in values[0]
                    and '180' in values[0] and 'NU-HOS-' in values[0]):
                continue  # Bilingual transition note for the separate nurse practitioner grid.
            if len(labels)!=1 or len(values)!=len(headers):
                raise ValueError('Incomplete pay row for '+level)
            label = re.fullmatch(r'([A-Z\d$]+)\):?\s*(.+?)(?:\s+[–—-]\s+(.+))?', labels[0])
            if not label:
                raise ValueError('Unknown effective-date row '+labels[0])
            amount_pattern = r'\d{1,3}(?:,\d{3})+' if lang=='en' else r'\d{1,3}(?: \d{3})+'
            if not all(re.fullmatch(amount_pattern,x) for x in values):
                raise ValueError('Invalid or empty annual dollar amount')
            amounts = [int(x.replace(',','').replace(' ','')) for x in values]
            day, note = label[2], label[3]
            if lang=='fr' and note and not day[0].isdigit():
                day, note = note, day
            if amounts!=sorted(amounts):
                raise ValueError('Salary steps out of order for '+level)
            effective = parsed_date(day,lang)
            if records and effective < records[-1]['date']:
                raise ValueError('Pay schedule out of date order')
            records.append(dict(date=effective, code=label[1], label=note or ('Published rate' if lang=='en' else 'Taux publié'), amounts=amounts))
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
    return {'family':config.get('family',config['agreement']),'schema':1,'agreement':config['agreement'],'group_code':config['code'],'expiry':config['expiry'],
            'checked_at':checked,'currency':'CAD','unit':'annual salary','default':config['default'],
            'sources':{lang:{'url':config[lang]+'#'+config['anchor'],'sha256':hashlib.sha256(raw).hexdigest()} for lang,raw in contents.items()},
            'levels':grids['en']}


def collect_all(config, download, checked, previous=None):
    cache = {}
    groups = []
    for spec in [config, *config.get('also',[])]:
        contents = {}
        for lang in ('en','fr'):
            url = spec[lang]
            if url not in cache:
                cache[url] = download(url)
            contents[lang] = cache[url]
        group = capture(spec,contents,checked)
        if any(set(g['levels']) & set(group['levels']) for g in groups):
            raise ValueError('Duplicate level across groups')
        groups.append(group)
    if previous:
        current = {level:rows for g in groups for level,rows in g['levels'].items()}
        for old in [previous,*previous.get('also',[])]:
            for level, rows in old['levels'].items():
                after = {(r['date'],r['code'],len(r['amounts'])) for r in current.get(level,[])}
                if any((r['date'],r['code'],len(r['amounts'])) not in after for r in rows):
                    raise ValueError('Published grid lost earlier rows or steps for '+level)
    return dict(groups[0], also=groups[1:])


def download(url):
    req = Request(url,headers={'User-Agent':'CoolCode Pay Grid source check (https://coolcode.ca/paygrid/)'})
    with urlopen(req,timeout=90) as resp:
        return resp.read()


def refresh():
    config = json.loads((ROOT/'config/it.json').read_text())
    path = ROOT/'web/data/rates.json'
    result = collect_all(config,download,dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
                         json.loads(path.read_text()) if path.exists() else None)
    staged = path.with_suffix('.tmp')
    staged.write_text(json.dumps(result,ensure_ascii=False,indent=1)+'\n')
    staged.replace(path)


if __name__ == '__main__':
    refresh()
