// ---------- 空気の重さ用の図 ----------
const HG='#c9ccd4';
function tubeAt(cx,baseY,hpx,lt,{fill=1,label=null,empty=true,scale=1}={}){ // 皿と管。hpx=水銀柱の高さ(px)
  const tw=54*scale,th=1.18*hpx/0.76*0.76+120*scale; // 管の長さ
  const top=baseY-th;
  x.save();x.fillStyle='rgba(120,90,50,.25)';x.strokeStyle='#5b4220';x.lineWidth=4;
  x.beginPath();x.ellipse(cx,baseY+30*scale,150*scale,38*scale,0,0,7);x.fill();x.stroke();
  const g=x.createLinearGradient(cx-150*scale,0,cx+150*scale,0);g.addColorStop(0,'#8d929c');g.addColorStop(.5,'#eef0f4');g.addColorStop(1,'#8d929c');
  x.fillStyle=g;x.beginPath();x.ellipse(cx,baseY+30*scale,130*scale,28*scale,0,0,7);x.fill();
  const hg=x.createLinearGradient(cx-tw/2,0,cx+tw/2,0);hg.addColorStop(0,'#7e838c');hg.addColorStop(.5,'#f4f5f8');hg.addColorStop(1,'#7e838c');
  const mh=hpx+(1-fill)*(th-hpx-20*scale);x.fillStyle=hg;x.fillRect(cx-tw/2+5,baseY+20*scale-mh,tw-10,mh);
  x.strokeStyle='rgba(60,50,30,.9)';x.lineWidth=5;x.beginPath();x.moveTo(cx-tw/2,baseY+40*scale);x.lineTo(cx-tw/2,top+tw/2);x.arc(cx,top+tw/2,tw/2,Math.PI,0);x.lineTo(cx+tw/2,baseY+40*scale);x.stroke();
  x.restore();
  if(empty&&fill<.05){text('空っぽ',cx+tw/2+80,top+60*scale+ (baseY+20*scale-hpx-top)/2-40,40*scale,{fill:'#b8231d',shadow:false});}
  return {top,hgTop:baseY+20*scale-mh};}
Object.assign(DIAG,{
 palm(p,lt){parchment(p);const cx=540,cy=1350;
   x.save();x.fillStyle='#e8c9a0';x.strokeStyle='#8a6a45';x.lineWidth=5;x.beginPath();x.ellipse(cx,cy,230,130,0,0,7);x.fill();x.stroke();
   [[-170,-60],[-90,-110],[0,-125],[90,-110]].forEach(([dx,dy])=>{x.beginPath();x.ellipse(cx+dx,cy+dy-60,38,95,0,0,7);x.fill();x.stroke();});
   x.beginPath();x.ellipse(cx+250,cy+20,90,40,-.5,0,7);x.fill();x.stroke();x.restore();
   const u=eo(cl(lt/1.0));x.save();x.strokeStyle='rgba(60,100,170,.8)';x.fillStyle='rgba(60,100,170,.8)';x.lineWidth=6;
   for(let i=-3;i<=3;i++){const X=cx+i*70,y0=560,y1=lerp(560,1150,u);x.beginPath();x.moveTo(X,y0);x.lineTo(X,y1);x.stroke();x.beginPath();x.moveTo(X-16,y1-20);x.lineTo(X+16,y1-20);x.lineTo(X,y1+6);x.fill();}
   x.restore();text('空気が押している',cx,500,46,{fill:'#1d3f7a',shadow:false,alpha:u});},
 tube(p,lt,bi,blt){parchment(p);const base=1500,hpx=760;const f=bi===0?1:1-eo(cl(blt/.9));tubeAt(540,base,hpx,lt,{fill:f});
   if(bi>=1&&f<.05){const a=eo(cl((blt-.9)/.4));x.save();x.globalAlpha=a;x.strokeStyle='#b8231d';x.lineWidth=4;x.beginPath();x.moveTo(330,base+20);x.lineTo(330,base+20-hpx);x.stroke();[base+20,base+20-hpx].forEach(y=>{x.beginPath();x.moveTo(305,y);x.lineTo(355,y);x.stroke();});x.restore();
     text('約76cm',220,base+20-hpx/2,52,{fill:'#b8231d',shadow:false,alpha:a});}},
 push(p,lt,bi,blt){parchment(p);const base=1500,hpx=760;tubeAt(540,base,hpx,lt,{fill:0,empty:false});
   const u=(lt*.8)%1;x.save();x.fillStyle='rgba(60,100,170,.85)';x.strokeStyle='rgba(60,100,170,.85)';x.lineWidth=6;
   [-230,-150,150,230].forEach(dx=>{const X=540+dx,y1=base-30,y0=y1-260;const yy=lerp(y0,y1,u);x.beginPath();x.moveTo(X,y0);x.lineTo(X,yy);x.stroke();x.beginPath();x.moveTo(X-16,yy-18);x.lineTo(X+16,yy-18);x.lineTo(X,yy+8);x.fill();});x.restore();
   text('空気の重さ',540+260,base-330,44,{fill:'#1d3f7a',shadow:false});
   text('＝ 水銀 76cm の重さ',540,base+150,46,{fill:'#5b3a0a',shadow:false,alpha:eo(cl((lt-.6)/.4))});},
 airsea(p,lt){space(lt);const C={x:540,y:2300},R=1500;
   for(let k=5;k>=0;k--){x.save();x.fillStyle=`rgba(120,170,255,${.05+.05*(5-k)})`;x.beginPath();x.arc(C.x,C.y,R+k*60,0,7);x.fill();x.restore();}
   earthDot(C.x,C.y,R);text('空気の層',540,C.y-R-200,48,{fill:'#cfe3ff'});
   const u=eo(cl(lt/.8));x.save();x.fillStyle='#ffe9b0';x.beginPath();x.arc(540,C.y-R-14,14,0,7);x.fill();x.restore();text('わたしたち',540,C.y-R+60,40,{fill:'#ffe9b0',alpha:u});},
 mountain(p,lt,bi,blt){parchment(p);
   x.save();x.fillStyle='#8a7a5a';x.beginPath();x.moveTo(60,1650);x.lineTo(560,700);x.lineTo(1020,1650);x.fill();x.fillStyle='#a9997a';x.beginPath();x.moveTo(560,700);x.lineTo(700,960);x.lineTo(560,920);x.lineTo(470,880);x.fill();x.restore();
   text('ピュイ・ド・ドーム山',560,620,46,{fill:'#5b3a0a',shadow:false});
   const lo={x:220,y:1560},hi={x:560,y:690};
   const s=.36;tubeAt(lo.x,lo.y-30,710*s,lt,{fill:0,empty:false,scale:s*1.6});text('ふもと',lo.x,lo.y+80,40,{fill:'#2b1d0b',shadow:false});
   if(bi>=1){const a=eo(cl((bi===1?blt:9)/.5));x.save();x.globalAlpha=a;x.setLineDash([12,10]);x.strokeStyle='#b8231d';x.lineWidth=5;x.beginPath();x.moveTo(lo.x+60,lo.y-60);x.quadraticCurveTo(300,900,hi.x-30,hi.y+150);x.stroke();x.restore();
     x.save();x.globalAlpha=a;tubeAt(820,1100,627*s,lt,{fill:0,empty:false,scale:s*1.6});x.restore();text('山の上',820,1190,40,{fill:'#2b1d0b',shadow:false,alpha:a});}
   if(bi>=2){const a=eo(cl(blt/.4));text('水銀が 約8cm 低い',W/2,1760,56,{fill:'#b8231d',shadow:false,alpha:a});}},
 water10(p,lt){parchment(p);const base=1650,S=0.11;
   const wh=10.3*100*S*10/1.0;// 10.3m → px（縮尺）
   const hh=76*S*10;const u=eo(cl(lt/1.2));
   x.save();x.fillStyle='rgba(70,130,210,.75)';x.fillRect(640,base-wh*u,90,wh*u);x.strokeStyle='#2b1d0b';x.lineWidth=4;x.strokeRect(640,base-wh-10,90,wh+10);
   const hg=x.createLinearGradient(330,0,420,0);hg.addColorStop(0,'#7e838c');hg.addColorStop(.5,'#f4f5f8');hg.addColorStop(1,'#7e838c');x.fillStyle=hg;x.fillRect(330,base-hh*u,90,hh*u);x.strokeRect(330,base-hh-10,90,hh+10);x.restore();
   text('水銀',375,base+60,42,{fill:'#2b1d0b',shadow:false});text('76cm',375,base-hh-50,44,{fill:'#5b3a0a',shadow:false,alpha:u});
   text('水',685,base+60,42,{fill:'#2b1d0b',shadow:false});text('約10m',830,base-wh+20,48,{fill:'#1d3f7a',shadow:false,alpha:u});},
 kg1(p,lt){parchment(p);const u=back(cl(lt/.5));
   x.save();x.translate(540,1150);x.scale(u,u);x.fillStyle='#d8cdb3';x.strokeStyle='#5b4220';x.lineWidth=6;x.fillRect(-150,-150,300,300);x.strokeRect(-150,-150,300,300);x.restore();
   text('1cm²',540,1150,90,{fill:'#5b3a0a',shadow:false,alpha:cl(lt/.4)});
   x.save();x.fillStyle='rgba(60,100,170,.85)';for(let i=-1;i<=1;i++){const X=540+i*90,yy=700+((lt*300)%200);x.fillRect(X-5,700,10,yy-700);x.beginPath();x.moveTo(X-18,yy);x.lineTo(X+18,yy);x.lineTo(X,yy+26);x.fill();}x.restore();},
});
