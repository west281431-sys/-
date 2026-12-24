const {chromium}=require('playwright');const fs=require('fs'),path=require('path');const {execFileSync}=require('child_process');
const D=__dirname,[mode,...args]=process.argv.slice(2);
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});const p=await b.newPage({viewport:{width:1920,height:1080}});
p.on('pageerror',e=>console.error('ERR',e.message));await p.goto('file://'+D+'/video.html');await p.evaluate(()=>window.READY);
const {DUR,SFX}=await p.evaluate(()=>({DUR:window.DUR,SFX:window.SFX}));const el=await p.$('canvas');
fs.mkdirSync(D+'/fr',{recursive:true});
if(mode==='stills'){for(const t of args){await p.evaluate(t=>render(t),+t);await el.screenshot({path:`${D}/fr/s_${t}.jpg`,type:'jpeg',quality:85});}console.log('DUR',DUR);}
else{const n=Math.round(DUR*30);for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/30);await el.screenshot({path:`${D}/fr/f${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:92});if(i%150==0)console.log(i,'/',n);}
fs.writeFileSync(D+'/sfx.json',JSON.stringify({DUR,SFX}));}
await b.close();})();
