const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.emulateMedia({colorScheme:'light',media:'print'});
await p.goto('file://'+process.argv[2],{waitUntil:'networkidle',timeout:60000}).catch(()=>{});
await p.addStyleTag({content:`.wrap{max-width:none;padding:0;gap:18px}html,body{background:#fff!important;font-size:11px}.card{break-inside:avoid;page-break-inside:avoid}.group{break-before:auto}.group>header{break-after:avoid;padding-bottom:4px}.group>header p{font-size:10px}h2{font-size:17px}.grid{grid-template-columns:repeat(3,1fr)!important;gap:9px}.shot{aspect-ratio:4/3!important}.body{padding:6px 7px;gap:4px}.model{font-size:8.5px}h3{font-size:10.5px;line-height:1.3}.spec{font-size:8.5px;gap:0 5px}.price{font-size:10px}.price th{font-size:7.5px;padding:3px 1px 0;white-space:nowrap}.price td{padding:0 1px 1px;white-space:nowrap}.noimg{font-size:9px}nav{display:none}.facts div{padding:8px 10px}.facts dd{font-size:11px}.top{padding-bottom:12px}h1{font-size:26px}.terms{break-inside:avoid}.terms section{padding:10px;font-size:10px}.ask{font-size:9px}`});
await p.evaluate(async()=>{document.querySelectorAll('img').forEach(i=>i.loading='eager');await Promise.all([...document.images].map(i=>i.complete?1:new Promise(r=>{i.onload=i.onerror=r})));});
await p.waitForTimeout(1500);
await p.pdf({path:process.argv[3],format:'A4',printBackground:true,margin:{top:'12mm',bottom:'12mm',left:'10mm',right:'10mm'},displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="font-size:8px;width:100%;text-align:center;color:#888">비에스케어 캐릭터 상품 제안서 · <span class="pageNumber"></span> / <span class="totalPages"></span></div>'});
await b.close()})();
