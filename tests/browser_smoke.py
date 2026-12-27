"""Exercise published user paths under a GitHub Pages-style project prefix."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import shutil
import tempfile
import threading
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def smoke():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT/'dist',Path(tmp)/'paygrid')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'))
                page=browser.new_page(viewport={'width':1280,'height':980})
                errors=[]
                page.on('pageerror',lambda err:errors.append(str(err)))
                root=f'http://127.0.0.1:{server.server_port}/paygrid/'
                page.goto(root)
                assert page.locator('#from-amount').inner_text()=='$83,961'
                assert page.locator('#to-amount').inner_text()=='$85,854'
                assert page.locator('#rows tr').count()==4
                steps = page.locator('.step-strip button')
                assert steps.count() == page.locator('#step option').count()
                last = steps.last.locator('strong').inner_text()
                steps.last.click()
                assert page.locator('#step').input_value()==str(steps.count())
                assert page.locator('#to-amount').inner_text()==last
                assert steps.last.get_attribute('aria-pressed')=='true'
                steps.first.click()
                assert page.locator('#to-amount').inner_text()=='$85,854'
                page.locator('#level').select_option('IT-05')
                page.locator('#step').select_option('9')
                page.locator('#from').fill('2021-12-22')
                page.locator('#to').fill('2021-12-22')
                page.get_by_role('button',name='Compare annual rates').click()
                assert page.locator('#to-amount').inner_text()=='$156,933'
                assert 'W2' in page.locator('#rows').inner_text()
                page.locator('#copy').click()
                page.locator('#action-status').filter(has_text='link').wait_for()
                with page.expect_download() as download: page.locator('#download').click()
                export=json.loads(download.value.path().read_text())
                assert export['comparison']['difference']==0 and export['sources']['fr']['url'].endswith('#rates-it')
                page.reload()
                assert page.locator('#step').input_value()=='9'
                page.locator('#to').fill('2026-01-01')
                page.get_by_role('button',name='Compare annual rates').click()
                assert page.locator('#error').is_visible() and page.locator('#comparison').is_hidden()
                page.get_by_role('link',name='IT-05',exact=True).click()
                assert page.locator('th',has_text='Step 9').count()==1
                assert '174,076' in page.locator('tbody tr').last.inner_text()
                page.get_by_role('link',name='Compare two dates for IT-05').click()
                # A click can finish while the HTML still shows the default salary.
                # Wait for the app to apply the linked selection before checking its rates.
                expect(page.locator('#level')).to_have_value('IT-05')
                out=ROOT/'browser-checks';out.mkdir(exist_ok=True)
                page.screenshot(path=str(out/'desktop.png'),full_page=True)
                page.set_viewport_size({'width':390,'height':844})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.screenshot(path=str(out/'mobile.png'),full_page=True)
                page.get_by_role('link',name='IT-05',exact=True).click()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                page.set_viewport_size({'width':320,'height':840})
                page.goto(root+'it-04/')
                data=json.loads((ROOT/'web/data/rates.json').read_text())
                last=data['levels']['IT-04'][-1]
                steps=page.locator('.step-list a')
                assert steps.count()==len(last['amounts'])
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                steps.last.click()
                expect(page.locator('#level')).to_have_value('IT-04')
                assert page.locator('#step').input_value()==str(len(last['amounts']))
                assert page.locator('#to-amount').inner_text()==f"${last['amounts'][-1]:,}"
                page.locator('#group').select_option('EC-05')
                assert page.locator('#to-amount').inner_text()=='$100,265'
                assert page.locator('#selected-source').get_attribute('href').endswith('#rates-ec')
                page.reload()
                assert page.locator('#group').input_value()=='EC-05'
                page.goto(root+'ranges/?target=100000')
                assert 'All saved groups overlap' in page.locator('#coverage').inner_text()
                assert '$99,966' in page.locator('#nearest li').first.inner_text()
                page.locator('#occupation').fill('customs')
                assert 'FB-03' in page.locator('#chart').inner_text()
                assert 'IT-02' not in page.locator('#chart').inner_text()
                page.reload()
                assert page.locator('#occupation').input_value()=='customs'
                page.locator('#nearest li').first.locator('a').last.click()
                assert page.locator('#b').input_value().startswith('FB-')
                page.locator('#occupation').fill('no-such-family')
                assert page.locator('#near').is_hidden()
                assert 'Try another job' in page.locator('#matches').inner_text()
                page.locator('#reset').click()
                assert page.locator('.band .hit').count()>0
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('.band').filter(has_text='IT-02').locator('a').last.click()
                assert page.locator('#b').input_value()=='IT-02'
                assert page.locator('#sb').input_value()=='7'
                assert '$16,481' in page.locator('#gap').inner_text()
                page.reload()
                assert page.locator('#sb').input_value()=='7'
                page.locator('#day').fill('2025-06-22')
                page.locator('#day').press('Tab')
                assert 'Administrative Services' in page.locator('#coverage').inner_text()
                page.locator('#clear').click()
                assert page.locator('.band').count()==page.locator('#a option').count()
                page.screenshot(path=str(out/'ranges.png'))
                page.goto(root+'pm-04/')
                page.locator('.step-list a').last.click()
                expect(page.locator('#to-amount')).to_have_text('$87,108')
                page.goto(root+'#browse')
                page.locator('#lookup').fill('NU-CHN-04')
                assert page.locator('#found').inner_text()=='1 matching level.'
                page.get_by_role('link',name='NU-HOS-04',exact=True).click()
                assert 'NU-CHN-04 shares this table' in page.locator('.guide-panel').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.goto(root+'ranges/?target=100000&q=nurse#near')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.locator('#nearest li').first.locator('a').last.click()
                assert page.locator('#b').input_value()=='NU-HOS-02'
                assert page.locator('#sb').input_value()=='4'
                # Check the exact destination amounts and dates from the EC-05 guide.
                for width in [320, 1280]:
                    page.set_viewport_size({'width':width, 'height':880})
                    page.goto(root+'ec-05/')
                    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    hiring = page.locator('.pay-context a').first
                    assert hiring.is_visible() and 'EC-05' in hiring.inner_text()
                    assert hiring.get_attribute('href') == 'https://coolcode.ca/federalcompetitions/classifications/ec-05/'
                    page.locator('.level-set').first.get_by_role('link', name='EC-06').click()
                    assert page.locator('h1').inner_text() == 'EC-06 annual pay rates'
                    page.goto(root+'ec-05/')
                    headers = page.locator('.ec-steps thead th:nth-child(-n+3)')
                    tops = headers.evaluate_all('(items) => items.map(h => h.getBoundingClientRect().top)')
                    assert len(tops) == 3 and max(tops) - min(tops) < 1, tops
                    assert page.locator('.ec-steps tbody tr').count() == 5
                    assert page.locator('.ec-steps .annual').last.inner_text() == '$115,404'
                    page.locator('.ec-sheet summary').click()
                    assert '26.088' in page.locator('.ec-sheet details').inner_text()
                    page.locator('.ec-steps a').last.click()
                    expect(page.locator('#level')).to_have_value('EC-05')
                    assert page.locator('#step').input_value() == '5'
                    assert page.locator('#to-amount').inner_text() == '$115,404'
                    for i, group, other, gap in [(0, 'EC-04', 'EC-05', '$3,214 higher'),
                                                 (1, 'EC-05', 'EC-06', '$2,126 lower')]:
                        page.goto(root+'ec-05/')
                        page.locator('.ec-pairs a').nth(i).click()
                        expect(page.locator('#day')).to_have_value('2025-06-22')
                        assert page.locator('#a').input_value() == group
                        assert page.locator('#b').input_value() == other
                        assert page.locator('#sa').input_value() == '5'
                        assert page.locator('#sb').input_value() == '1'
                        assert gap in page.locator('#gap').inner_text()
                page.goto(root)
                page.fill('#job','EC-05')
                page.press('#job','Enter')
                assert page.input_value('#level')=='EC-05'
                page.click('[data-period="biweekly"]')
                assert page.inner_text('#to-amount')=='$3,843.34'
                page.reload()
                assert page.inner_text('#to-amount')=='$3,843.34'
                assert 'period=biweekly' in page.url
                page.click('[data-period="monthly"]')
                assert page.inner_text('#to-amount')=='$8,355.42'
                page.click('#all')
                assert page.input_value('#from')=='2021-06-22'
                page.click('#one')
                assert page.input_value('#from')==page.input_value('#to')
                page.click('#recent')
                assert page.input_value('#from')=='2024-06-22'
                with page.expect_download() as download: page.click('#csv')
                assert '"100265","8355.42","3843.34"' in download.value.path().read_text()
                page.fill('#job','nursing')
                page.press('#job','ArrowDown')
                page.press('#job','Enter')
                assert page.input_value('#level').startswith('NU-HOS-')
                page.fill('#job','unlisted')
                assert 'No saved level' in page.inner_text('#result-count')
                page.press('#job','Escape')
                assert page.is_hidden('#suggestions')
                page.goto(root+'ranges/?a=EC-05&sa=5&b=EC-06&sb=1&date=2025-06-22#pair')
                page.click('#swap')
                assert page.input_value('#b')=='EC-05' and page.input_value('#sb')=='5'
                assert '$2,126 higher' in page.inner_text('#gap')
                page.click('#pair-copy')
                page.locator('#pair-status').filter(has_text='link').wait_for()
                with page.expect_download() as download: page.click('#pair-csv')
                assert '"EC-05","5"' in download.value.path().read_text()
                page.reload()
                assert page.input_value('#a')=='EC-06'
                assert not errors,errors
                browser.close()
        finally:server.shutdown()
    print('Verified source-backed comparisons, exact shares, exports, bounds, guides and mobile.')
if __name__=='__main__':smoke()
