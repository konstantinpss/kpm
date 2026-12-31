const fs=require('fs'),assert=require('assert');
const html=fs.readFileSync(__dirname+'/../kpm.html','utf8');
let src=html.slice(html.indexOf('function studioAudit('),html.indexOf('const labPanel=',html.indexOf('function studioAudit(')));
src=src.slice(0,src.indexOf('\n}',src.indexOf(' return {page(id)'))+2);
let language='ru',demo=true,live={settings:{},machine:{setup:{nozzle:.4}}},online=true,busy=false;
const storage={},localStorage={getItem:k=>storage[k],setItem:(k,v)=>storage[k]=v};
const window={},Option=function(){};
class Element {
 constructor(){this.children=[];this.classList={toggle(){}};this.style={}}
 append(e){this.children.push(e)}
 add(){}
 setAttribute(){}
 replaceChildren(){this.children=[]}
}
let nodes={},$=id=>nodes[id]??=new Element();
let document={createElementNS(){},createElement:()=>new Element(),querySelectorAll:()=>[]};
let sync=()=>{},confirm=()=>true;
eval(src+'\n;global.api=workshop;global.audit=studioAudit');
(async()=>{
 api.page('studio');await new Promise(r=>setImmediate(r));
 for(language of ['ru','en']){
  api.lang();
  assert.equal($('stTabs').children.length,13);
  for(let b of [...$('stTabs').children]){
   await b.onclick();assert.equal($('stMsg').textContent,'');assert.equal($('stTitle').textContent,b.textContent);
   assert($('stActions').children.length===2);
  }
 }
 const cfg={tips:[],flow:2,low:190,high:270,machine:'Test'};
 const a=audit(cfg,live.machine,(r,e)=>e);
 for(const l of ['; printer_settings_id = Test','; nozzle_diameter = 0.6','PRINT_START BED=90 EXTRUDER=245','G90','G1 X0 Y0 Z0.2','M83','G1 X50 E2 F6000','SET_GCODE_OFFSET Z=0','PRINT_END'])a.read(l);
 for(const t of ['Nozzle diameter','Flow above limit','Z coordinates changed','9.62'])assert(a.report().includes(t),a.report());
 console.log('PASS Studio tabs, languages and preflight')
})().catch(e=>{console.error(e);process.exit(1)});
