const fs=require("fs"),assert=require("assert")
let els={},status={version:'0.11.0',revision:0,stage:"Test",samples:[]},requests=[]
const events={},btns=[];
global.window=global;
const scheme={matches:true,addEventListener(k,f){this.changed=f}};
global.matchMedia=()=>scheme;global.innerWidth=375;global.innerHeight=650;global.addEventListener=(k,f)=>events[k]=f;
const element=()=>({setAttribute(k,v){this[k]=v},style:{},offsetWidth:330,offsetHeight:120,children:[],querySelector(k){if(k==='input'||k==='select')return this.inp;if(k==='button'){let b={dataset:{},setAttribute(){},getBoundingClientRect:()=>({left:310,top:565,bottom:597,width:30})};btns.push(b);return b}return this.caption={}},append(a){this.children.push(a)},get innerHTML(){return this.markup},set innerHTML(s){this.markup=s;let m=s.replace('<select id="pattern"','<select id="pattern" type="select"').replace('type="number" id=','id=').replace(' min=',' type="number" min=').match(/id="(\w+)"[^>]*type="(\w+)"/);if(m)this.inp=els[m[1]]={setAttribute(){},type:m[2],get valueAsNumber(){return +this.value}}}})
global.document={documentElement:{dataset:{}},addEventListener:global.addEventListener,createElement:element,getElementById:k=>els[k]??=element()}
global.location={protocol:"http:"}
global.confirm=()=>true;global.alert=(s)=>{throw Error(s)}
global.fetch=async (url,opts)=>{
 if(opts.body){requests.push(JSON.parse(opts.body).script);status={...status,revision:1,settings:{...status.settings,first:185}}}
 return {ok:true,json:async()=>({result:{status:{print_manager:status}}})}
}
global.setInterval=()=>{}
const sourceHtml=fs.readFileSync(__dirname+'/../kpm.html','utf8')
const pages=[...sourceHtml.matchAll(/<div [^>]*data-page[^>]*>/g)].map(m=>({id:m[0].match(/id="(\w+)"/)[1]}))
assert.deepEqual(pages.map(p=>p.id).sort(),[...sourceHtml.matchAll(/<button type="button" data-tab="(\w+)"/g)].map(m=>m[1]).sort())
for(const dest of ['grid','printFields','endFields','wipeFields','profiles','measure','advanced','machineFields','legacy'])assert(sourceHtml.includes('id="'+dest+'"'))
const navItems=pages.map(({id})=>({dataset:{tab:id},textContent:id,setAttribute(k,v){this[k]=v}}))
global.document.querySelectorAll=q=>q==='[data-page]'?pages:q==='[data-tab]'?navItems:[]
global.document.querySelector=()=>true
global.scrollTo=()=>{}
let js=fs.readFileSync(__dirname+'/../kpm.html','utf8').split('<script>').slice(1).map(s=>s.split('</script>')[0]).join('\n')
eval(js.slice(0,js.lastIndexOf('sync();if(!demo)'))+`
;(async()=>{
let warmNode=element()
renderWarmup(warmNode,{})
assert(warmNode.hidden)
renderWarmup(warmNode,{progress:[[2,.01],[35,.008],[65,.007]],drift:{window:300,count:3,rate:-2.8,span:.003,state:'window',eta:240}})
assert(!warmNode.hidden && warmNode.markup.includes('-2.80') && warmNode.markup.includes('4:00') && warmNode.markup.includes('<polyline') && !warmNode.markup.includes('NaN'))

for(const {id} of pages){go(id);assert.deepEqual(pages.filter(p=>!p.hidden).map(p=>p.id),[id])}
assert.equal(layout.flatMap(a=>a[2]).length,Object.keys(defaults).length)
assert.deepEqual(layout.flatMap(a=>a[2]).sort(),Object.keys(defaults).sort())
for(const [dest,keys] of Object.entries({grid:['soak','adaptive','tap','guard'],printFields:['trim','z1_on','line_mode','air'],endFields:['retract','finish','first','after_min'],wipeFields:['pattern','second','alternate'],profiles:['petg_z','abs_tap','pla_own']})){
 const group=layout.filter(a=>a[0]===dest).flatMap(a=>a[2]);for(const k of keys)assert(group.includes(k))
}
assert.equal(new Set(layout.flatMap(a=>a[2])).size,150)
status.machine={region:[50,50,300,300]};status.settings=defaults;await sync();assert(online)
$('retract').value=1.5;$('controls').oninput();go('prep')
assert.deepEqual(navItems.filter(b=>b['data-edited']==='yes').map(b=>b.dataset.tab),['ending'])
assert.equal($('retract').value,1.5);$('undo').onclick()
assert(!navItems.some(b=>b['data-edited']==='yes'));assert.equal($('retract').value,2)
$('pattern').value='2';$('clean_pct').value=72;$('bx').value=45;$('controls').oninput();assert.equal($('cleanView').textContent,'187 °C');await $('form').onsubmit({preventDefault(){}})
assert(requests[0].includes('CLEAN_PCT=72'));assert(requests[0].includes('BX=45'));assert(requests[0].includes('PATTERN=2'));assert.equal(orig.revision,1)
status.busy=true;await sync();assert($('bx').disabled)
assert.equal(btns.length,150);assert.deepEqual(Object.keys(tips).sort(),Object.keys(defaults).sort())
for(let b of btns){
 b.onfocus();assert.equal(box.textContent,tips[b.dataset.key]);assert.equal(box.hidden,false);assert.equal(box.style.left,'35px');
 b.onclick();assert(pinned);b.onclick();assert(box.hidden);
 b.onclick();events.keydown({key:'Escape'});assert(box.hidden)
}
let row=$('grid').children[0].children[0];row.caption.onpointerenter({pointerType:'mouse'});assert(!box.hidden);assert.equal(box.textContent,tips.warm_pct);events.scroll();assert(box.hidden)
assert.equal(requests.length,1);assert(!dirty)
const config={head_l:35,head_r:35,head_f:30,gap:5,bx:50,by:355,left:80,right:118,margin:2,front:352,back:355};
for (const [k,v] of Object.entries(config)){ $(k).value=v;$(k).validity={valid:true} }
nextStep();assert($('nextStep').textContent.includes("Габариты заполнены"));assert($('analyze').disabled);
const make=(x,y)=>new Blob(['; print_sequence = by layer\\nPRINT_START EXTRUDER=260 BED=105\\nG90\\nM83\\nG1 X'+x+' Y'+y+' Z0.2\\nG1 X'+(x+10)+' E1\\nPRINT_END\\n']);
for(const [x,y,expected] of [[175,175,'прошёл'],[90,320,'голова'],[260,340,'прошёл'],[80,340,'голова']]){
 $('localFile').files=[make(x,y)];nextStep();assert(!$('analyze').disabled);await $('analyze').onclick();
 assert(result?.reason.includes(expected),$('report').textContent);console.log(result.reason)
}
$('head_l').value=45;preview();assert(!result)
$('localFile').files=[new Blob(['; print_sequence = by object\\n'])];nextStep();assert(!$('analyze').disabled);await $('analyze').onclick();assert(!result);assert($('report').textContent.includes('послойная'))
$('localFile').files=[];$('remoteFile').value='Папка/Model A.gcode'
global.fetch=async (url,opts)=>{assert(url.endsWith('/Model%20A.gcode'));assert(!opts.method);return {ok:true,body:make(150,140).stream()}}
await $('analyze').onclick();assert(result.ok);console.log('read only',result.name)
$('adaptive').checked=true;$('line_mode').value='1';$('routeStep').value=6;preview()
assert($('planned').textContent.includes('Линия 80 мм'))
assert(result.segments.length===1)
assert($('drawing').innerHTML!==null)
Object.assign(live.machine,{lo:[0,0,-1],hi:[350,357,330],eddy_offset:[0,28.06],ref:[175,175],local_capable:true,grid:[15,15],speed:200,algorithm:'bicubic'})
const mp={...defaults,local_tap:true,tap:true,adaptive:true,line_mode:0,rapid:false}
const calc=(b,more={})=>estimate(b,b.slice(0,2),k=>({...mp,...more})[k])
assert.deepEqual(eddyRegion(defaults,live.machine),[10,34,340,340])
const corner=[60,60,90,90],plan=calc(corner)
assert.deepEqual(plan.mesh,[50,50,100,100,5,5])
assert.deepEqual(plan.ref,[75,75])
assert.equal(plan.local,true)
assert.deepEqual(calc(corner,{local_tap:false}).mesh,[50,50,185,185,9,9])
assert.deepEqual(calc([20,60,90,90]).mesh,[50,50,300,300])
assert.deepEqual(calc([51,165,299,185],{pitch:10,grid_min:7,grid_max:21}).mesh.slice(4),[21,7])
assert.deepEqual(calc([210,210,240,240],{line_mode:1}).ref,[225,225])
assert.equal(calc([210,210,240,240],{line_mode:1}).mesh[1],50)
assert.deepEqual(calc([145,145,205,205],{line_mode:1,line_passes:3}).tracks,[[135,53,215,53],[215,54.05,135,54.05],[135,55.1,215,55.1]])
assert.deepEqual(calc([145,65,205,205],{line_mode:1,line_passes:3}).tracks,[])
const oldP={...defaults};delete oldP.line_prime;delete oldP.line_log;delete oldP.line_passes
assert.deepEqual(unpack(JSON.stringify(oldP)),defaults)
assert.throws(()=>checkProfile({...defaults,line_mode:2,line_prime:3,hotwipe:false}))
for(const k of ['line_prime','line_log','line_passes'])assert(layout.some(([dst,_,keys])=>dst==='printFields'&&keys.includes(k)))
const walls=outlineReader();
for(const cmd of ['G90','M83',';LAYER_CHANGE',';TYPE:Outer wall','G1 X5 Y7','G1 X6 E1',';LAYER_CHANGE','G1 X100 E1'])walls.read(cmd)
assert.deepEqual(walls.shape().paths,[[[5,7],[6,7]]])
const poly=outlineReader()
poly.read('EXCLUDE_OBJECT_DEFINE NAME=A POLYGON=[[10,20],[20,10],[18,30]]')
poly.read('EXCLUDE_OBJECT_DEFINE NAME=B POLYGON=[[10,20],[20,10],["oops",30]]')
assert.deepEqual(poly.shape().paths,[[[10,20],[20,10],[18,30],[10,20]]])
const savedFetch=global.fetch
global.fetch=async (url,opts)=>{
 assert.equal(url,'/server/files/gcodes/demo%20part.gcode')
 assert.equal(opts.headers.Range,'bytes=0-4194303')
 return {ok:true,body:new Blob(['EXCLUDE_OBJECT_DEFINE NAME=A POLYGON=[[10,20],[20,10],[18,30]]']).stream()}
}
assert.deepEqual(await loadOutline('demo part.gcode',new AbortController().signal),poly.shape())
assert.equal(await loadOutline('../bad.gcode',new AbortController().signal),undefined)
global.fetch=savedFetch
const oldCreate=document.createElement
document.createElement=()=>({...element(),style:{setProperty(){}}})
const legend=$('bedLayers')
legend.dataset={};legend.replaceChildren=()=>legend.children=[]
go('home');$('tap').checked=true;$('line_passes').value=3
result.outline=poly.shape()
$('bedToggle').onclick()
assert.equal(legend.children.length,7)
assert($('bedView').innerHTML.includes('M10,-20L20,-10'))
assert.equal($('bedView').innerHTML.split('<polyline').length-1,3)
const parkProfile={...defaults,park:true};
const machineLimits={lo:[0,0,-1],hi:[350,357,330]};
const parkedFile={bounds:[30,30,60,60],last:[45,45],end_z:10,top:10};
const drawPark=(cfg={},file=parkedFile)=>parkingView(parkProfile,file,k=>({...parkProfile,...cfg})[k],machineLimits);
assert.deepEqual(drawPark().points,[[45,45],[0,45],[0,355],[50,355]]);
assert.equal(drawPark().z,30);
assert.deepEqual(drawPark({park_mode:4}).points.at(-1),[345,352]);
assert(drawPark({park_mode:3,park_x:360}).blocked);
assert(drawPark({}, {...parkedFile,end_z:328}).blocked);
assert(drawPark({}, {...parkedFile,end_z:8}).blocked);
assert.equal(drawPark({}, {...parkedFile,top:200,end_z:200}).z,205);
const savedPreview=result;
result={...result,...parkedFile};$('park').checked=true;renderBedMap();
assert($('bedView').innerHTML.includes('data-layer="parking"'));
$('park').checked=false;result=savedPreview;renderBedMap();
const fullView=$('bedView').viewBox
$('bedPlus').onclick();assert.notEqual($('bedView').viewBox,fullView)
$('bedFit').onclick();assert.equal($('bedView').viewBox,fullView)
language='en';renderBedMap();assert.equal($('bedSource').textContent,'File preview')
mapJob={state:'printing'};live.cycle={scan_bounds:[61,62,220,221],tap_xy:[140,150],bounds:[110,110,200,200]}
live.settings={...defaults,tap:true};renderBedMap()
assert.equal($('bedSource').textContent,'Current print')
assert($('bedView').innerHTML.includes('Model bounds'))
assert(!$('bedView').innerHTML.includes('M10,-20L20,-10'))
assert($('bedView').innerHTML.includes('cx="140" cy="-150"'))
const previousResult=result
result=null;live.active=true;live.busy=false
live.cycle={bounds:[60,60,90,90]}
renderBedMap();assert(!$('bedView').innerHTML.includes('data-layer="tap"'))
Object.assign(live.cycle,{tap_plan_xy:[75,75],tap_local:true,tap_local_requested:true})
renderBedMap();assert($('bedView').innerHTML.includes('Tap · planned · job center'))
assert($('bedView').innerHTML.includes('cx="75" cy="-75"'))
Object.assign(live.cycle,{tap_xy:[75,75],tap_actual_xy:[75.00625,75],ok:true})
renderBedMap();assert($('bedView').innerHTML.includes('cx="75.00625" cy="-75"'))
assert($('bedView').innerHTML.includes('Tap · actual · job center'))
const wasDirty=dirty;dirty=false;live.active=false;mapJob={state:'complete'}
renderBedMap();assert.equal($('bedSource').textContent,'Last preparation')
assert($('bedView').innerHTML.includes('cx="75.00625" cy="-75"'))
mapJob={state:'printing'};renderBedMap();assert(!$('bedView').innerHTML.includes('75.00625'))
live.cycle={tap_plan_xy:[175,175],tap_local:false,tap_local_requested:true}
renderBedMap();assert($('bedView').innerHTML.includes('standard point fallback'))
result=previousResult;dirty=wasDirty
$('bedToggle').onclick();assert($('bedPanel').hidden)
mapJob={};language='ru';document.createElement=oldCreate
assert(scanEstimate(plan.mesh,live.machine,false).includes('Экономия'))
assert(scanEstimate(plan.mesh,live.machine,true).includes('Rapid Scan'))
live.stats={runs:[{ok:true,scan_seconds:10,scan_method:'BED_MESH_CALIBRATE METHOD=scan',area:plan.mesh,scan_full:[50,50,300,300,15,15],scan_speed:200}]}
assert(scanEstimate(plan.mesh,live.machine,false).includes('10.0 с'))
assert(scanEstimate(plan.mesh,live.machine,false).includes('По истории'))
assert(!scanEstimate(plan.mesh,live.machine,true).includes('По истории'))
delete live.stats
const oldMesh={...defaults};for(const k of ['grid_min','grid_max','local_tap'])delete oldMesh[k]
assert.deepEqual(unpack(JSON.stringify(oldMesh)),defaults)
assert.throws(()=>checkProfile({...defaults,grid_min:17}))
assert.throws(()=>checkProfile({...defaults,grid_min:6}))
const previous={...defaults,trim:.135};for(const k of extraKeys)delete previous[k]
assert.deepEqual(unpack(JSON.stringify(previous)),{...defaults,trim:.135})
assert.throws(()=>checkProfile({...defaults,window_s:60,soak_min:1}))
assert.throws(()=>checkProfile({...defaults,line_mode:5,hotwipe:false}))
$('runs').insertRow=()=>({insertCell:()=>element()})
live.stats={runs:[{time:1799000000,ok:true,tap:.02,surface:Array(25).fill(.1),shape:[15,15]}],brush:2}
$('metric').value='tap';showLog()
assert($('wear').textContent.includes('2 проходов'))
assert($('runDetail').children.length)
$('beam').checked=true;$('beam_lo').value=26;$('beam_hi').value=12;$('beam_z').value=40;$('head_rear').value=25;preview()
$('atBin').onclick()
assert($('xy').innerHTML.includes('#a58bf8'))
assert($('slice').innerHTML.includes('40.50'))
assert.equal(cursor[1],355)
$('axis').value=1;preview();assert($('sliceTitle').textContent.includes('XZ'))
$('beam').checked=false;drawMachine();assert(!$('xy').innerHTML.includes('#a58bf8'))
assert.equal(requests.length,1)
const steel={id:'P1',name:'Steel',trim:.135,tap:true,temp:150,max:100}
const smooth={...steel,id:'P2',name:'Smooth',trim:.055}
status.lab={rev:2,pinned:'',settings:{plate:'P1',plates:[steel,smooth]}}
status.version='0.19.0';status.busy=false;status.settings={...defaults,tap:true}
status.workshop={tip:{apply:true,trim:.1,name:'V6'}}
global.fetch=async (url,opts)=>{
 if(opts.body){
  const cmd=JSON.parse(opts.body).script
  assert.equal(cmd,'KPM_LAB ACTION=PLATE REV=2 ID=P2')
  requests.push(cmd);status.lab={...status.lab,rev:3,pinned:'P2'}
 }
 return {ok:true,json:async()=>({result:{status:{print_manager:status}}})}
}
global.Option=function(name,id){return {name,id}}
Object.assign($('platePick'),{add(a){this.children.push(a)},replaceChildren(a){this.children=[a]}})
$('plateZ').classList={toggle(){}}
await sync()
assert.equal($('platePick').children.length,3)
assert.equal(plateEstimate({mm:.02},status.settings,240).mm,.1)
$('platePick').value='P2'
await choosePlate({target:$('platePick'),stopPropagation(){}})
assert.equal(requests.length,2)
assert.equal($('platePick').value,'P2')
assert($('plateZ').textContent.includes('+0.055'))
assert.equal(plateEstimate({mm:.02},status.settings,240).mm,.055)
status.lab.settings.apply=true;status.lab.settings.curve=[[150,0],[240,.02]]
assert.equal(plateEstimate({mm:.02},status.settings,240).mm,.075)
assert(plateEstimate({mm:.02},status.settings,260).issue)
status.busy=true;await sync();assert($('platePick').disabled)
console.log('UI OK',requests)
})()`)