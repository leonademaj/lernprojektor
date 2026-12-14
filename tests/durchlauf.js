const {chromium}=require('playwright');
// Voraussetzung: python3 tests/pi_attrappe.py läuft. Aufruf: node tests/durchlauf.js [runden]
// "runden" überspringt die Kartenprüfung. Bildschirmfotos: Ordner aus BILDER (sonst keine).
const S=process.env.BILDER, P='http://127.0.0.1:8765';
const ctl=u=>fetch('http://127.0.0.1:8799/'+u);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let fails=0; const ok=(c,t)=>{console.log((c?'OK   ':'FEHL ')+t); if(!c)fails++};
(async()=>{
 const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
 const p=await b.newPage({viewport:{width:1280,height:720}});
 const errs=[]; p.on('pageerror',e=>errs.push(e.message)); p.on('console',m=>{if(m.type()==='error')errs.push(m.text()+' '+p.url())});
 p.on('response',r=>{if(r.status()>=400)errs.push(r.status()+' '+r.url())});
 if(!S)p.screenshot=async()=>{};
 p.on('dialog',d=>d.accept());
 await p.addInitScript(()=>{const o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){localStorage.letzteLautstaerke=this.volume;if(localStorage.schnell)this.playbackRate=16;const l=JSON.parse(localStorage.log||'[]');l.push([location.pathname,this.src.split('/').pop(),document.body.classList.contains('erzaehlt')]);localStorage.log=JSON.stringify(l);return o.call(this)}});
 const press=async n=>{await ctl('button/'+n);await sleep(700)};
 const bis=async(f,ms=60000)=>{const t=Date.now();while(Date.now()-t<ms){const w=await p.evaluate(f).catch(()=>null);if(w)return w;await sleep(300)}return null};
 const api=u=>fetch(P+u).then(a=>a.json());
 const nummer=()=>document.querySelector('#question-number, #ort')?.textContent.match(/Aufgabe (\d+)/)?.[1];
 // Aufgabe offen: Antwortfelder sichtbar, alle frei, Dienst hört zu
 const offen=async()=>{for(let i=0;i<200;i++){if((await api('/api/status')).hoert)return true;if(await p.$('#continue:visible, #fino-weiter:visible'))await press(4);await sleep(300)}return false};
 const loesung=()=>p.evaluate(()=>{const k=[...document.querySelectorAll('.muster-karte, .teller:not(.teller-frage)')].map(e=>+e.textContent);if(k.length)return 2*k[2]-k[1];const m=(document.querySelector('#fino-rechnung:not([hidden])')||document.querySelector('#equation')).textContent.match(/(\d+)\D*?([+−×])\s*(\d+)/);return m[2]=='+'?+m[1]+ +m[3]:m[2]=='×'?m[1]*m[3]:m[1]-m[3]});
 const wort=n=>{const e='null eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn sechzehn siebzehn achtzehn neunzehn'.split(' '),z='zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig'.split(' ');return n===100?'hundert':n<20?e[n]:n%10===0?z[n/10-2]:(n%10===1?'ein':e[n%10])+'und'+z[Math.floor(n/10)-2]};
 const sage=async w=>{await ctl('sage/'+encodeURIComponent(w));await sleep(1200)};

 const zuHoch=new Set(), geprueft=new Set();
 async function passt(name,art='frage'){
  await sleep(600);
  for(const [w,h] of [[1024,768],[1920,1080],[1280,720]]){
   await p.setViewportSize({width:w,height:h});await sleep(150);
   const mehr=await p.evaluate(()=>{const e=document.querySelector('#fino-auswahl')?.closest('#panel')||document.querySelector('#answer-choices').closest('.hero-copy');return e.scrollHeight-e.clientHeight});
   if(mehr>1)zuHoch.add(`${name} ${art} ${w}x${h} (+${mehr}px)`);
   if(S&&!geprueft.has(name+art+w)){geprueft.add(name+art+w);await p.screenshot({path:`${S}/${name}-${art}-${w}.png`})}
  }
 }

 async function zusatz(){
  await p.goto(P+'/erwachsene.html');await sleep(1200);
  const zeilen=await p.$$eval('#runden tr',r=>r.map(z=>[...z.cells].map(c=>c.textContent)));
  const fertig=n=>zeilen.find(z=>z[1]===n&&z[9]==='geschafft');
  ok(['Mika','Fino','Nora'].every(fertig),'Erwachsenenseite: drei geschaffte Runden');
  ok(fertig('Mika')[2]==='6'&&fertig('Fino')[2]==='10'&&Number(fertig('Mika')[4])>=2&&Number(fertig('Mika')[5])>=1,'Erwachsenenseite: Zählwerte passen '+fertig('Mika').slice(2,9).join('/'));
  ok((await p.textContent('#geraet')).includes('Stand'+'testbau'),'Erwachsenenseite: Gerätewerte');
  await p.screenshot({path:`${S}/erwachsene.png`,fullPage:true});
  // Lernkarte auf der Erwachsenenseite zuordnen
  await ctl('card/CCCCCCCC');await sleep(2600);
  ok((await p.textContent('#karte')).includes('noch nicht zugeordnet'),'Karte: neue Karte wird angezeigt');
  await p.click('#zuordnen [data-modul="muster"]');await sleep(800);
  ok((await p.textContent('#karte')).includes('startet Nora'),'Karte: auf der Erwachsenenseite zugeordnet');
  await p.screenshot({path:`${S}/erwachsene-karte.png`,fullPage:true});
  await ctl('card/');await sleep(500);await p.goto(P+'/');await sleep(900);await ctl('card/CCCCCCCC');await sleep(1800);
  ok(path()==='/muster/','Karte: neu zugeordnete Karte startet Nora');
  await ctl('card/');await sleep(500);
  await p.goto(P+'/erwachsene.html');await sleep(1000);await ctl('card/CCCCCCCC');await sleep(2600);
  await p.click('#zuordnen [data-modul=""]');await sleep(800);
  ok((await p.textContent('#karte')).includes('noch nicht zugeordnet'),'Karte: Zuordnung entfernt');
  await ctl('card/');
  // Lautstärke gilt für die Ansagen
  await p.fill('#laut','40');await p.dispatchEvent('#laut','change');await sleep(600);
  await p.goto(P+'/mika/?start=1');
  ok((await api('/api/status')).lautstaerke===40&&await bis(()=>Number(localStorage.letzteLautstaerke)===0.4,15000),'Lautstärke 40 % kommt bei den Ansagen an');
  await menu();
  await p.goto(P+'/erwachsene.html');await sleep(1000);
  await p.fill('#laut','100');await p.dispatchEvent('#laut','change');
  await p.click('#loeschen');await sleep(800);
  ok((await p.$$('#runden tr')).length===0&&(await api('/api/protokoll')).length===0,'Protokoll löschen');

  ok(zuHoch.size===0,'Aufgabenspalte passt bei 1024x768, 1280x720, 1920x1080 '+[...zuHoch].join(', '));
  await ctl('einstellung/eingabe/mikro');await ctl('einstellung/sprechen/dauer');
  for(const [n,ziel,name,ruf] of [[1,'/mika/','mika','mika'],[3,'/fino/','fino','blau'],[4,'/muster/','nora','nora']]){
   await p.goto(P+'/');await sleep(1500);
   ok((await api('/api/status')).hoert,name+': Startbildschirm hört zu');
   await sage('banane');ok(path()==='/',name+': Unklares startet nichts');
   await sage(ruf);await sleep(800);
   ok(path()===ziel,name+`: "${ruf}" startet das Abenteuer`);
   ok(await offen(),name+': Dienst hört bei offener Aufgabe zu');
   ok(await p.$('#hoert:visible')!==null,name+': Zeichen "Ich höre zu"');
   const vor=await p.evaluate(nummer);
   await sage('banane');await sage('wiederholen');
   ok(await p.evaluate(nummer)===vor&&await offen(),name+': Unklares lässt die Aufgabe offen, "wiederholen" liest neu vor');
   const zahl=await loesung();await ctl('sage/'+encodeURIComponent(wort(zahl)));
   ok(await bis(()=>document.querySelector('#hoert')?.textContent.startsWith('✓ Verstanden'),4000),name+': zeigt das Verstandene an');
   await sleep(600);let weiter=false;for(let i=0;i<150&&!weiter;i++){if(await p.$('#continue:visible, #fino-weiter:visible'))await press(4);weiter=Number(await p.evaluate(nummer))===2;await sleep(300)}
   ok(weiter,name+': gesprochene richtige Zahl wird gewertet');
   const eintraege=await api('/api/protokoll');
   ok(eintraege.some(e=>e.eingabe==='sprache'&&e.richtig&&e.modul===(name==='nora'?'muster':name)),name+': Protokoll vermerkt Sprache');
   await offen();await press(5);await sleep(600);
   ok(!(await api('/api/status')).hoert,name+': im Spielmenü hört der Dienst nicht');
   await press(5);await offen();
   await ctl('sage/'+encodeURIComponent('hauptmenü'));await sleep(1500);
   ok(path()==='/',name+': "hauptmenü" führt zum Start');
   await press(n);await sleep(2500);
   const knopf=await p.evaluate(()=>document.querySelector('#start, #los')&&[...document.querySelectorAll('#start, #los, #von-vorn')].filter(e=>e.tagName==='BUTTON'&&e.getClientRects().length).map(e=>e.textContent.trim()).join(' | '));
   ok(/Weiter/.test(knopf)&&/Von vorn/.test(knopf),name+': Angebot nach Neustart: '+knopf);
   await p.screenshot({path:`${S}/${name}-fortsetzen.png`});
   await press(1);await offen();
   ok(await p.evaluate(nummer)==='2',name+': Grün spielt bei Aufgabe 2 weiter');
   await p.screenshot({path:`${S}/${name}-weitergespielt.png`});
   await menu();await press(n);await sleep(2500);await press(4);await offen();
   ok(await p.evaluate(nummer)==='1'&&!(await api('/api/stand'))[name==='nora'?'muster':name],name+': Gelb beginnt von vorn');
   await menu();
  }
  await ctl('einstellung/eingabe/tasten');
 }
 const path=()=>new URL(p.url()).pathname;
 const menu=async()=>{await press(5);await press(2);await press(2);await sleep(800)};
 await p.goto(P+'/');await sleep(1200);
 ok((await p.textContent('#version'))==='Stand testbau','Startbildschirm zeigt Stand');
 ok(await p.$('text=Testkarte')===null,'keine Testkarten auf dem Pi');

 // Einstellungen nur mit den Tasten: Rot öffnet, Rot ändert, Blau runter, Weiß zurück
 await sleep(2500);
 await press(2);ok(await p.$('#einstellungen:visible')!==null,'Rot öffnet die Einstellungen');
 await press(2);ok((await api('/api/status')).eingabe==='mikro','Rot in der ersten Zeile schaltet auf Mikrofon');
 await press(3);await press(2);ok((await api('/api/status')).sprechen==='dauer','Zweite Zeile: Mikrofon hört immer zu');
 await press(2);ok((await api('/api/status')).sprechen==='taste','Zweite Zeile zurück auf Sprechtaste');
 await press(3);await press(2);ok((await api('/api/status')).lautstaerke===20,'Dritte Zeile: Lautstärke');
 await press(2);await press(2);await press(2);await press(2);ok((await api('/api/status')).lautstaerke===100,'Lautstärke 100 % wieder erreicht');
 await press(5);ok(await p.$('#einstellungen:visible')===null,'Weiß schließt die Einstellungen');
 await press(2);await press(1);await press(1);await press(2);ok((await api('/api/status')).eingabe==='tasten','Grün geht nach oben, Eingabe wieder Tasten');
 await press(3);await press(3);await press(3);await press(4);await sleep(1200);
 ok(new URL(p.url()).pathname==='/test/','Einstellungen: Schnelltest startet mit den Tasten');
 await p.goto(P+'/');await sleep(800);

 // Push-to-talk: Weiß startet bei offener Aufgabe das Zuhören, richtige Antwort beendet es
 await ctl('einstellung/eingabe/mikro');await ctl('einstellung/sprechen/taste');
 await p.goto(P+'/test/?start=1');await sleep(1500);await press(1);await sleep(800);
 for(let i=0;i<20&&!(await p.$('#answer-choices:visible'));i++){await press(4);await sleep(600)}
 await sleep(3500);
 ok(!(await api('/api/status')).hoert,'Push-to-talk: ohne Druck hört der Dienst nicht zu');
 await ctl('button/5');await sleep(1500);
 const sp=await api('/api/status');
 ok(sp.hoert&&sp.ptt&&!sp.commands.some(c=>String(c[1])==='button:5'),'Push-to-talk: Weiß startet das Zuhören ohne Menü');
 await sage('zehn');await sleep(1500);
 ok(!(await api('/api/status')).hoert,'Push-to-talk: nach erkannter Antwort stoppt das Mikrofon');
 await ctl('einstellung/eingabe/tasten');
 await p.goto(P+'/');await sleep(800);
 await ctl('card/BBBBBBBB');await sleep(900);
 ok(path()==='/'&&(await p.textContent('#status')).includes('noch keinem'),'unbekannte Karte: Hinweis, Menü bleibt');
 await ctl('card/');await sleep(1200);
 ok(await p.$('#zuordnung:visible')===null,'Karte weg: Auswahl schließt');
 // Karte nur mit den Tasten zuordnen
 await ctl('card/DDDDDDDD');await sleep(900);
 ok(await p.$('#zuordnung:visible')!==null,'neue Karte: Auswahl am Gerät');
 await p.screenshot({path:`${S}/start-neue-karte.png`});
 await press(3);ok(path()==='/'&&(await p.textContent('#zuordnung')).includes('Gespeichert'),'neue Karte: Blau speichert Fino, startet noch nichts');
 await ctl('card/');await sleep(1000);await ctl('card/DDDDDDDD');await sleep(1800);
 ok(path()==='/fino/','zugeordnete Karte startet Fino');
 await p.goto(P+'/');await sleep(1500);ok(path()==='/','liegende Karte startet nach Rückkehr nicht erneut');
 await press(5);ok((await p.textContent('#zuordnung')).includes('neu zuordnen'),'Weiß: liegende Karte neu zuordnen');
 await press(2);await ctl('card/');await sleep(1000);await ctl('card/DDDDDDDD');await sleep(1200);
 ok(path()==='/'&&(await p.textContent('#zuordnung')).includes('Neue Lernkarte'),'Rot: Zuordnung entfernt');
 await press(5);await sleep(900);ok(await p.$('#zuordnung:visible')===null,'Weiß: Auswahl abgebrochen');
 await ctl('card/');await sleep(1000);
 if(process.argv[2]!=='runden') for(const [uid,ziel,name] of [['AAAAAAA1','/mika/','mika'],['AAAAAAA2','/fino/','fino'],['AAAAAAA3','/muster/','nora']]){
  await ctl('card/'+uid);await sleep(2500);
  ok(path()===ziel,name+': Karte startet das Abenteuer');
  await p.screenshot({path:`${S}/${name}-erzaehlen.png`});
  const sicht=await p.evaluate(()=>{const v=e=>e&&e.getClientRects().length>0;return {text:v(document.querySelector('#intro .hero-copy'))||v(document.querySelector('#fino-erzaehlung'))||v(document.querySelector('#untertitel')),
    laeuft:!document.querySelector('#start:not([hidden]) #los')&&(document.body.classList.contains('erzaehlt')||!!document.querySelector('#fino-ton'))}});
  ok(!sicht.text&&sicht.laeuft,name+': Erzählen startet von selbst, nur Bild');
  await ctl('card/');await sleep(500);await ctl('card/AAAAAAA2');await sleep(900);
  ok(path()===ziel,name+': Karte während des Spiels unterbricht nicht');
  await menu(); await sleep(900);
  ok(path()==='/',name+': Weiß, Rot, Rot führt ins Menü; liegende Karte startet nicht erneut');
  await ctl('card/');await sleep(600);
 }
 // komplette Runden nur mit den Tastern
 await p.evaluate(()=>localStorage.schnell=1);
 for(const [n,ziel,name] of [[1,'/mika/','mika'],[3,'/fino/','fino'],[4,'/muster/','nora']]){
  await press(n);await sleep(1200);ok(path()===ziel,name+': Taste startet');
  if(name==='fino'&&await p.$('#los:visible'))await press(1);
  let count=0,last='',review=false,gepr=false;const t0=Date.now();
  while(Date.now()-t0<300000){
   const s=await p.evaluate(()=>{const f=document.querySelector('#finish, #ende');if(f&&!f.hidden)return {fin:true};
     const c=document.querySelector('#answer-choices, #fino-auswahl');const w=document.querySelector('#continue, #fino-weiter');
     const weiter=!!(w&&w.getClientRects().length);if(!c||!c.getClientRects().length)return {weiter};
     return {weiter,q:(document.querySelector('#fino-rechnung:not([hidden])')||document.querySelector('#equation:not([hidden])'))?.textContent||'',
      k:[...document.querySelectorAll('.muster-karte, .teller:not(.teller-frage)')].map(e=>+e.textContent),
      v:[...c.querySelectorAll('button:has(strong)')].map(x=>[parseInt(x.querySelector('strong').textContent),x.disabled])}});
   if(s.fin)break;
   if(!gepr&&await p.$('body.erzaehlt #game:not([hidden])')){gepr=true;await p.screenshot({path:`${S}/${name}-uebergang.png`});await press(5);ok(await p.$('dialog[open]')!==null,name+': Menü im Übergang');await press(5);await sleep(300)}
   const key=s.v?s.q+s.k.slice(0,3):'';
   if(s.v&&key!==last&&s.v.every(x=>!x[1])) await passt(name);
   if(s.v&&key!==last&&s.v.every(x=>!x[1])){
     last=key;count++;await sleep(500);
     let sol;if(s.k.length)sol=2*s.k[2]-s.k[1];else{const m=s.q.match(/(\d+)\D*?([+−×])\s*(\d+)/);sol=m[2]=='+'?+m[1]+ +m[3]:m[2]=='×'?m[1]*m[3]:m[1]-m[3]}
     if(name==='fino'&&s.v.some(x=>x[0]===0))ok(false,'Fino bietet 0 an');
     const r=s.v.findIndex(x=>x[0]===sol)+1, w=s.v.map((x,i)=>i+1).filter(i=>i!==r);
     if(!review){review=true;await press(5);await press(1);await press(5);await press(5);await press(3);await sleep(500);ok(await p.$('dialog[open]')===null&&await p.$('#answer-choices:visible, #fino-auswahl:visible')!==null,name+': Menü, Rückblick, Wiederholen, zurück zur Aufgabe')}
     if(count<=2){await press(w[0]);await sleep(900);await passt(name,'tipp');if(count===2){const nr=()=>p.evaluate(()=>document.querySelector('#question-number, #ort').textContent);const vor=await nr();await press(w[1]);await sleep(10000);await passt(name,'weg');ok(await nr()===vor&&await p.$('#continue:visible, #fino-weiter:visible')!==null,name+': nach 2. Fehler wartet das Spiel auf Gelb');continue}}
     await press(r);
   } else if(s.weiter){await sleep(600);await press(4)}
   await sleep(400);
  }
  ok(count===(name==='fino'?10:6),`${name}: ${count} Aufgaben bis zum Finale`);
  await sleep(800);await press(1);await sleep(800);ok(path()==='/',name+': Grün im Finale führt ins Menü');
 }
 const log=JSON.parse(await p.evaluate(()=>localStorage.log));
 await zusatz();for(const d of ['/mika/','/muster/']){const x=log.filter(e=>e[0]===d&&/^ort-|-weiter/.test(e[1]));console.log(d,'Erzählton:',[...new Set(x.map(e=>e[1]+(e[2]?' Vollbild':' GETEILT')))].join(', '));ok(x.some(e=>e[1]==='ort-2.mp3'&&e[2])&&x.some(e=>e[1]==='ort-3.mp3'&&e[2]),d+' Stationen im Vollbild')}
 ok(errs.length===0,'keine Browser-/CSP-Fehler '+[...new Set(errs)].join(' | '));
 console.log('Fehlgeschlagen:',fails);await b.close();
})();
