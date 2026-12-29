const fs=require('fs'),vm=require('vm')
const setup=fs.readFileSync(__dirname+'/ui.cjs','utf8').split('eval(js.slice')[0]
const memory={}
function create(blocked=false){
 const c=vm.createContext({console,require,__dirname,localStorage:{
 getItem(k){if(blocked)throw Error();return memory[k]??null},
 setItem(k,v){if(blocked)throw Error();memory[k]=v}},AbortSignal,URL,Blob,setTimeout,clearTimeout})
 c.global=c
 vm.runInContext(setup,c)
 vm.runInContext(vm.runInContext('js.slice(0,js.lastIndexOf("sync();if(!demo)"))',c),c)
 return s=>vm.runInContext('(async()=>{'+s+'})()',c)
}
;(async()=>{
let run=create()
await run(`
$('setupDialog').showModal=()=>{};$('setupDialog').close=()=>{};
status.settings=defaults;
status.machine={kinematics:'corexy',region:[50,50,300,300],ref:[160,160],lo:[0,0,-1],hi:[350,357,330],eddy_offset:[0,28.06],setup:{hints:{sensor:0,level:0},qgl:true,mesh:true,force:true,threshold:true}};
status.fan_names=['Fan1','Fan2'];await sync()
$('testBtn').onclick();assert($('guide').hidden);$('guideBtn').onclick();assert($('testGuide').hidden);
beginSetup();assert.equal(setupDraft.p.ref_x,160)
setupAdvance(true);assert.equal(setupDraft.at,0)
setupAdvance();assert.equal(setupDraft.p.bed_d,350)
$('setupImport').onclick();assert.equal(setupDraft.p.bed_d,357)
setupDraft.p.bed_d=360;setupAdvance();assert.equal(setupDraft.at,1)
setupDraft.p.bed_d=350;setupAdvance()
setupDraft.p.by=358;setupAdvance();assert.equal(setupDraft.at,2)
setupDraft.p.by=355;setupAdvance()
setupDraft.p.right=50;setupAdvance();assert.equal(setupDraft.at,3)
setupDraft.p.right=118;setupAdvance()
setupDraft.p.first=999;setupAdvance(true);assert.equal(setupDraft.p.first,180)
setupDraft.p.tap=true;setupAdvance()
setupDraft.p.grid_min=17;setupAdvance();assert.equal(setupDraft.at,6)
setupAdvance(true);setupAdvance(true)
setupDraft.p.fan_nevermore=setupDraft.p.fan_evenmore='Fan1'
setupAdvance();assert.equal(setupDraft.at,8)
setupDraft.p.fan_evenmore='Fan2';setupAdvance();assert.equal(setupDraft.at,9)
$('setupBack').onclick();assert.equal(setupDraft.at,8)
setupAdvance();setupAdvance();assert(!setupDraft);assert(dirty);assert($('tap').checked)
assert.equal($('fan_evenmore').value,'Fan2')
assert.equal(requests.length,0)
beginSetup();setupDraft.p.by=320;closeSetup();assert.equal($('by').value,355)
beginSetup();status.revision=1;await sync();assert($('setupNext').disabled)
setupAdvance();assert.equal(setupDraft.at,0);closeSetup()
assert.equal(requests.length,0)
`)
run=create()
await run(`
$('setupDialog').showModal=()=>{};$('setupDialog').close=()=>{};
status.settings={...defaults,finish:true,head_l:30,head_r:35,head_f:40};status.revision=12;status.machine={ref:[125,125]};await sync()
beginSetup();assert.equal(setupDraft.p.ref_x,175)
setupDraft.p.bx=45
for(let i=0;i<9;i++)setupAdvance(i>=4)
assert.equal(setupDraft.at,9);assert.equal(setupDraft.p.finish,false)
setupAdvance();assert(!$('finish').checked);assert.equal($('bx').value,45)
assert.equal(requests.length,0)
`)
console.log('PASS setup wizard, limits, optional steps, edit, rollback, stale revision, no motion')
})()
