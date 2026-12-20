// usage: node render.js stills out_dir t1 t2 ...   |  node render.js video out.mp4 [fps]
const {chromium}=require('playwright');const {spawn}=require('child_process');const fs=require('fs');const path=require('path');
(async()=>{const [mode,out,...rest]=process.argv.slice(2);
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
 p.on('console',m=>console.log('PAGE',m.text()));p.on('pageerror',e=>{console.error('PAGEERR',e);process.exit(1)});
 await p.goto('file://'+path.resolve(__dirname,'scene.html'));await p.evaluate(()=>window.ready);
 const grab=t=>p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL(arguments[1]||'image/jpeg',0.94)},t);
 if(mode==='stills'){fs.mkdirSync(out,{recursive:true});for(const t of rest){const d=await p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL('image/jpeg',.9)},+t);
  fs.writeFileSync(path.join(out,`f_${(+t).toFixed(2)}.jpg`),Buffer.from(d.split(',')[1],'base64'))}}
 else{const fps=+(rest[0]||30);const dur=await p.evaluate(()=>DUR);const N=Math.round(dur*fps);
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-r',String(fps),out],{stdio:['pipe','inherit','inherit']});
  for(let i=0;i<N;i++){const d=await p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL('image/jpeg',.95)},i/fps);
   if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64')))await new Promise(r=>ff.stdin.once('drain',r));if(i%150==0)console.log('frame',i,'/',N)}
  ff.stdin.end();await new Promise(r=>ff.on('close',r))}
 await b.close()})();
