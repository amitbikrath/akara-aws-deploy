import { spawn } from "node:child_process";
const CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const base=process.argv[2], W=+process.argv[3]||390;
const port=9400+Math.floor(Math.random()*400);
const ch=spawn(CHROME,["--headless=new","--disable-gpu",`--remote-debugging-port=${port}`,`--user-data-dir=${(await import("node:os")).tmpdir()}/chr-clip-${port}`,"about:blank"],{stdio:"ignore"});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let ws;
for(let i=0;i<240;i++){try{const j=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();const p=j.find(t=>t.type==="page");if(p){ws=new WebSocket(p.webSocketDebuggerUrl);break;}}catch{}await sleep(250);}
if(!ws){console.error("headless Chrome did not open in 60 s (is the machine busy?)");ch.kill();process.exit(1);}
await new Promise(r=>ws.onopen=r);let id=0;const pend=new Map();
ws.onmessage=ev=>{const m=JSON.parse(ev.data);if(m.id&&pend.has(m.id)){pend.get(m.id)(m.result);pend.delete(m.id);}};
const send=(method,params={})=>new Promise(r=>{const i=++id;pend.set(i,r);ws.send(JSON.stringify({id:i,method,params}));});
const ev=async e=>(await send("Runtime.evaluate",{expression:e,returnByValue:true,awaitPromise:true})).result.value;
await send("Page.enable");await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride",{width:W,height:844,deviceScaleFactor:2,mobile:W<800});
await send("Page.navigate",{url:base});await sleep(6000);
const probe=`(()=>{const out=[];const vw=innerWidth;const nm=e=>(e.className&&typeof e.className=='string'?'.'+e.className.trim().split(/\\s+/).join('.'):e.tagName)+' "'+(e.innerText||e.alt||'').trim().slice(0,30)+'"';
for(const im of document.querySelectorAll('img')){const r=im.getBoundingClientRect();if(!r.width||!im.naturalWidth)continue;const cs=getComputedStyle(im);if(cs.objectFit!=='fill')continue;const a=r.width/r.height,n=im.naturalWidth/im.naturalHeight;if(Math.abs(a/n-1)>.03)out.push('IMG SQUISH '+im.getAttribute('src').slice(-40)+' '+r.width.toFixed(1)+'x'+r.height.toFixed(1)+' natural '+n.toFixed(2));}
for(const e of document.querySelectorAll('body *')){const cs=getComputedStyle(e);const r=e.getBoundingClientRect();if(!r.width)continue;
 const fs=parseFloat(cs.fontSize),lh=cs.lineHeight=='normal'?fs*1.2:parseFloat(cs.lineHeight);const own=[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim());
 if(own){const t=e.textContent;const deva=/[\\u0900-\\u097F]/.test(t);const clip=cs.webkitBackgroundClip=='text'||cs.backgroundClip=='text';
  if(deva&&lh/fs<1.5)out.push('DEVA TIGHT lh/fs='+(lh/fs).toFixed(2)+(clip?' +clip-text':'')+' '+nm(e));
  else if(clip&&lh/fs<1.3)out.push('CLIPTEXT TIGHT '+(lh/fs).toFixed(2)+' '+nm(e));
  if(e.scrollWidth>e.clientWidth+1&&cs.overflowX!='visible')out.push('TEXT CUT X '+nm(e));
  let sc=e.parentElement,inS=false;while(sc){const o=getComputedStyle(sc).overflowX;if(o=='auto'||o=='scroll'||o=='hidden'){inS=true;break}sc=sc.parentElement}if(!inS&&r.right>vw+1&&cs.position!='fixed')out.push('OFF RIGHT '+Math.round(r.right)+' '+nm(e));}
 if(cs.overflow!='visible'&&own&&e.scrollHeight>e.clientHeight+2)out.push('TEXT CUT Y '+nm(e));}
return [...new Set(out)];})()`;
const ALL=new Set();const routes=["#/","#/d/shiva","#/d/ganesha","#/c/clothing","#/c/wall-art"];
for(const r of routes){await ev(`location.hash="${r}"`);await sleep(2500);
 for(const y of [0,400,1200,3000]){await ev(`scrollTo(0,${y})`);await sleep(700);const res=await ev(probe);if(res.length)res.forEach(x=>ALL.add(r+' | '+x));}}
const h=await ev(`(async()=>{location.hash="#/";await new Promise(r=>setTimeout(r,2000));const a=document.querySelector('a[href^="#/p/"]');return a&&a.getAttribute('href')})()`);
if(h){await ev(`location.hash="${h}"`);await sleep(3000);for(const y of [0,600]){await ev(`scrollTo(0,${y})`);await sleep(600);const res=await ev(probe);if(res.length)res.forEach(x=>ALL.add('#/p | '+x));}}
console.log([...ALL].join('\n'));ws.close();ch.kill();process.exit(0);
