import config from './config.js';
const el=id=>document.getElementById(id);
const panel=el('social');
const status=message=>el('status').textContent=message;
const teamKey='test26GreekTeam';
function show(view){
  for(const button of panel.querySelectorAll('[data-view]')){
    const active=button.dataset.view===view;
    button.setAttribute('aria-pressed',String(active));
    el(button.dataset.view).hidden=!active;
  }
  const total=snapshot()['Overall accuracy'];
  el('record').textContent=total.c+' correct · '+total.n+' attempts · Best streak '+bestStreak;
  const players=[['Lydia',86],['Luke',53],['Anna',32],['You',total.c]];
  el('rankings').replaceChildren();
  let rank=0;
  players.sort((a,b)=>b[1]-a[1]).forEach(([name,count],i)=>{
    if(!i || players[i-1][1]!==count) rank=i+1;
    line('rankings',rank+'.  '+name,count);
  });
  const joined=testStore.getItem(teamKey)==='yes';
  el('members').replaceChildren();
  if(joined){
    for(const [name,n] of [['You',Math.min(25,bestStreak)],['Luke',25],['Anna',25]]){
      line('members',name,n+' / 25');
      const bar=document.createElement('progress');
      bar.max=25;
      bar.value=n;
      bar.setAttribute('aria-label',name);
      el('members').append(bar);
    }
  }
  el('goal').textContent=joined?(bestStreak>=25?'Team goal reached!':'Your best test streak counts towards this preview.'):'';
  el('joinTest').textContent=joined?'Leave practice team':'Join practice team';
}
function line(parent,label,value){
  const row=document.createElement('div');
  row.className=label.endsWith('You')?'line me':'line';
  row.append(label);
  const b=document.createElement('b');
  b.textContent=value;
  row.append(b);
  el(parent).append(row);
}
el('community').onclick=()=>{show('account');panel.showModal()};
el('exitSocial').onclick=()=>panel.close();
panel.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>show(b.dataset.view));
el('joinTest').onclick=()=>{
  testStore.setItem(teamKey,testStore.getItem(teamKey)==='yes'?'no':'yes');
  show('team');
};

let auth,db,google,fs;
function bind(id,action){
  el(id).onclick=async()=>{
    const controls=panel.querySelectorAll('button');
    controls.forEach(b=>b.disabled=true);
    progressOperations++;
    try {await action()}
    catch(e){status('Could not finish. Check your connection and project settings. '+(e.code||''))}
    finally {progressOperations--;controls.forEach(b=>b.disabled=false)}
  };
}
if(config){
  const base='https://www.gstatic.com/firebasejs/11.10.0/';
  try {
    const [app,identity,store]=await Promise.all(['app','auth','firestore-lite'].map(
      name=>import(base+'firebase-'+name+'.js')));
    const project=app.initializeApp(config);
    google=identity;
    fs=store;
    auth=google.initializeAuth(project,{persistence:google.inMemoryPersistence,
      popupRedirectResolver:google.browserPopupRedirectResolver});
    db=fs.getFirestore(project);
    el('login').disabled=false;
    google.onAuthStateChanged(auth,user=>{
      el('identity').textContent=user?.email||'Guest';
      el('login').hidden=!!user;
      el('cloudActions').hidden=!user;
      status(user?'Private test backups · Signed in until reload.':'Optional sign-in for private backups.');
    });
    bind('login',()=>google.signInWithPopup(auth,new google.GoogleAuthProvider()));
    bind('logout',()=>google.signOut(auth));
    const copies=()=>fs.collection(db,'practiceTest',auth.currentUser.uid,'copies');
    bind('uploadTest',async()=>{
      if(!confirm('Save this browser’s test progress to '+auth.currentUser.email+'?')) return;
      const payload=await serialStudy(()=>{
        const data={version:24,stats:readStats(),history:stored('test26GreekHistory',[]),
          trophies:trophies.backup(),unfinished:unfinishedRegularRound()};
        if(blocked()||saveFailed||!validBackup(data)) return;
        return JSON.stringify(data);
      });
      if(!payload) return status('Resolve local save problems before uploading.');
      if(new Blob([payload]).size>900000) return status('Too large for a test copy. Export locally from Statistics.');
      await fs.addDoc(copies(),{payload,created:fs.serverTimestamp()});
      status('Private copy saved. Previous copies were kept.');
    });
    bind('restoreTest',async()=>{
      const result=await fs.getDocs(fs.query(copies(),fs.orderBy('created','desc'),fs.limit(1)));
      if(result.empty) return status('No cloud copy found.');
      const copy=result.docs[0].data();
      if(!confirm('Review test backup from '+copy.created.toDate().toLocaleString()+'?')) return;
      panel.close();
      await importStats(new Blob([copy.payload]));
    });
  } catch {status('Account service unavailable. Guest practice still works.')}
}
