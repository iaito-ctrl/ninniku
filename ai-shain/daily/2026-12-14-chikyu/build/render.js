const { chromium } = require('playwright');
const fs=require('fs');const path=require('path');
const dir=__dirname;const mode=process.argv[2]||'preview';
const durs=fs.readFileSync(path.join(dir,'durs.txt'),'utf8').trim().split('\n').map(Number);
const PAD=0.45, LEAD=0.3, TITLE=3.5;let t=0;
const sc=durs.map((d,i)=>{const s={start:t,dur:d+PAD+(i==0?LEAD:0)};t+=s.dur;return s;});
sc.push({start:t,dur:TITLE});t+=TITLE;
fs.writeFileSync(path.join(dir,'scenes.json'),JSON.stringify(sc));
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
 p.on('console',m=>console.log('page:',m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
 await p.goto('file://'+path.join(dir,'anim.html'));await p.evaluate(()=>document.fonts.load('700 40px "Noto Serif CJK JP"'));
 await p.evaluate(sc=>window.setup(sc),sc);
 console.log('total',t.toFixed(2));
 if(mode==='preview'){fs.mkdirSync(path.join(dir,'prev'),{recursive:true});
   for(let i=0;i<sc.length;i++){const T=sc[i].start+sc[i].dur*0.75;await p.evaluate(T=>window.render(T),T);
   await p.screenshot({path:path.join(dir,'prev',`p${String(i+1).padStart(2,'0')}.jpg`),type:'jpeg',quality:80});}}
 else{const fps=24;fs.rmSync(path.join(dir,'frames'),{recursive:true,force:true});fs.mkdirSync(path.join(dir,'frames'));const n=Math.ceil(t*fps);
   for(let f=0;f<n;f++){await p.evaluate(T=>window.render(T),f/fps);await p.screenshot({path:path.join(dir,'frames',String(f).padStart(5,'0')+'.jpg'),type:'jpeg',quality:92});
   if(f%240==0)console.log('frame',f,'/',n);}
   console.log('frames',n);}
 await b.close();})();
