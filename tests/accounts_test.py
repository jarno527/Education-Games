"""Isolated smoke test. No requests leave the browser."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = 'https://example.org/greek-practice-v26-test.html'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    page = browser.new_page(viewport={'width':375,'height':690})
    page.set_default_timeout(4000)
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('console',lambda m: print(m.text) if m.type=='error' else None)
    def route(r):
        path = root/r.request.url.split('org/')[-1]
        if path.is_file():
            r.fulfill(path=path)
        else:
            r.abort()
    page.route('**/*',route)
    page.add_init_script("""for(const k of ['greekAdaptiveV2','greekTrophies26','greekResume22','greekPrefs'])
      if(!localStorage.getItem(k))localStorage.setItem(k,'untouched')""")
    page.goto(url)
    page.click('#community')
    assert page.is_disabled('#login')
    page.click('[data-view=board]')
    assert 'You' in page.inner_text('#rankings')
    page.click('[data-view=team]')
    page.click('#joinTest')
    assert '0 / 25' in page.inner_text('#members')
    page.click('#exitSocial')
    page.evaluate("""()=>{$('direction').value='reverse'; start(); gradeAnswer([],target.w)}""")
    page.reload()
    page.evaluate('resumeRound()')
    assert page.evaluate('locked && score===1 && trophies.backup().attempts===1')
    page.evaluate('returnHome()')
    page.click('#community')
    assert '1 correct' in page.inner_text('#record')
    assert page.evaluate("""Object.keys(localStorage).filter(k=>!k.startsWith('test26Greek'))
        .every(k=>localStorage.getItem(k)==='untouched')""")
    page.route('**/accounts-test/config.js',lambda r:r.fulfill(content_type='text/javascript',body='export default {}'))
    page.route('https://www.gstatic.com/**',lambda r:r.fulfill(headers={'Access-Control-Allow-Origin':'*'},
        content_type='text/javascript',body="""
        export const initializeApp=()=>({}), initializeAuth=()=>({}), getFirestore=()=>({});
        export class GoogleAuthProvider {}
        export const onAuthStateChanged=(a,f)=>{a.watch=f;f(null)};
        export const signInWithPopup=a=>a.watch(a.currentUser={uid:'sample',email:'test@example.org'});
        export const signOut=a=>a.watch(null);
        export const collection=(db,path,id,name)=>[path,id,name].join('/');
        export const serverTimestamp=()=>({toDate:()=>new Date()});
        export const addDoc=(path,data)=>{window.saved={path,data}};
        export const orderBy=()=>{}, limit=()=>{}, query=x=>x;
        export const getDocs=()=>({docs:[{data:()=>window.saved.data}]});
        """))
    page.on('dialog',lambda d:d.accept())
    page.reload()
    page.click('#community')
    page.click('#login')
    page.click('#uploadTest')
    page.wait_for_function('window.saved !== undefined')
    assert page.evaluate("""saved.path==='practiceTest/sample/copies' &&
        JSON.parse(saved.data.payload).trophies.attempts===1 && validBackup(JSON.parse(saved.data.payload))""")
    page.evaluate("testStore.setItem('test26GreekHistory',JSON.stringify([{total:10,score:9}]))")
    page.click('#restoreTest')
    page.wait_for_function("testStore.getItem('test26GreekHistory')==='[]'")
    assert page.evaluate("localStorage.getItem('greekTrophies26')==='untouched'")
    assert not errors, errors
    browser.close()
    print('Accounts preview and save isolation passed')
