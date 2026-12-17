// Optional browser acceptance run: node check-ui.mjs (Python 3, Node 22+, Chrome).
import {spawn} from 'node:child_process';
import {mkdtempSync,existsSync,readFileSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import assert from 'node:assert/strict';
import {setTimeout as delay} from 'node:timers/promises';
const tmp=mkdtempSync(tmpdir()+'/coach-'), chrome=process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
assert(existsSync('index.html'),'Missing Coach workspace');
const srv=spawn('python3',['-B','-u','-m','http.server','0','--bind','127.0.0.1']);
const browser=spawn(chrome,['--headless','--disable-background-networking','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+tmp+'/profile','about:blank'],{stdio:'ignore'});
let base='',ws,startup='';
srv.stdout.on('data',b=>{
 if(base)return;
 startup+=b;
 const port=startup.match(/port (\d+)\s/);
 if(port)base='http://127.0.0.1:'+port[1]+'/';
});srv.stderr.resume();
async function until(test,msg){for(let i=0;i<100;i++){if(await test())return;await delay(60)}throw Error(msg)}
try {
 await until(()=>base&&existsSync(tmp+'/profile/DevToolsActivePort'),'Startup failed');
 const port=readFileSync(tmp+'/profile/DevToolsActivePort','utf8').split('\n')[0];
 const page=(await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t=>t.type==='page');
 ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise(resolve=>ws.onopen=resolve);
 const pending=new Map(),errors=[];let n=0;
 ws.onmessage=({data})=>{const m=JSON.parse(data);if(m.id){pending.get(m.id)(m);pending.delete(m.id)}if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.text);if(m.method==='Network.requestWillBeSent'&&m.params.documentURL.includes('/accountability-coach/demo/')&&!m.params.request.url.startsWith('data:')&&m.params.type!=='Document')errors.push(m.params.request.url)};
 const send=(method,params={})=>new Promise((resolve,reject)=>{pending.set(++n,m=>m.error?reject(Error(m.error.message)):resolve(m.result));ws.send(JSON.stringify({id:n,method,params}))});
 async function js(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception.description);return r.result.value}
 const click=async s=>{const q=`document.querySelector(${JSON.stringify(s)})`;await until(()=>js(`${q}?.getClientRects().length && !${q}.disabled`),s);await js(`${q}.click()`)};
 const wait=exp=>until(()=>js(exp),exp);
 for(const d of ['Runtime','Network','Page'])await send(d+'.enable');
 await send('Network.setBlockedURLs',{urls:['https://*','http://localhost/*']});
 await send('Network.setCacheDisabled',{cacheDisabled:true});
 const pagePath='accountability-coach/',demo=pagePath+'demo/';
 const size=async width=>{await send('Emulation.setDeviceMetricsOverride',{width,height:width<700?844:920,deviceScaleFactor:1,mobile:width<700});await delay(80)};
 const nav=async path=>{await send('Page.navigate',{url:base+path});await wait(`location.href===${JSON.stringify(base+path)}&&document.readyState==='complete'`)};
 const snap=async name=>{if(process.env.SHOTS){await delay(150);writeFileSync(process.env.SHOTS+'/'+name+'.png',Buffer.from((await send('Page.captureScreenshot')).data,'base64'))}};
 const fit=async ()=>assert(await js('document.documentElement.scrollWidth<=innerWidth'),'overflow '+await js('location.href'));
 for(const w of [1440,390]){
   await size(w);await nav('');await click(w>1180?'[data-explore-toggle]':'[data-mobile-toggle]');
   await click((w>1180?'#sh-mega':'#sh-mobile')+' a[href="/accountability-coach/"]');
   await wait(`location.pathname==='/accountability-coach/'&&document.readyState==='complete'`);await fit();await snap('landing-'+w);
   assert(await js(`document.querySelector('.ac-action').getBoundingClientRect().bottom<innerHeight`));
   await click('details summary');assert(await js(`document.querySelector('details').open`));
 }
 await nav('');await click('#coach-intro a');await wait(`location.pathname==='/accountability-coach/'`);
 await nav('ai-consultant-victoria-bc/');await click('.service-quicklinks [href="/accountability-coach/"]');await wait(`location.pathname==='/accountability-coach/'`);
 for(const w of [320,390,768,1024,1440]){await size(w);await fit()}
 console.log('PASS: homepage, desktop Explore, mobile drawer, services, FAQ, five widths');
 if(!process.env.LANDING_ONLY){
 // All communication examples are synthetic. Exercise every filter against the actual rows.
 await nav(demo);await wait(`document.querySelector('#inbox:not([hidden])')!==null`);
 assert.equal(await js(`$('inbox').querySelector('.label').textContent`),'Inbox');
 assert.equal(await js(`$('inbox').querySelector('h2').textContent`),'Communications');
 assert.equal(await js(`$('inbox').querySelector('p').textContent`),'Your latest incoming emails');
 const choose=async(id,value)=>js(`(()=>{const el=$(${JSON.stringify(id)});el.value=${JSON.stringify(value)};el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
 const rows=async()=>js(`[...document.querySelectorAll('#threads details:not([hidden])')].map(d=>({...d.dataset}))`);
 for(const [kind,n] of Object.entries({Email:20,Phone:5,Text:15,Social:4})){
   await choose('commType',kind);const r=await rows();assert.equal(r.length,n);assert(r.every(x=>x.type===kind));
 }
 await click('#clearComm');const all=await rows();assert.equal(all.length,44);
 assert.equal(new Set(all.map(x=>x.mid)).size,44);
 assert(all.every((x,j)=>!j||Number(x.at)<Number(all[j-1].at)));
 for(const status of ['Missed','Needs review'])assert(all.filter(x=>x.type==='Email'&&x.status===status&&Number(x.at)<-1440).length>=2);
 await click('#threads details summary');await click('#threads details[open] .primary');assert(await js(`$('task').open&&$('taskName').innerText.includes('Derek')`));await click('#dismissWork');
 await click('#threads details[open] summary');
 const hit=all.find(x=>x.type==='Email'&&x.status==='Missed');
 await choose('commSource',hit.source);await choose('commUrgency',hit.urgency);await choose('commType',hit.type);await choose('commStatus',hit.status);
 assert.deepEqual(await rows(),all.filter(x=>['source','urgency','type','status'].every(k=>x[k]===hit[k])));
 await click('#threads details:not([hidden]) summary');await click('#threads details[open] button');
 assert.equal((await rows()).length,all.filter(x=>['source','urgency','type','status'].every(k=>x[k]===hit[k])).length-1);
 await choose('commStatus','Reviewed');assert.equal((await rows()).length,1);await click('#clearComm');
 await choose('commType','Phone');await choose('commSource','Partner');await choose('commStatus','Reviewed');
 assert(await js(`!$('noMatches').hidden`));await click('#clearComm');
 console.log('PASS: Communications · 44 new records, older mail, filters, review and clear');
 assert(await js(`$('inbox').nextElementSibling?.id==='schedule'&&$('schedule').nextElementSibling?.id==='accounts'`),'Calendar and accounting must immediately follow Communications');
 assert(await js(`$('calendarDays').children.length===7&&$('agendaList').innerText.includes('Fence')&&$('agendaList').innerText.includes('Cedar Lane')`));
 assert(await js(`$('bankClose').innerText.includes('31,500')&&$('accounts').innerText.includes('14,000')`));
 await click('#calendarDays button:nth-child(2)');assert(await js(`$('calendarDays').children[1].getAttribute('aria-pressed')==='true'`));
 await click('#nextWeek');assert(await js(`$('calendarAction').disabled`));await click('#prevWeek');
 await click('#calendarAction');await click('#refreshDay');await wait(`$('agendaList').innerText.includes('Supplier pickup')`);
 assert(await js(`Number($('holdDay').value)===state.clock.morning-465`),'Hold must default to the day selected on Calendar');await click('#dismissWork');
 await click('#calToday');assert(await js(`$('agendaList').innerText.includes('Supplier pickup')`));
 await click('#payrollAction');await wait(`$('task').open&&$('task').innerText.includes('31,500')`);await click('#dismissWork');
 for(const w of [320,390,768,1024,1440]){
   await size(w);await fit();
   for(const id of ['inbox','schedule','accounts']){
     await js(`$('${id}').scrollIntoView({block:'start'})`);assert(await js(`$('${id}').scrollWidth<=$('${id}').clientWidth`),id+' overflow '+w);
     if([390,1440].includes(w))await snap(id+'-'+w);
   }
 }
 console.log('PASS: Calendar, refreshed schedule, accounting, payroll, section order and responsive widths');
 await nav(pagePath);
 await click('.ac-lead .ac-action');await wait(`location.hash==='#briefing' && document.querySelector('#guide')?.innerText.includes('Good morning')`);
 await click('#guide [data-op=take]');await click('#cancel');assert(await js(`record('fence').owner==='Unassigned'`));
 await click('#guide [data-op=take]');await click('#confirm');await click('#guide [data-op=delegate]');await click('#confirm');
 await click('#nextBrief');await click('#guide [data-op=remind]');await click('#confirm');await click('#nextBrief');await click('#nextBrief');await click('#saveRecap');
 await wait(`document.querySelector('#recap').innerText.includes('11:30')`);
 const savedTime=await js('state.clock.label');
 await click('[data-email=followup]');await click('#confirm');await wait(`document.querySelector('#brief').innerText.includes('9:15')`);
 await click('#evening');await click('#confirm');await wait(`document.querySelector('#dayReview').innerText.includes('Jordan')`);
 assert.deepEqual(await js(`state.history.filter(h=>['expired','checkpoint','miss'].includes(h.op)).map(h=>h.minute).reverse()`),[555,601,690,721]);
 await click('#morning');await click('#confirm');await wait(`document.querySelector('#headline').innerText.includes('2 overdue')`);
 await click('#brief [data-op=reschedule]');await js(`document.querySelector('#reason').value='<b>test</b>'`);await click('#confirm');await wait(`document.querySelector('#history').innerText.includes('<b>test</b>')`);assert(await js(`!document.querySelector('#history b')`));
 await click('#morning');await click('#confirm');await wait(`document.querySelector('#advice').innerText.includes('repeated delays')`);
 assert(await js(`document.querySelector('#recap summary').textContent.endsWith(${JSON.stringify(savedTime)})`),'recap must retain the original practice time');
 assert.deepEqual(await js('insights(state).missed'),[], 'Tuesday target missed before Wednesday');
 await click('#backlog');await click('#confirm');await wait(`document.querySelector('#advice').innerText.includes('8,450')`);await click('#score summary');
 await js(`document.querySelector('#score').scrollIntoView()`);await snap('dashboard');
 for(const w of [320,390,768,1024,1440]){await size(w);await fit()}
 await click('#resetDemo');await click('#confirmReset');await wait(`document.querySelector('#headline')?.innerText.includes('3 open') && document.querySelector('#badge')?.hidden`);
 assert(await js(`!document.querySelector('#history').innerText.includes('test') && !document.querySelector('#advice').innerText.includes('8,450')`));
 const ask=async(q,part)=>{await js(`document.querySelector('#question').value=${JSON.stringify(q)};document.querySelector('#ask').requestSubmit()`);await wait(`document.querySelector('#chat .answer:last-child')?.innerText.includes(${JSON.stringify(part)})`)};
 await click('[data-email=snow]');await click('[data-email=snow]');assert.equal(await js(`state.unread`),1);
 await click('[data-email=bill]');await click('#launcher');await wait(`selected==='bill' && state.unread===1`);
 await ask('What if $7,250 arrives late?','24,250');await click('#panel [data-op=slip]');await click('#confirm');await wait(`document.querySelector('#selected').innerText.includes('26,500')`);
 assert(await js(`$('bankClose').innerText.includes('26,500')`));
 await click('#close');await click('#launcher');await ask('What if clearing takes 23 minutes?','3 min short');await click('#panel [data-op=queue]');await click('#confirm');await click('#panel [data-op=reroute]');await click('#confirm');await wait(`record('snow').status==='Blocked'`);
 await click('#close');await click('[data-email=lunch]');await click('#launcher');await click('#panel [data-op=reserve]');await click('#cancel');assert(await js(`record('lunch').actions.includes('reserve')`));await click('#panel [data-op=reserve]');await click('#confirm');await wait(`record('lunch').detail.includes('No invitation')`);await ask('Was Alex invited?','invitation');
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});await wait(`document.activeElement.id==='launcher'`);
 await send('Network.setCacheDisabled',{cacheDisabled:false});
 for(const key of ['snow','bill','lunch','evening']){
   await size(390);await nav(pagePath);await click(`main a[href$="#${key}"]`);
   if(key==='evening'){await wait(`document.querySelector('#review')?.open`);await click('#confirm');await wait(`!document.querySelector('#dayReview').hidden`)}
   else{await wait(`document.querySelector('#panel') && !document.querySelector('#panel').hidden && selected==='${key}'`);await snap(key);assert(await js(`document.querySelector('#panel').scrollWidth<=document.querySelector('#panel').clientWidth`))}
   await fit();
 }
 await nav(demo);await wait(`!!document.querySelector('#brief [data-op=take]')`);await snap('phone');await click('#startBrief');await snap('brief');
 assert(await js(`!!document.querySelector('#guide [data-work="phone"]')`),'No in-brief call action');
 await click('#guide [data-work="phone"]');await click('#placeCall');await click('#noAnswer');
 await wait(`record('fence').status!=='Resolved'&&state.history[0]?.op==='attempt'`);
 await click('#dismissWork');await click('#guide [data-work="phone"]');await click('#placeCall');await click('#reached');
 await wait(`record('fence').status==='Resolved'`);await click('#doNext');
 await wait(`document.querySelector('#guide h2').innerText.includes('Cedar Lane')`);
 assert(await js(`!!document.querySelector('#guide .promptBox [data-work=quote]')`),'Build quote missing');
 const setField=async(id,value)=>js(`(()=>{const el=document.getElementById('${id}');el.value=${JSON.stringify(value)};el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}))})()`);
 const fitsTask=async()=>{await fit();assert(await js(`$('task').open&&$('task').scrollWidth<=$('task').clientWidth`),'Work dialog overflow')};
 await click('#launcher');await ask('What did I do yesterday?', 'yesterday');
 assert(await js(`!$('chat').lastElementChild.querySelector('p').textContent.includes('F-17')`),'Today leaked into yesterday');await click('#close');
 await click('#guide .promptBox [data-work=quote]');await fitsTask();await snap('quote');
 assert(await js(`!!document.querySelector('#task #chatHere')`),'Coach unavailable in quote');
 await click('#chatHere');await ask('What is the total for this quote?','2,450.00');await snap('inside-quote');
 await ask('Can we cover payroll?','31,500');await click('#close');
 assert(await js(`$('task').open&&$('qty0').value==='1'&&!$('talkLayer').open`));
 await setField('price0','-1');assert(await js(`$('attach').disabled`));await setField('price0','25.17');await setField('qty0','3');
 await click('#chatHere');await ask('What is the quote total?','875.51');await click('#close');
 await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
 await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
 await wait(`!$('task').open`);
 await wait(`document.querySelector('#guide .promptBox').innerText.includes('875.51')&&!document.querySelector('#guide .promptBox').innerText.includes('2,450')`);
 await click('#guide .promptBox [data-work=quote]');
 assert(await js(`$('price0').value==='25.17'`));
 await click('#attach');await setField('mailBody','Cedar <b>test</b>');await click('#previewMail');
 assert(await js(`$('task').innerText.includes('Cedar <b>test</b>')&&!$('task').querySelector('b')`));
 await click('#editMail');await click('#dismissWork');await click('#workTools [data-work=reply]');
 assert(await js(`$('mailBody').value==='Cedar <b>test</b>'`));await click('#previewMail');await fitsTask();await snap('preview');await click('#sendMail');
 await wait(`record('draft').status==='Resolved'&&state.history[0].quote[0].cents===2517&&state.history[0].body==='Cedar <b>test</b>'`);
 await click('#doNext');await wait(`briefing.ids[briefing.step]==='calendar'`);
 const tool=k=>click(`#workTools [data-work=${k}]`);
 assert(await js(`!!document.querySelector('#guide .promptBox [data-work=calendar]')`),'Calendar missing');
 await tool('calendar');await click('#refreshDay');await wait(`$('holdTime')`);await setField('holdTime','10:00');assert(await js(`$('addHold').disabled`));
 await setField('holdTime','09:00');await fitsTask();await click('#addHold');await wait(`state.history[0]?.op==='hold'&&state.history[0].start===540`);
 assert(await js(`$('agendaList').innerText.includes('9:00 AM')`));
 await click('#doneWork');await tool('calendar');assert(await js(`$('task').innerText.includes('9:00 AM')`));await click('#dismissWork');
 await tool('payroll');await fitsTask();assert(await js(`$('task').innerText.includes('14,000')&&$('task').innerText.includes('31,500')&&!record('bill')`));await click('#dismissWork');
 await tool('staff');await setField('teamBody','Bring samples');await click('#sendTeam');await wait(`state.history[0]?.body==='Bring samples'&&state.history[0]?.to==='Jordan'`);await click('#doneWork');
 await tool('video');await click('#joinRoom');await fitsTask();await setField('minutes','Follow up Tuesday');await click('#leaveRoom');await wait(`state.history[0]?.note==='Follow up Tuesday'`);await click('#doneWork');
 await tool('reply');await setField('mailThread','fence');await setField('mailBody','Thanks Samira');await click('#previewMail');await click('#sendMail');await wait(`state.history[0]?.to==='samira@example.com'&&!state.history[0]?.quote`);await click('#doneWork');
 await click('#finishReview');const nextMorning=await js('state.clock.morning');
 await click('#morning');await click('#confirm');await wait(`state.clock.now===${nextMorning}`);
 await click('#launcher');await ask('What did I do yesterday?', 'F-17');await click('#close');
 await click('#resetDemo');await click('#confirmReset');await wait(`typeof state!=='undefined' && state?.history?.length===0 && $('workTools')`);
 await js(`openCoach('draft')`);await ask('What is the quote total?', '2,450.00');
 await click('#selected [data-work=quote]');await setField('price0','25.17');await setField('qty0','3');await click('#dismissWork');
 await wait(`!$('task').open&&!$('panel').hidden&&$('chat').lastElementChild.innerText.includes('Records changed')&&!$('chat').lastElementChild.querySelector('[data-work=quote]')`);
 await ask('What is the quote total?', '875.51');await click('#close');
 console.log('PASS: retained edit invalidates an open transcript without nested chat');
 console.log('PASS: action desk, missed/reached calls, quote, email preview, calendar, payroll, staff, huddle, reset');
 // Incoming work is independent of read receipts, and can be completed from any surface.
 await nav(pagePath);await nav(demo+'#briefing');await wait(`document.querySelector('#guide h2')`);
 assert(await js(`$('guide').innerText.includes('Cody')`),'Missing inbox priority in guided briefing');
 await click('#inboxRound');await wait(`$('task').innerText.includes('Lorna Abernathy')&&$('task').innerText.includes('Marcus Oduya')`);
 assert(await js(`(()=>{
   const ids=[...$('task').querySelectorAll('[data-thread]')].map(b=>b.dataset.thread);
   const open=state.inbox.filter(m=>m.open);
   return ids.length===open.length&&open.every(m=>ids.includes(m.id))&&ids[0]===open[0].id;
 })()`),'Review must link every open message once, priority first');
 await choose('roundScope','Accounting');
 assert(await js(`$('task').querySelectorAll('[data-thread]').length===1&&$('task').innerText.includes('Marcus Oduya')`));
 await click('#dismissWork');
 const rowFor=async sender=>await js(`state.inbox.find(m=>m.sender===${JSON.stringify(sender)})`);
 const launchThread=async sender=>{const m=await rowFor(sender);await click(`#queue [data-thread="${m.id}"]`);await wait(`$('task').open`)};
 const confirmSource=async()=>{await click('#previewSource');await click('#applySource');await wait(`$('sourceReceipt')!==null`);await click('#sourceDone')};
 await click('#guide [data-thread]');await click('#act-callBack');await setField('sourceNote','Tried the driver');await confirmSource();
 assert.equal((await rowFor('Cody')).status,'Action required');await click('#finishReview');
 const followUp='What did she ask for?';
 const followUpAnswer=async(q=followUp)=>{
   await ask(q,q);
   return js(`$('chat').lastElementChild.querySelector('p').textContent`);
 };
 await click('#launcher');
 const urgentEmails=await followUpAnswer('Show urgent emails');
 assert.match(urgentEmails,/\(6\)/);assert(!urgentEmails.includes('Cody'));
 assert(await js(`(()=>{const ids=[...$('chat').lastElementChild.querySelectorAll('[data-thread]')].map(b=>b.dataset.thread);
   return ids.length===6&&ids.every(id=>triage.find(id).type==='Email')})()`));
 assert.match(await followUpAnswer('Which urgent messages are still open?'),/\(14\)/);
 const pair=await followUpAnswer('Show me Cody and Lorna Abernathy');
 await ask('Who is Lorna Abernathy?', 'fence quote');
 const urgency=await followUpAnswer('Is her message urgent?');
 assert.deepEqual({both:pair.includes('Cody')&&pair.includes('Lorna Abernathy'),
   scoped:urgency.includes('Lorna Abernathy')&&/low/i.test(urgency)&&!urgency.includes('Cody')},
   {both:true,scoped:true},'Sender selection and contextual urgency');
 for(const ref of ['it','this','that'])assert.match(await followUpAnswer(`Is ${ref} urgent?`),/Urgency: Low/);
 assert.match(await followUpAnswer(),/Lorna Abernathy/);
 await click('#topics [aria-pressed=false]');
 const switched=await followUpAnswer();
 await ask('Who is Lorna Abernathy?', 'fence quote');await click('#chat .answer:last-child [data-thread]');
 await click('#act-quoteMail');await setField('sourceAmount','-1');assert(await js(`$('previewSource').disabled`));
 await setField('sourceAmount','890.35');await setField('sourceNote','<b>Fence repairs</b> · materials and labour');
 await click('#chatHere');await ask('Who is Marcus Oduya?', 'Jacklin Road');
 await ask(followUp,'fence quote');const threadFocus=await js('selected');await click('#close');
 await click('#previewSource');assert(await js(`$('task').innerText.includes('890.35')&&!$('task').querySelector('b')`));
 await click('#editSource');assert(await js(`$('sourceAmount').value==='890.35'`));await confirmSource();
 assert.equal((await rowFor('Lorna Abernathy')).status,'Awaiting response');assert(await js(`$('bankClose').innerText.includes('31,500')`));
 await click('#launcher');assert.equal(await js('selected'),threadFocus);
 assert(await js(`$('chat').lastElementChild.innerText.includes('Records changed')`));
 const stale=await followUpAnswer();await click('#close');
 assert.deepEqual({switched:switched.includes('Lorna Abernathy'),stale:stale.includes('Lorna Abernathy')},
   {switched:false,stale:false},'Pronoun reused an out-of-context inbox message');
 console.log('PASS: inbox pronouns respect current thread, focus and record freshness');
 await click('#accounts [data-thread]');await click('#act-respond');await setField('sourceNote','Please confirm the new billing address.');await confirmSource();
 assert.equal((await rowFor('Marcus Oduya')).status,'Awaiting response');
 await launchThread('Marcus Oduya');await click('#act-remember');await setField('sourceNote','Sample invoice needs a unit number.');await confirmSource();
 assert(await js(`$('knowledge').textContent.includes('Sample invoice needs a unit number.')`));
 await launchThread('Marcus Oduya');await click('#act-resolve');await setField('sourceNote','Checked and corrected the sample billing record.');await confirmSource();
 assert.equal((await rowFor('Marcus Oduya')).status,'Resolved');assert(!await js(`$('accounts').querySelector('[data-thread]')!==null`));
 await launchThread('Cody');await click('#act-assign');await setField('sourceNote','Check safety and return the call.');await confirmSource();
 assert.equal((await rowFor('Cody')).owner,'Jordan');
 await launchThread('Trevor Pike');await click('#linkSchedule');await click('#refreshDay');await wait(`$('holdTime')`);
 assert(await js(`$('holdName').value.includes('Trevor Pike')`));await click('#addHold');await wait(`$('doneWork')`);await click('#doneWork');
 assert.equal((await rowFor('Trevor Pike')).status,'Scheduled');assert(await js(`$('agendaList').innerText.includes('Trevor Pike')`));
 await click('#evening');await click('#confirm');await wait(`$('dayReview').innerText.includes('Inbox outcomes')`);
 assert(await js(`$('dayReview').innerText.includes('Marcus Oduya')`));
 await click('#morning');await click('#confirm');await wait(`state.clock.now>1440`);
 assert.equal((await rowFor('Cody')).owner,'Jordan');assert.equal((await rowFor('Trevor Pike')).status,'Action required');
 await click('#resetDemo');await click('#confirmReset');await wait(`typeof state!=='undefined'&&state?.inbox?.length===44&&!state.history.length`);
 assert(await js(`$('knowledge').textContent.indexOf('Sample invoice needs')===-1`));
 console.log('PASS: inbox to Coach, briefing, safety callback, quote, billing, knowledge, handoff, scheduled follow-up, day review and reset');

 await launchThread('Marcus Oduya');await click('#act-remember');await setField('sourceNote','Check the unit number.');await confirmSource();
 await launchThread('Marcus Oduya');await click('#act-remember');
 assert.equal(await js(`$('sourceNote').value`),'Check the unit number.');
 await click('#task [data-thread]');await click('#act-forget');await confirmSource();
 await launchThread('Marcus Oduya');await click('#act-remember');
 assert.equal(await js(`$('sourceNote').value`),'','Forgotten note reappeared in the editor');await click('#dismissWork');
 console.log('PASS: forgetting a note clears the reopened editor');

 for(const w of [320,390,768,1024,1440]){
   await size(w);await nav(pagePath);await click('.ac-lead .ac-action');
   await wait(`location.hash==='#briefing'&&!!document.querySelector('#guide .promptBox')`);
   await js(`$('guide').scrollIntoView({block:'start'})`);await fit();await snap('actions-'+w);
   assert(await js(`$('workTools').getBoundingClientRect().top<innerHeight-80`));
   await click('#inboxRound');await fitsTask();await snap('review-'+w);
   await click('#task [data-thread="msg-43"]');await fitsTask();
   assert(await js(`$('taskName').innerText.includes('Lorna Abernathy')&&$('act-quoteMail')!==null`));
   await click('#dismissWork');assert(await js(`briefing.step===0&&!state.history.length`));
   await click('#guide [data-thread]');await fitsTask();await click('#act-respond');await fitsTask();
   assert(await js(`$('sourceNote').value.includes('safe')`));await snap('safety-'+w);
   await click('#dismissWork');await click('#guide [data-thread]');await fitsTask();await snap('thread-'+w);await click('#dismissWork');
   await click('#launcher');assert(await js(`Math.abs($('chatTop').offsetHeight/$('panel').clientHeight-.25)<.01`));
   await click('#expandChat');assert(await js(`$('chatTop').offsetHeight>$('panel').clientHeight*.9`));await click('#expandChat');
   await ask('Build a quote','review');await click('#chat .answer:last-child [data-work=quote]');await fitsTask();
   assert(await js(`$('attach').getBoundingClientRect().bottom<Math.min(innerHeight,$('task').getBoundingClientRect().bottom)`));await snap('editor-'+w);
   await click('#chatHere');await ask('What should I do first?', 'Fence');await fit();await snap('chat-'+w);
   assert(await js(`$('panel').scrollWidth<=$('panel').clientWidth&&$('talkLayer').open`));await click('#close');await click('#dismissWork');
   await click('#guide [data-op=take]');await click('#chatReview');await ask('What changed?', 'No recorded changes');await click('#close');await click('#cancel');
   await click('#launcher');assert(await js(`$('chat').textContent.includes('Build a quote')`));await click('#close');
   await click('#resetDemo');await click('#confirmReset');await wait(`location.hash===''&&document.querySelector('#workTools')`);
 }
 console.log('PASS: Coach inside tasks and confirmations, cross-topic history, five-width actions and quote editor');
 console.log('PASS: public dialogue, delegation, checkpoint, recap, F-17, evening, revision, repeated miss, backlog, dashboard, reset, duplicate alerts, cash, dispatch, reservation without invite, focus, deep links');
 }
 assert.deepEqual(errors,[]);
} finally {ws?.close();browser.kill();srv.kill()}
