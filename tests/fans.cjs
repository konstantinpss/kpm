const fs=require('fs'),vm=require('vm')
const setup=fs.readFileSync(__dirname+'/ui.cjs','utf8').split('eval(js.slice')[0]
const memory={}
function create(blocked=false){
 const c=vm.createContext({TextEncoder,console,require,__dirname,localStorage:{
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
status.version='0.10.0'
status.settings=defaults;
status.fan_names=['carbon_A','Vent_2','Evenmore']
status.fan_map={nevermore:'',evenmore:'Evenmore',exhaust:''}
await sync()
assert.equal($('fan_evenmore').value,'Evenmore')
assert.equal($('fan_exhaust').children.length,4)
$('fan_exhaust').value='Vent_2'
$('fan_exhaust').oninput({stopPropagation(){}})
assert(dirty)
assert.deepEqual(navItems.filter(b=>b['data-edited']==='yes').map(b=>b.dataset.tab),['machine'])
const entry={nodeType:3,data:'Назначение вентиляторов'}
$('lang').value='en';$('lang').onchange()
localizeTree(entry);assert.equal(entry.data,'Fan assignments')
assert.equal(translate('Окно стабильности'),'Stability window')
assert.equal(translate('Готов к печати'),'Ready to print')
assert.equal(translate('Ретракт 2 мм · Очистка выключена'),'Retract 2 mm · Cleaning off')
assert(dirty);assert.equal(requests.length,0)
$('lang').value='ru';$('lang').onchange();localizeTree(entry)
assert.equal(entry.data,'Назначение вентиляторов')
$('lang').value='en';$('lang').onchange()
$('fan_nevermore').value='Vent_2'
await assert.rejects($('form').onsubmit({preventDefault(){}}),/twice/)
assert.equal(requests.length,0)
$('fan_nevermore').value='carbon_A'
await $('form').onsubmit({preventDefault(){}})
assert.equal(requests.length,1)
assert(requests[0].includes(' FANS='))
assert.equal($('fan_exhaust').disabled,false)
status.busy=true;await sync();assert($('fan_exhaust').disabled)
`)
await create()("assert.equal(language,'en')")
console.log('PASS fan selection, assignment checks, RU/EN and persistence')
})()
