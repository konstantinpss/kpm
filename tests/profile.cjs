const fs=require('fs')
const setup=fs.readFileSync(__dirname+'/ui.cjs','utf8').split('eval(js.slice')[0]
const vm=require('vm')
let memory={}
function create(protocol){
 const c=vm.createContext({console,require,__dirname,localStorage:{getItem:k=>memory[k]??null,setItem:(k,v)=>memory[k]=v},AbortSignal,URL,Blob,setTimeout,clearTimeout})
c.global=c
 vm.runInContext(setup.replace("protocol:\"http:\"","protocol:'"+protocol+"'"),c)
 vm.runInContext(vm.runInContext('js.slice(0,js.lastIndexOf("sync();if(!demo)"))',c),c)
 return s=>vm.runInContext('(async()=>{'+s+'})()',c)
}
(async()=>{
let run=create('file:')
await run(`
await sync();assert(online);assert(demo);assert.equal(Object.keys(defaults).length,133)
assert.equal(library.rows.length,8)
const oldConfig={...defaults}
for(const k of deviceKeys)delete oldConfig[k]
assert.deepEqual(unpack(JSON.stringify(oldConfig)),defaults)
const legacy={...defaults,tap:true,trim:0.035}
for(const [k] of bandRows)delete legacy[k]
assert.deepEqual(unpack(JSON.stringify(legacy)),{...defaults,...legacy})
const rules={...defaults,tap:true,z1_on:true,z2_lo:250,z2_hi:261,z2_on:true}
assert.deepEqual(unpack(pack(rules)),rules)
assert.throws(()=>checkProfile({...rules,z2_hi:262}))
assert.throws(()=>checkProfile({...rules,z1_mm:.132}))
assert.throws(()=>checkProfile({...rules,z2_hi:249}))
$('tap').checked=true;library.rows[3].use=true;$('ztemp').value='262';bandPreview()
assert($('zResult').textContent.includes('+0,135'))
$('ztemp').value='262,1';bandPreview();assert($('zResult').textContent.includes('Общий'))
$('tap').checked=false;library.rows[3].use=false
$('bx').value=43;$('clean_pct').value=73;$('hotwipe').checked=false;$('controls').oninput()
await $('form').onsubmit({preventDefault(){}})
assert(!dirty);assert(!requests.length);assert.equal(live.settings.clean_pct,73)
appendProfile({...blankProfile(),name:'Тест',match:'Тест 01',own:true,z:.135})
library.mode=1
assert.equal(selectedProfile({tap:true},250,{preset:'Тест 01'}).mm,.135)
assert.equal(library.rows.length,9)
await $('form').onsubmit({preventDefault(){}})
assert(!dirty)
`)
run=create('file:')
await run(`
await sync();assert.equal(library.rows[8].name,'Тест');assert.equal(library.mode,1);assert.equal($('bx').value,43);assert(!$('hotwipe').checked)
const profile=unpack(pack(values()));assert.equal(profile.clean_pct,73)
assert.throws(()=>unpack('{}'));assert.throws(()=>unpack('invalid'))
for(const v of [{bx:480},{cycles:1.5},{double:'true'},{hotwipe:1},{warm_pct:81},{left:40},{trim:0.0004},{alien:1}]){
 assert.throws(()=>unpack(JSON.stringify({settings:{...profile,...v}})))
}
$('factory').onclick();assert(dirty);assert.equal($('bx').value,50);$('undo').onclick();assert.equal($('bx').value,43)
$('factory').onclick();await $('form').onsubmit({preventDefault(){}});assert.equal(live.settings.bx,50)
const raw={revision:123,slot:3,pending:2,settings:profile}
$('jsonFile').files=[{size:512,text:async()=>JSON.stringify(raw),name:'kpm.json'}];await $('jsonFile').onchange()
assert(dirty);assert.equal($('bx').value,43);assert(!pack(values()).includes('pending'))
assert.equal(requests.length,0)
`)
run=create('http:')
await run(`
status.machine={region:[50,50,300,300]};status.settings=defaults;await sync();const d={...defaults,head_l:30,head_r:30,head_f:20,finish:true}
const older={...d};delete older.pattern;assert.equal(unpack(JSON.stringify(older)).pattern,0)
assert.throws(()=>unpack(JSON.stringify({...d,pattern:4})))
for(let pattern=0;pattern<4;pattern++)assert.equal(unpack(pack({...d,pattern})).pattern,pattern)
const prev=unpack(JSON.stringify({settings:{...d,head_b:40}}))
assert(prev.finish);assert(!('head_b' in prev));assert(!pack(prev).includes('head_b'))
const legacy=unpack(JSON.stringify({settings:{...d,beam_min:-15,beam_max:12}}))
assert(!legacy.finish);assert(!('beam_min' in legacy));assert(!('beam_max' in legacy));assert.equal(legacy.head_l,30)
assert.throws(()=>unpack(JSON.stringify({...d,by:351.9})))
stageSettings(d,'import');assert(!values().finish);assert(dirty);assert(!requests.length)
await $('form').onsubmit({preventDefault(){}});assert.equal(requests.length,1);assert(requests[0].includes('HEAD_L=30'));assert(!requests[0].includes('FINISH=1'))
`)
console.log('PASS profile roundtrip, restore, reset, undo, validation, offline and printer import')
})()
