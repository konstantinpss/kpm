const fs=require('fs'),assert=require('assert');
const code=fs.readFileSync(__dirname+'/../web/mechanics.js','utf8');
assert(fs.readFileSync(__dirname+'/../kpm.html','utf8').includes(code));
const base={time:1,plate:'A',id:'1',sensor:0,level:0,target:100,hot:255,bed_heat:[20,500],hot_heat:[150,50],xy:[175,175],tap_temp:150,scan_bounds:[50,50,300,300],shape:[15,15],scan_method:'scan',surface:Array(25).fill(.02),drives:{0:.05},spread:.004,tap:.02,span:.1,spike:.02};
let data={},live={settings:{history:true}},lang=0;
const tr=(a,b)=>lang?b:a, date=String,ink=['a','b','c','d','e'];
let output=[],buttons=[],graphs=0,root={},commandSent;
const el=(p,tag,text='',cls)=>{output.push(text);return {style:{},add(){}}},row=()=>({}),title=v=>output.push(v),note=title;
const graph=series=>()=>{assert(series.length);graphs++};
const btn=(r,s,fn)=>buttons.push(fn),op=btn,confirm=()=>true,command=s=>commandSent=s;
function Option(){}
eval(code+';global.api={mechCompatible,mechShift,mechTrend,mechanics}');
const {mechCompatible:ok,mechShift:shift,mechTrend:trend,mechanics:draw}=api;
for(const k of ['spread','Z0','span','hot_heat','bed_heat']){
 assert(ok(base,base,k));assert(!ok(base,{...base,plate:'B'},k));assert(!ok(base,{...base,target:80},k))
}
assert(!ok(base,{...base,xy:[75,75]},'spread'));
assert(!ok(base,{...base,level:1},'Z0'));
assert(!ok(base,{...base,hot_heat:[160,30]},'hot_heat'));
assert(!ok(base,{...base,scan_bounds:[30,30,300,300]},'span'));
assert(!shift(base,{...base,shape:[7,7]}));
assert(shift({...base,surface:Array(25).fill(.07)},base).every(x=>x===0));
assert(trend([.2,.2,.3],0,.1));assert(!trend([.2,.2,-.3],0,.1));
draw();assert(!buttons.length);
data={mechanical_refs:{A:base},mechanics:[base,...[2,3,4].map(time=>({...base,id:String(time),time,drives:{0:.26}}))]};
for(lang of [0,1]){
 output=[];buttons=[];draw();assert(output.some(s=>String(s).includes(lang?'Check drives':'Проверьте приводы')));
 buttons[0]();assert.equal(commandSent,'MECHANICS ID=4 PREVIOUS=1');assert(graphs>=6)
}
console.log('PASS mechanical report, comparability, trends, two languages and baseline selection');
