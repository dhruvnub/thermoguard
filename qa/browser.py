"""Optional QA. Run from project root with python qa/browser.py after setup."""
import csv,json,os,subprocess,tempfile,time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
QA=Path(__file__).resolve().parent
ROOT=QA.parent
PORT=int(os.environ.get('THERMAL_QA_PORT','8796'))
URL=f'http://127.0.0.1:{PORT}/'
checks=[]
def check(s):
    print(s,flush=True)
    checks.append(s)

def run(pw):
    browser=pw.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':980},service_workers='block')
    page=context.new_page()
    page.set_default_timeout(7000)
    external,errors=[],[]
    def offline(route):
        if route.request.url.startswith(URL):
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()
    context.route('**/*',offline)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
    def wait_state(predicate):
        for _ in range(45):
            state=page.request.get(URL+'api/state').json()
            if predicate(state):return
            page.wait_for_timeout(120)
        raise AssertionError('State did not reach the expected value.')
    def click(text):
        page.get_by_role('button',name=text,exact=True).first.click()
    def nav(key):
        page.locator('aside nav a[href="#'+key+'"]').click()
    def shot(name):
        page.wait_for_timeout(400)
        page.screenshot(path=QA/(name+'.png'),full_page=True,animations='disabled')
    def wait(s):
        page.get_by_text(s,exact=False).first.wait_for()
    def download(sel):
        with page.expect_download() as info:page.locator(sel).first.click()
        return info.value.path().read_bytes()
    def raw():
        click('Import file')
        page.locator('dialog input[type=file]').set_input_files(ROOT/'ml/examples/healthy.jpg')
        page.locator('dialog [name=raw]').check()
        click('Analyze file')
    try:
        page.goto(URL)
        wait('Study preview')
        page.wait_for_function("document.querySelector('.picture img')?.naturalWidth>0")
        shot('monitor')
        check('Study preview loads with network access limited to loopback.')
        nav('dataset')
        wait('488 study images')
        page.get_by_label('Filter by load').select_option('HML')
        page.get_by_label('Find a frame').fill('0730')
        expect(page.locator('.gallery article')).to_have_count(1)
        click('Thermal')
        wait('73.20')
        wait('Warning')
        pdf=download('a[href="/api/report.pdf"]')
        assert pdf.startswith(b'%PDF') and b'%%EOF' in pdf
        check('Dataset search found one FLIR0730 frame. Thermal analysis showed Warning and 73.20 degrees Celsius. Inspection PDF downloaded.')
        click('Settings')
        page.locator('dialog [name=roi]').select_option('center')
        click('Save settings')
        wait_state(lambda j:j['settings']['roi']=='center')
        raw()
        wait('39.63')
        wait('Normal')
        check('Embedded FLIR upload with center third selected showed Normal and 39.63 degrees Celsius.')
        click('Settings')
        page.locator('dialog [name=roi]').select_option('full')
        click('Save settings')
        wait_state(lambda j:j['settings']['roi']=='full')
        nav('dataset')
        click('Replay group')
        wait_state(lambda j:j['running'] and sum(x['session']==j['session'] for x in j['history'])>=3)
        click('Stop')
        page.locator('button.danger').wait_for(state='hidden')
        nav('history')
        click('Sessions')
        raw_csv=download('a[href*="history.csv?session="]')
        rows=list(csv.DictReader(raw_csv.decode('utf-8-sig').splitlines()))
        assert len(rows)>=3 and len({r['session'] for r in rows})==1
        check('Started and stopped the recorded study. Session CSV contained at least three readings from one session.')
        nav('alerts')
        click('Acknowledge')
        wait('Acknowledged')
        check('Acknowledged the warning in the alert log.')
        nav('lab')
        wait('Matched')
        click('Errors only')
        wait('Missed')
        click('Explain prediction')
        wait('Amber supports')
        assert page.locator('.faultlab img').get_attribute('src').startswith('data:image/png')
        vals=page.locator('.flbar b').all_inner_texts()
        assert len(vals)==4 and abs(sum(float(x[:-1]) for x in vals)-100)<.3
        shot('fault-lab')
        check('Fault Lab switched to errors only, displayed a missed classification, four scores and the contribution map.')
        page.set_viewport_size({'width':390,'height':844})
        for key in ['lab','monitor','dataset','alerts','history']:
            if key!='lab':
                click('Open menu')
                nav(key)
            page.wait_for_timeout(350)
            assert page.evaluate('document.body.scrollWidth<=innerWidth'),key
            if key=='monitor':shot('mobile')
        check('All five views fit the 390 pixel mobile viewport without document-level horizontal scrolling.')
        assert not external and not errors,(external,errors)
        check('No external page requests, HTTP failures or uncaught browser errors occurred.')
        report=['# Browser acceptance record','',f'Windows · Edge {browser.version} · local production build · isolated disposable SQLite database','']
        report += ['- '+c for c in checks]
        report += ['','This run excluded physical camera and audible sound verification. It evaluates software behavior only.','','## Reproduce','','After setup, keep the app virtual environment in .venv. In a separate Python environment install playwright==1.66.0 and use an installed Microsoft Edge browser. Run python qa/browser.py from the project root. The script starts its own server on port 8796 and rewrites this record and three screenshots. Set THERMAL_QA_PORT to use a different free port.']
        (QA/'acceptance.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    except Exception:
        print(page.locator('body').inner_text()[:1400],errors,external)
        raise
    finally:browser.close()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        program="""
import sys,threading,uvicorn,time,os
server=uvicorn.Server(uvicorn.Config('app:app',host='127.0.0.1',port=int(sys.argv[1]),log_level='error'))
def stop():
    while not os.path.exists(sys.argv[2]):time.sleep(.1)
    server.should_exit=True
threading.Thread(target=stop,daemon=True).start()
server.run()
"""
        server=subprocess.Popen([str(ROOT/'.venv/Scripts/python.exe'),'-c',program,str(PORT),str(Path(tmp)/"finished")],cwd=ROOT,env={**os.environ,'THERMAL_DB':str(Path(tmp)/'test.db')})
        try:
            for _ in range(100):
                if server.poll() is not None:raise RuntimeError('Could not start test server')
                try:
                    with urlopen(URL+'api/state',timeout=.4) as r:
                        if r.status==200:break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('Startup timeout')
            with sync_playwright() as pw:run(pw)
        finally:
            (Path(tmp)/"finished").touch()
            server.wait(timeout=8)

