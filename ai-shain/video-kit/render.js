const { chromium } = require('playwright');
const fs=require('fs'),path=require('path');const dir=__dirname,mode=process.argv[2]||'preview';
const story=JSON.parse(fs.readFileSync(path.join(dir,'story.json'),'utf8')),timing=JSON.parse(fs.readFileSync(path.join(dir,'timing.json'),'utf8'));
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
 p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>console.log('page:',m.text()));
 await p.goto('file://'+path.join(dir,'anim.html'));await p.evaluate(()=>document.fonts.load('700 40px "Noto Serif CJK JP"'));
 const nsh=await p.evaluate(([s,t])=>window.setup(s,t),[story,timing]);console.log('shots',nsh,'total',timing.total);
 if(mode==='preview'){fs.mkdirSync(path.join(dir,'prev'),{recursive:true});
   for(let i=0;i<timing.beats.length;i++){const bt=timing.beats[i];await p.evaluate(T=>window.render(T),bt.start+bt.dur*.7);
     await p.evaluate(()=>{const c=document.querySelector('canvas'),g=c.getContext('2d');g.save();g.fillStyle='rgba(255,0,0,.28)';g.fillRect(0,0,1080,150);g.fillRect(0,1540,1080,380);g.fillRect(940,700,140,840);g.restore();});
     await p.screenshot({path:path.join(dir,'prev',`b${String(i).padStart(2,'0')}.jpg`),type:'jpeg',quality:70});}
   await p.evaluate(T=>window.render(T),timing.total-1.2);await p.screenshot({path:path.join(dir,'prev','zz.jpg'),type:'jpeg',quality:70});}
 else{const fps=24;fs.rmSync(path.join(dir,'frames'),{recursive:true,force:true});fs.mkdirSync(path.join(dir,'frames'));const n=Math.ceil(timing.total*fps);
   for(let f=0;f<n;f++){await p.evaluate(T=>window.render(T),f/fps);await p.screenshot({path:path.join(dir,'frames',String(f).padStart(5,'0')+'.jpg'),type:'jpeg',quality:90});
     if(f%480==0)console.log('frame',f,'/',n);}console.log('frames',n);}
 await b.close();})();
