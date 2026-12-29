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
status.settings=defaults;await sync()
const root=document.documentElement.dataset
assert.equal(root.design,'mainsail');assert.equal(root.theme,'night')
$('clean_pct').value=73;$('controls').oninput();const before=pack(values())
for(const design of ['mainsail','classic']){
 $('design').value=design;$('design').onchange()
 for(const theme of ['night','day','auto']){
  $('theme').value=theme;$('theme').onchange()
  assert.equal(root.design,design)
  for(const dark of [true,false]){
   scheme.matches=dark;scheme.changed()
   assert.equal(root.theme,theme==='auto'?(dark?'night':'day'):theme)
   assert(dirty);assert.equal(before,pack(values()));assert.equal(requests.length,0)
  }
 }
}
`)
run=create()
await run(`assert.equal($('design').value,'classic');assert.equal($('theme').value,'auto');assert.equal(document.documentElement.dataset.theme,'night')`)
run=create(true)
await run(`$('theme').value='day';$('theme').onchange();assert.equal(document.documentElement.dataset.theme,'day');assert.equal($('lookNote').hidden,false);assert.equal(requests.length,0)`)
console.log('PASS themes, system, persistence, no storage, form isolation')
})()
