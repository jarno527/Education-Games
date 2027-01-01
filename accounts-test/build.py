"""Generate a standalone test page. Production never loads the experiment."""
from pathlib import Path
import re
here = Path(__file__).resolve().parent
root = here.parent
page = (root/'greek-practice-v26.html').read_text()
page = page.replace('greek-practice-v26.html','greek-practice-v26-test.html')
page = page.replace('greek-practice-stats.json','greek-test-stats.json')
# Include message keys, lock names and unquoted object properties.
page = re.sub(r'\bgreek(?=[A-Z])','test26Greek',page)
page = page.replace('localStorage.', 'testStore.')
page = page.replace('<script>',"""<script>
const testStore = {
  key(k){
    if(!k.startsWith('test26Greek')) throw Error('Unexpected test storage key');
    return k;
  },
  getItem(k){return localStorage.getItem(this.key(k))},
  setItem(k,v){localStorage.setItem(this.key(k),v)},
  removeItem(k){localStorage.removeItem(this.key(k))}
};
""",1)
page = page.replace('<title>', '<meta name="robots" content="noindex"><title>TEST · ',1)
page = page.replace('</h1></header>', '''</h1><button id="community" style="margin-left:auto">Accounts · Test</button></header>''',1)
page = page.replace('<section id="home">','<section id="home"><small>TEST · Separate progress on this device</small>',1)
page = page.replace('</script>', '</script>\n'+(here/'panel.html').read_text(),1)
(root/'greek-practice-v26-test.html').write_text(page)
