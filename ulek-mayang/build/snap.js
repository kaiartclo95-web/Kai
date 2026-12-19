const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/scene.html');await p.evaluate(()=>document.fonts.ready);
for(const t of process.argv.slice(2)){await p.evaluate(t=>render(+t),t);await p.screenshot({path:`/tmp/claude-0/s/476398051322/scratchpad/k_${t}.png`});}
await b.close();})();
