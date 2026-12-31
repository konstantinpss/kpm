// Localize display text, never change field values, network payloads or G-code.
const translations=/*EN*/{};
const rxKeys=Object.keys(translations).sort((a,b)=>b.length-a.length)
 .map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
const rxUI=new RegExp('(?<![а-яА-ЯёЁ])(?:'+rxKeys.join('|')+')(?![а-яА-ЯёЁ])','gu');
let language='ru';
const localeKey='kpm.lang';
try{if(localStorage.getItem(localeKey)==='en')language='en'}catch{}
function translate(s){
 if(language==='ru'||typeof s!=='string'||!/[а-яА-ЯёЁ]/.test(s))return s;
 const key=s.trim();
 if(Object.hasOwn(translations,key))return s.replace(key,()=>translations[key]);
 return s.replace(rxUI,x=>translations[x])
}
function uiConfirm(s){return window.confirm(translate(s))}
function uiAlert(s){return window.alert(translate(s))}
const originals=new WeakMap();
function localizeField(el,key){
 const current=key==='data'?el.data:el.getAttribute(key);
 if(current==null)return;
 const cache=originals.get(el)||{};
 const text=cache[key]?.shown===current?cache[key].text:current;
 const shown=translate(text);
 if(shown!==current){
  cache[key]={shown,text};originals.set(el,cache);
  if(key==='data')el.data=shown;else el.setAttribute(key,shown)
 }
}
function localizeTree(el){
 if(el.closest?.('#lighting,#health,#sound')||el.parentElement?.closest?.('#lighting,#health,#sound'))return;
 if(el.nodeType===3){
  const par=el.parentElement;
  if(par?.tagName==='OPTION'&&((['remoteFile','platePick'].includes(par.parentElement?.id)&&par.value)||
     (par.parentElement?.id==='pick'&&+par.value>=2)||
     (par.parentElement?.id.startsWith('fan_')&&par.value===el.data)))return;
  localizeField(el,'data');return
 }
 if(el.nodeType!==1||['SCRIPT','STYLE','TEXTAREA'].includes(el.tagName))return;
 for(const key of ['aria-label','title','placeholder'])localizeField(el,key);
 for(const child of el.childNodes)localizeTree(child)
}
function setupLanguage(){
 const picker=$('lang');
 picker.value=language;
 document.documentElement.lang=language;
 picker.onchange=()=>{
  language=picker.value==='en'?'en':'ru';
  document.documentElement.lang=language;
  try{localStorage.setItem(localeKey,language)}catch{}
  if(document.body){localizeTree(document.body);if(shown)box.textContent=translate(tips[shown.dataset.key])}
  workshop?.lang();sounds?.redraw();lights?.redraw();labPanel?.lang();eddyPanel?.sync();logKey='';if(orig)preview()
 };
 if(!document.body||typeof MutationObserver==='undefined')return;
 localizeTree(document.body);
 new MutationObserver(records=>{
  if(language!=='en')return;
  for(const record of records){
   if(record.type==='childList'){
    for(const n of record.addedNodes)if(n.isConnected)localizeTree(n)
   }else if(record.type==='attributes')localizeField(record.target,record.attributeName);
   else localizeTree(record.target)
  }
 }).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['aria-label','title','placeholder']})
}
