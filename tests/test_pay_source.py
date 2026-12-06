from pathlib import Path
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from collect import capture

CONFIG=dict(agreement='IT',code='303',expiry='2025-12-21',levels=['IT-02'],anchor='rates-it',default={},en='https://example.com/en',fr='https://example.com/fr')

def fixture(lang, malformed=False):
    en=lang=='en'
    identity='Code: 303 Expiry date: December 21, 2025' if en else 'Code : 303 Date d’expiration : le 21 décembre 2025'
    cap='IT-02: annual rates of pay (in dollars)' if en else 'IT-02 - Taux de rémunération annuel (en dollars)'
    day='December 22, 2024' if en else '22 décembre 2024'
    labels=['D) '+day,'Z) '+day+(' – Wage Adjustment' if en else ' – Rajustement salarial')]
    amounts=['85,640','85,854'] if en else ['85 640','85 854']
    if malformed:amounts[-1]='85 855'
    rows=''.join(f'<tr><th scope="row">{label}</th><td>{v}</td></tr>' for label,v in zip(labels,amounts))
    return f'<h1>IT</h1><p>{identity}</p><span id="rates-it"></span><table><caption>{cap}</caption><tr><th>Date</th><th>{"Step" if en else "Échelon"} 1</th></tr>{rows}</table>'.encode()

class PayRows(unittest.TestCase):
    def test_checks_both_official_languages(self):
        v=capture(CONFIG,{k:fixture(k) for k in ('en','fr')},'stamp')
        self.assertEqual([r['code'] for r in v['levels']['IT-02']],['D','Z'])
        self.assertEqual(v['levels']['IT-02'][1]['label_fr'],'Rajustement salarial')
    def test_disagreement_or_different_edition_stops_refresh(self):
        with self.assertRaisesRegex(ValueError,'disagree'):
            capture(CONFIG,{'en':fixture('en'),'fr':fixture('fr',True)},'stamp')
        with self.assertRaisesRegex(ValueError,'expiry'):
            capture(dict(CONFIG,expiry='2026-12-21'),{k:fixture(k) for k in ('en','fr')},'stamp')
    def test_missing_row_does_not_become_zero(self):
        with self.assertRaises(ValueError):
            capture(CONFIG,{'en':fixture('en').replace(b'<td>85,854</td>',b'<td></td>'),'fr':fixture('fr')},'stamp')

class MoreGroups(unittest.TestCase):
    def test_cross_language_dashes_and_single_digits(self):
        from collect import collect_all
        cfg=dict(CONFIG,levels=['AS-01'])
        def source(url):
            lang=url[-2:]
            return fixture(lang).decode().replace('IT-02:', 'AS‐1 –').replace('IT-02 -','AS-1 -').replace('Code:', 'Codes:').encode()
        record=collect_all(cfg,source,'stamp')
        self.assertEqual(record['levels']['AS-01'][-1]['amounts'],[85854])
        record['levels']['AS-02']=record['levels']['AS-01']
        with self.assertRaisesRegex(ValueError,'lost earlier'):
            collect_all(cfg,source,'stamp',record)
