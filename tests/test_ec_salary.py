from pathlib import Path
import json
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build
from ec_salary import gross, salary_intro, PAY_PERIODS
from pay_pages import money


class SalaryGuide(unittest.TestCase):
    def test_annual_pay_equivalents(self):
        self.assertEqual(gross(100265, 12), '$8,355.42')
        self.assertEqual(gross(50000, PAY_PERIODS), '$1,916.59')

    def test_published_guide_is_scoped_to_ec05(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT/'web', root/'web')
            for name in ('tool.json', 'README.md'):
                shutil.copyfile(ROOT/name, root/name)
            build(root)
            dist = root/'dist'
            page = (dist/'ec-05/index.html').read_text()
            title = 'EC-05 Salary and Pay Scale – Government of Canada · Pay Grid'
            self.assertIn(f'<title>{title}</title>', page)
            self.assertIn(f'property="og:title" content="{title}"', page)
            self.assertIn('<h1>EC-05 salary and pay scale</h1>', page)
            url = 'https://coolcode.ca/paygrid/ec-05/'
            self.assertIn(f'rel="canonical" href="{url}"', page)
            app = json.loads(re.search(r'application/ld\+json">(.*?)</script>', page)[1])['@graph'][0]
            self.assertEqual(app['url'], url)
            self.assertIn('biweekly', app['description'])
            self.assertIn('26.088', page)
            self.assertIn('$3,843.34', page)
            self.assertIn('+$3,059', page)
            self.assertIn('EC-05 step 5 pays $2,126 more than EC-06 step 1', page)
            self.assertTrue((dist/'ec-05.css').is_file())
            for other in dist.rglob('index.html'):
                if other.parent.name == 'ec-05':
                    continue
                html = other.read_text()
                self.assertNotIn('ec-05.css', html)
                self.assertNotIn('class="ec-steps"', html)
            control = (dist/'ec-06/index.html').read_text()
            self.assertIn('<title>EC-06 federal salary by step | Canada, 2025 rates · Pay Grid</title>', control)
            self.assertIn('<h1>EC-06 annual pay rates</h1>', control)

    def test_new_row_and_future_neighbour_do_not_mix_dates(self):
        data = json.loads((ROOT/'web/data/rates.json').read_text())
        ec = next(g for g in data['also'] if 'EC-05' in g['levels'])
        ec['levels']['EC-05'].append(dict(date='2026-03-01', amounts=[101000, 111000, 113278]))
        ec['levels']['EC-06'].append(dict(date='2026-04-01', amounts=[120000, 130000]))
        del ec['levels']['EC-04']
        _, description, intro = salary_intro(ec, money)
        self.assertIn('March 1, 2026', description)
        self.assertIn('all 3 steps', description)
        self.assertIn('+$10,000', intro)
        self.assertIn('EC-05 step 3 pays the same as EC-06 step 1', intro)
        self.assertIn('sa=3&amp;b=EC-06&amp;sb=1&amp;date=2026-03-01', intro)
        self.assertNotIn('EC-04', intro)
