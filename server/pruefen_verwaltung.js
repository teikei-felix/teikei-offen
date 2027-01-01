// Spielt die Ansicht für Admins im Browser durch, mit eigenem Übungsserver und erfundenen Menschen: node pruefen_verwaltung.js [Bilderordner]
const {chromium,devices}=require('playwright'),{spawn,execFileSync}=require('child_process'),fs=require('fs'),os=require('os'),path=require('path');
const AUS=process.argv[2]||os.tmpdir(),PORT='18080',U='http://127.0.0.1:'+PORT,K=path.join(__dirname,'kern.py');let rot=0;const ok=(b,t)=>{console.log(b?'✅':'❌',t);if(!b)rot++};
const ordner=fs.mkdtempSync(path.join(os.tmpdir(),'tk-')),env={...process.env,TEIKEI_ORDNER:ordner,TEIKEI_PORT:PORT,TEIKEI_ADRESSE:U},py=(...a)=>execFileSync('python3',['-B',K,...a],{env}).toString().trim();
const ruf=async(m,w,d,s)=>(await fetch(U+'/api/'+w,{method:m,headers:s?{Authorization:'Bearer '+s}:{},body:typeof d==='string'?d:d&&JSON.stringify(d)})).json();
(async()=>{const s=spawn('python3',['-B',K,'dienst'],{env,stdio:'inherit'});let b;try{
for(let i=0;i<50;i++){try{await fetch(U+'/stand');break}catch(e){await new Promise(r=>setTimeout(r,100))}}
const code=m=>py('code',m),mit=(await ruf('POST','anmelden',{mail:'anna@beispiel.test',code:code('anna@beispiel.test'),einladung:py('einladen'),name:'Anna <b>Beispiel</b>'})).schluessel;
const seite=async(n,t)=>{await ruf('PUT','seiten/'+n,`<!doctype html><html><head><title>${t}</title></head><body style="font:30px sans-serif"><h1>${t}</h1><script>try{parent.document.title='BOESE'}catch(e){document.body.append('eingesperrt')}</script></body></html>`,mit);await ruf('POST',`seiten/${n}/einreichen`,{},mit)};
await seite('hof-eins','Hof Eins');await seite('hof-zwei','Hof Zwei');
b=await chromium.launch({args:['--no-proxy-server']});const {defaultBrowserType,...ip}=devices['iPhone 13'],c=await b.newContext({...ip,locale:'de-CH'}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));p.on('console',m=>m.type()==='error'&&!/401|409|ERR_/.test(m.text())&&err.push(m.text()));
await p.goto(py('einladen','--admin'));ok(!p.url().includes('#'),'Einladung verschwindet aus der Adresse');
await p.fill('#mail','ada@beispiel.test');await p.fill('#name','Ada');await p.screenshot({path:AUS+'/v1-anmelden.png'});await p.tap('#los');await p.waitForSelector('#code:visible');
await p.fill('#code','12');await p.tap('#los');await p.waitForFunction(()=>/stimmt nicht/.test(sagt.textContent));ok(true,'falscher Code: klare Meldung');
await p.fill('#code',code('ada@beispiel.test'));await p.tap('#los');await p.waitForSelector('#liste .karte');ok(await p.textContent('#n')==='2','zwei Seiten warten');ok((await p.textContent('#liste')).includes('Anna <b>Beispiel</b>'),'fremder Name bleibt Text');
await p.evaluate(()=>document.fonts.ready);ok(await p.evaluate(()=>document.fonts.check('17px Geologica')&&[...document.fonts].every(f=>f.status==='loaded')),'Schrift geladen');
await p.screenshot({path:AUS+'/v2-liste.png',fullPage:true});ok(await p.locator('button.gelb:visible').count()===1,'ein gelber Knopf');
ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('button')].filter(e=>e.offsetParent).every(e=>e.offsetHeight>=44)),'nichts ragt hinaus, Tippflächen gross genug');
await p.tap('#liste button');const f=p.frameLocator('#schau iframe');await f.getByText('eingesperrt').waitFor();ok(await p.title()==='Seiten freigeben','fremde Seite kommt nicht heraus');await p.screenshot({path:AUS+'/v3-anschauen.png'});ok((await p.locator('.leiste').boundingBox()).height<90,'Leiste bleibt eine Zeile');
await p.tap('#ja');await p.waitForFunction(()=>n.textContent==='1');ok((await fetch(U+'/s/hof-eins')).status===200,'freigegeben und öffentlich');
await p.tap('#liste button');await f.getByText('eingesperrt').waitFor();await seite('hof-zwei','Untergeschoben');await p.tap('#ja');await p.waitForFunction(()=>/inzwischen geändert/.test(sagt.textContent));ok((await fetch(U+'/s/hof-zwei')).status===404,'geänderte Seite geht nicht durch');
await p.reload();await p.waitForSelector('#liste .karte');ok(true,'nach dem Neuladen noch angemeldet');
const r=await b.newContext({viewport:{width:1280,height:800},colorScheme:'dark'}),q=await r.newPage();await q.addInitScript(w=>sessionStorage.setItem('wort',w),await p.evaluate(()=>sessionStorage.getItem('wort')));await q.goto(U+'/verwaltung');await q.waitForSelector('#liste .karte');await q.screenshot({path:AUS+'/v4-rechner-dunkel.png'});
await q.click('#lade');await q.waitForSelector('#wort:visible');ok((await q.textContent('#wort')).length>20,'Einladung erzeugt');
await q.click('#liste button');await q.click('#nein');await q.waitForFunction(()=>n.textContent==='0');ok((await ruf('GET','nachrichten',undefined,mit)).nachrichten[0].art==='seite-zurueckgegeben','zurückgegeben, Mensch erfährt es');
await q.goto('about:blank');await q.goto(U+'/verwaltung');await q.evaluate(w=>sessionStorage.setItem('wort',w),mit);await r.close();
const t=await b.newPage();await t.goto(U+'/verwaltung');await t.evaluate(w=>sessionStorage.setItem('wort',w),mit);await t.reload();await t.waitForFunction(()=>/nur Admins/.test(sagt.textContent));ok(!(await t.isVisible('#laden')),'Mitglied kommt nicht hinein');
await p.tap('#ab');await p.waitForSelector('#mail:visible');ok(!(await p.evaluate(()=>sessionStorage.getItem('wort'))),'abgemeldet');
s.kill();await new Promise(x=>s.on('exit',x));await p.fill('#mail','ada@beispiel.test');await p.tap('#los');await p.waitForFunction(()=>/antwortet nicht/.test(sagt.textContent));ok(true,'Ausfall wird ehrlich gesagt');ok(!err.length,'keine Skriptfehler '+err.slice(0,2));
}catch(e){ok(false,String(e).slice(0,500))}finally{s.kill();if(b)await b.close();fs.rmSync(ordner,{recursive:true,force:true})}console.log(rot?rot+' rot':'alles grün');process.exit(rot?1:0)})();
