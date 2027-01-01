"""Run with Python, Playwright and Chromium. No live site or user storage needed."""
from pathlib import Path
import re
import shutil
from playwright.sync_api import sync_playwright

PAGE = Path(__file__).resolve().parents[1] / 'greek-practice-v26.html'
URL = 'https://example.org/' + PAGE.name
HTML = PAGE.read_text(encoding='utf-8')
BUILD = int(re.search(r'const practiceBuild26 = (\d+);', HTML)[1])


def settings(page):
    page.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    run = page.evaluate
    assert run('activeWords().length') == 112
    assert run('new Set(bank.map(x=>x.w+"|"+exact(x))).size===bank.length')
    assert run('bank.every(x=>$(filterId(x)).checked)')
    page.click('#settingsToggle')
    page.select_option('#omega', '0')
    page.select_option('#NominalNoun', '1')
    for selected in range(3):
        for j in range(3):
            page.set_checked('#decl'+str(j), j == selected)
        assert run('j=>activeBank().length && activeBank().every(x=>x.v===declensions[j])', selected)
    page.click('#settingsBack')
    page.click('#statisticsToggle')
    page.click('.cardList summary')
    page.wait_for_selector('.cardEntry')
    assert run("document.querySelectorAll('.cardEntry').length===activeWords().length")
    assert 'Present' not in page.inner_text('#masteryStats')
    page.click('#statsBack')
    page.click('#settingsToggle')
    page.select_option('#NominalNoun', '0')
    page.select_option('#mi', '1')
    page.click('#formSummary')
    page.click('button:text("All verb forms")')
    assert run('activeWords().length') == 1657
    assert run("""()=>miVerbs.every(([lemma],j)=>{
      miVerbs.forEach((_,k)=>$('verb'+k).checked=k===j);
      const rows=activeBank();
      return rows.length && rows.every(x=>x.lemma===lemma);
    })""")
    page.reload()
    assert run('activeWords().length') == 1657
    page.click('#settingsToggle')
    page.click('#formSummary')
    page.click('button:text("Clear verb forms")')
    assert page.is_visible('#setupNote.invalid')
    for tense in ['Present','Imperfect']:
        page.select_option('#'+tense+'Indicative','1')
    page.click('#voiceSummary')
    page.uncheck('#voicePresent3')
    page.uncheck('#voiceImperfect0')
    assert not page.is_visible('#setupNote.invalid')
    page.reload()
    assert set(run('activeBank().map(x=>x.t+x.v)')) == {'PresentActive','ImperfectMiddle/Passive'}
    assert run("""()=>{
      $('direction').value='reverse';
      for(const mode of ['manual','combined','adaptive']){
        $('mode').value=mode;
        start(true);
        for(let j=0;j<30;j++){
          if(!['PresentActive','ImperfectMiddle/Passive'].includes(target.t+target.v) ||
             new Set(reverseOptions).size!==4 || !reverseOptions.includes(target.w)) return false;
          addQuestion();
        }
        returnHome();
      }
      return true;
    }""")


def updates(page):
    latest = HTML.replace(f'practiceBuild26 = {BUILD};', f'practiceBuild26 = {BUILD+1};')
    page.add_init_script("""
      window.tick=0;
      performance.now=()=>tick;
      window.checks=0;
      window.fetch=async(url, options)=>{
        checks++;
        if(checks===2) return new Promise(resolve=>window.finishCheck=resolve);
        return new Response('offline',{status:503});
      };
    """)
    visits = []

    def navigate(route):
        visits.append(route.request.url)
        route.fulfill(body=latest if len(visits)>1 else HTML, content_type='text/html')

    page.route(URL, navigate)
    page.goto(URL)
    run = page.evaluate
    run("tick=29999;togglePanel('settings');returnHome();document.dispatchEvent(new Event('visibilitychange'))")
    assert run('checks') == 1
    run("tick=30000;$('trophyButton').click();$('closeCase').click()")
    assert run('checks') == 2
    page.click('#startRound')
    page.wait_for_selector('#quiz')
    run('html=>finishCheck(new Response(html))', latest)
    run('pauseRound();returnHome()')
    assert page.is_visible('#resume') and len(visits)==1
    page.click('#resume')
    page.wait_for_selector('#quiz')
    run("""()=>{for(let j=0;j<total;j++){
      gradeAnswer([target],target.w);
      if($('replay').open)$('replay').close();
      advance();
    }}""")
    page.wait_for_function("!localStorage.getItem(pendingKey)")
    assert page.is_visible('#results') and len(visits)==1
    run('progressOperations++;returnHome()')
    before = run('Object.fromEntries(Object.entries(localStorage))')
    assert 'greekTrophies26' in before and 'greekAdaptiveV2' in before
    run('progressOperations--')
    page.wait_for_function('practiceBuild26 === '+str(BUILD+1))
    assert visits == [URL, URL]
    assert before == run('Object.fromEntries(Object.entries(localStorage))')


def update_recovery(page):
    # Simulate a hung request, then two stale navigations without waiting ten minutes.
    page.add_init_script("""
      window.tick=0;
      performance.now=()=>tick;
      Date.now=()=>1700000000000+tick;
      const schedule=window.setTimeout;
      window.setTimeout=(fn,ms,...args)=>schedule(fn,ms===10000?5:ms,...args);
      window.fetch=(url,{signal})=>new Promise((resolve,reject)=>{
        signal.onabort=()=>{window.aborted=true;reject(signal.reason)};
      });
    """)
    page.route(URL,lambda r:r.fulfill(body=HTML,content_type='text/html'))
    page.goto(URL)
    page.wait_for_function('window.aborted')
    key='practiceReload:/greek-practice-v26.html'
    page.evaluate(r"""([key,build])=>{
      sessionStorage[key]=build;
      sessionStorage[key+':retryAt']=Date.now()+600000;
      window.fetch=async()=>new Response('const practiceBuild26 = '+build+';\\n</html>');
      tick=30000;
      togglePanel('settings');returnHome();
    }""",[key,BUILD+1])
    assert page.evaluate("tick") == 30000
    with page.expect_navigation():
        page.evaluate("tick=600001;togglePanel('settings');returnHome()")
    assert page.evaluate("tick") == 0


def failed_save(page):
    page.route(URL,lambda r:r.fulfill(body=HTML,content_type='text/html'))
    page.goto(URL)
    page.evaluate("""()=>{
      start();
      const save=Storage.prototype.setItem;
      Storage.prototype.setItem=function(key,value){
        if(key===pendingKey) throw Error('Storage full');
        save.call(this,key,value);
      };
      gradeAnswer([target],target.w);
    }""")
    assert page.evaluate('saveFailed && changedKeys.size>0')


def interruptions(page):
    page.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    run = page.evaluate
    for key in ['greekPending26', 'greekResume22', 'greekTrophies26', 'greekHistory', 'cleanup', 'legacy']:
        run("""()=>{localStorage.clear()}""")
        page.reload()
        expected = run("""key=>{
          $('direction').value='reverse';$('count').value='10';start();
          const final=key==='greekHistory';
          if(final) for(let n=0;n<9;n++){
            gradeAnswer([],target.w);
            if($('replay').open)$('replay').close();
            advance();
          }
          const before=localStorage.greekResume22;
          const method=key==='cleanup'?'removeItem':'setItem';
          const save=Storage.prototype[method];
          Storage.prototype[method]=function(k,...args){
            if(k===(key==='cleanup'?journalKey:key))throw Error('simulated interruption');
            return save.call(this,k,...args);
          };
          gradeAnswer([],target.w);
          if(key==='legacy')localStorage.greekResume22=before;
          else if(!saveFailed || !localStorage.getItem(journalKey))throw Error('Unprotected grade '+key);
          return stats._clock;
        }""", key)
        page.reload()
        assert run('stats._clock') == expected, key
        assert run('!localStorage.getItem(journalKey) && !saveFailed && !blocked()'), key
        if key == 'greekHistory':
            assert run('JSON.parse(localStorage.greekHistory).length===1 && !localStorage.greekResume22')
            assert run('trophies.backup().rounds===1 && trophies.backup().perfect===10')
            assert run("!!trophies.backup().earned['perfect-0']")
        else:
            page.click('#resume')
            page.wait_for_selector('#next')
            assert run('locked && score===1 && streak===1 && i===0'), key
            page.click('#next')
            assert run('i===1 && !locked')
        assert run('stats._clock.n===trophies.backup().attempts && trophies.backup().run===stats._clock.n')
        previous = run('trophies.backup()')
        page.reload()
        assert run('trophies.backup()') == previous
    run("""()=>{localStorage.clear()}""")
    page.reload()
    assert run("""()=>{
      start();
      const save=Storage.prototype.setItem;
      Storage.prototype.setItem=function(key,v){
        if(key===journalKey)throw Error('quota');
        save.call(this,key,v);
      };
      gradeAnswer([target],target.w);
      const ownerBefore=owner;
      if(claimRound() || owner!==ownerBefore || stats._clock.n!==1 || !saveFailed) return false;
      Storage.prototype.setItem=save;
      advance();
      return !saveFailed && i===1 && readStats()._clock.n===1 && trophies.backup().attempts===1;
    }""")


def replacement_recovery(page):
    page.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    page.on('dialog', lambda dialog: dialog.accept())
    run = page.evaluate
    assert run("""async()=>{
      start();gradeAnswer([target],target.w);
      await flushStats();
      const before=JSON.stringify(localStorage);
      const save=Storage.prototype.setItem;
      Storage.prototype.setItem=function(k,v){
        if(k==='greekAdaptiveV2')throw Error('quota');
        save.call(this,k,v);
      };
      await resetLearningStats();
      await importStats(new Blob([JSON.stringify({version:24,history:[],stats:{},trophies:trophies.backup()})]));
      Storage.prototype.setItem=save;
      const original=JSON.parse(before);
      return Object.keys(original).every(k=>original[k]===localStorage[k]) && !localStorage.greekCommit26;
    }""")
    page.reload()
    run("""async()=>{
      const db=await new Promise(resolve=>{
        const req=indexedDB.open('greekPracticeProgress',1);
        req.onupgradeneeded=()=>req.result.createObjectStore('progress');
        req.onsuccess=()=>resolve(req.result);
      });
      const tx=db.transaction('progress','readwrite');
      tx.objectStore('progress').put({stats:{'Word: stale':{n:10,c:10}}},'current');
      await new Promise(resolve=>tx.oncomplete=resolve);
      db.close();
      await resetLearningStats();
      start();gradeAnswer([target],target.w);await flushStats();
    }""")
    page.reload()
    assert run("stats._clock.n===1 && !stats['Word: stale'] && trophies.backup().attempts===2")
    run("localStorage.greekHistory='bad JSON'")
    page.reload()
    assert run("blocked() && !$('rawCopy').hidden && localStorage.greekHistory==='bad JSON'")


def ownership(page):
    page.context.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    other=page.context.new_page()
    other.goto(URL)
    other.on('dialog', lambda d:d.accept())
    page.evaluate("start();pauseRound();returnHome();start()")
    other.evaluate("start(true)")
    saved=other.evaluate("localStorage.greekResume22")
    page.click('#replaceDialog button:last-child')
    page.wait_for_function("$('replaceDialog').open")
    assert page.evaluate("localStorage.greekResume22") == saved
    page.evaluate("$('replaceDialog').close();resumeRound()")
    other.wait_for_function("$('quiz').hidden")
    page.evaluate("""()=>{
      for(let j=0;j<total;j++){
        gradeAnswer([],'wrong');
        if($('replay').open)$('replay').close();
        advance();
      }
    }""")
    assert page.is_visible('#results')
    other.evaluate('resetLearningStats()')
    page.wait_for_function("$('results').hidden")
    assert page.evaluate("!mistakes.length && !localStorage.greekResume22")


def trophy_rules(page):
    page.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    result = page.evaluate("""() => {
      const stage={data:trophies.backup()}, d=stage.data, word=words[0];
      d.struggling['normal|'+word]=true;
      d.attempts=1;
      total=10;
      answerMode='normal';
      const snapshots=[];
      function play(id,size,retry=false,miss=false){
        retryRound=retry;
        roundId=id;
        pool=[{words:words.slice(0,size)},{words:words.slice(0,size)}];
        round=Array(total).fill(word);
        for(i=0;i<total;i++){
          const hit=!miss || i!==0;
          roundCorrect[i]=hit;
          if(!retry) streak=hit ? streak+1 : 0;
          stats['normal | Word: '+word]={n:i+1,recent:roundCorrect.slice(0,i+1).map(Number)};
          trophies.answer(stage);
          if(id==='small' && !i && d.recovered[word]) throw Error('Premature recovery');
        }
        trophies.complete(stage);
        if(!trophies.valid(trophies.backup(d))) throw Error('Invalid export');
        snapshots.push([d.run,d.perfectRounds,d.rounds,d.peakMastery,!!d.recovered[word]]);
      }
      play('small',9);
      play('regular',10);
      play('retry',10,true,true);
      play('narrow',1);
      play('miss',1,false,true);
      return snapshots;
    }""")
    assert result == [[0,0,1,1,True], [10,1,2,1,True], [10,1,2,1,True],
                      [10,1,3,1,True], [0,1,4,1,True]], result


def tier_progression(page):
    page.route(URL, lambda route: route.fulfill(body=HTML, content_type='text/html'))
    page.goto(URL)
    page.evaluate("""() => {
      const data=trophies.backup();
      total=10;
      window.creditFixture=()=>{
        Object.assign(data,{round:roundId='fixture',count:10,right:8,newAwards:[],finished:false});
        localStorage.setItem(trophies.storageKey,JSON.stringify(data));
        const ids=trophies.complete();
        Object.assign(data,trophies.backup());
        if(!trophies.valid(data)) throw Error('Invalid backup');
        return ids;
      };
      window.fixture=data;
      Object.assign(data,{attempts:20000,rounds:999,perfect:10,perfectRounds:100,
        streak:200,peakMastery:400,parse:9000,choice:9000});
      data.earned['attempts-2']=123;
      for(const w of words)data.mastered[w]=true;
      for(const w of words.slice(0,200))data.struggling['normal|'+w]=true;
    }""")
    assert page.evaluate('creditFixture()') == ['rounds-0']
    assert page.evaluate('fixture.earned["attempts-2"]===123 && !fixture.earned["attempts-1"]')
    page.evaluate("""() => {
      for(const w of words.slice(0,200))fixture.recovered[w]=true;
      fixture.earned['elite-perfect-3']=456;
      fixture.perfect=100;
      window.seedTier=(t,elite=false)=>{
        for(const k of ['perfect','streak','attempts','parse','choice','mastery','recover']){
          fixture.earned[(elite?'elite-':'')+k+'-'+t]??=123;
        }
      };
      seedTier(0);
      delete fixture.earned['attempts-0'];
      Object.assign(fixture,{last:8,count:9,finished:false});
      localStorage.setItem(trophies.storageKey,JSON.stringify(fixture));
      i=9;round[i]=words[0];roundCorrect[i]=false;
      const ids=trophies.answer();
      if(trophies.complete().length)throw Error('Double credit');
      Object.assign(fixture,trophies.backup());
      trophies.notify(ids);
    }""")
    assert page.inner_text('#replay h2') == 'Bronze complete'
    assert page.locator('#replay .tierLock').count() == 1
    assert page.evaluate('!fixture.earned["rounds-1"] && !fixture.earned["elite-rounds-0"]')
    page.click('#replay [aria-controls]')
    assert page.locator('.sealedTier').count() == 2
    assert page.locator('.prize.locked img').first.evaluate("e=>getComputedStyle(e).filter") == 'grayscale(1)'
    assert page.locator('#closestAward img').evaluate("e=>getComputedStyle(e).filter") == 'grayscale(1)'
    assert page.locator('.sealedTier img').evaluate_all(
        "imgs=>imgs.length>0 && new Set(imgs.map(e=>e.src)).size===1 && imgs.every(e=>"
        "getComputedStyle(e).pointerEvents==='none' && !e.draggable && "
        "getComputedStyle(e).filter==='brightness(0)')")
    assert page.locator('.sealedTier h3 .tierLock').count() == 2
    page.click('[data-set="Elite"]')
    assert page.locator('.sealedTier').count() == 4
    assert page.locator('[data-award="elite-perfect-3"]').count() == 1
    page.click('#closeCase')
    # Older saves may already contain Elite medals. Verify cross-version import.
    backup = page.evaluate('trophies.backup()')
    other = page.context.new_page()
    url = URL.replace('v26', 'v27')
    other.route(url, lambda route: route.fulfill(
        body=PAGE.with_name('greek-practice-v27.html').read_text(encoding='utf-8'),
        content_type='text/html'))
    other.on('dialog', lambda dialog: dialog.accept())
    other.goto(url)
    other.evaluate("""async awards => {
      const data={version:24,stats:{},history:[],trophies:awards};
      await importStats(new Blob([JSON.stringify(data)]));
    }""", backup)
    assert other.evaluate('trophies.backup()') == backup
    assert page.evaluate('trophies.backup()') == backup
    other.close()
    for t in [1, 2, 3]:
        page.evaluate('t=>{seedTier(t); trophies.notify(creditFixture())}', t)
        assert page.locator('#replay .tierMedals img').count() == 8
        if t == 3:
            assert page.inner_text('#replay .eliteTitle') == 'Elite unlocked'
        page.click('#replay button:first-child')
        page.click('#replay button:first-child')
    assert page.evaluate('!fixture.earned["elite-rounds-0"] && fixture.earned["elite-perfect-3"]===456')
    assert page.evaluate('creditFixture()') == ['elite-rounds-0']
    page.evaluate("""() => {
      for(let t=0;t<4;t++){
        seedTier(t,true);
        if(t<3) fixture.earned['elite-rounds-'+t]=123;
      }
      trophies.notify(creditFixture());
    }""")
    assert page.evaluate('fixture.earned["attempts-2"]===123 && fixture.earned.olympus && Object.keys(fixture.earned).length===65')
    page.click('#replay button:first-child')
    assert page.inner_text('#replay h2') == 'Crown of Olympus'
    page.click('#replay button:first-child')
    assert page.evaluate('creditFixture()') == []


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        for test in [trophy_rules, interruptions, replacement_recovery, ownership, tier_progression, settings, updates, update_recovery, failed_save]:
            context = browser.new_context()
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.set_default_timeout(10000)
            test(page)
            assert not errors, errors
            context.close()
            print(test.__name__, 'passed')
        browser.close()
