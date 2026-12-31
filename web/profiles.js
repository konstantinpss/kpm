let library=null,originalBook='',bookStamp='';
const imported=new WeakMap();
const copyBook=b=>JSON.parse(JSON.stringify(b));
function blankProfile(simple=false){
 return {name:'',match:'',simple,use:false,lo:180,hi:180,own:true,z:0,soak:false,target:0,tap:150,nevermore:-1,evenmore:-1,exhaust:-1}
}
function previousBook(v){
 const rows=['pla','petg','abs'].map(k=>{
  const r={...blankProfile(),name:k.toUpperCase()};
  for(const key of ['own','z','soak','target','tap','nevermore','evenmore','exhaust'])r[key]=v[k+'_'+key];
  return r
 });
 for(let i=1;i<=5;i++){
  const k='z'+i+'_';
  rows.push({...blankProfile(true),name:'Диапазон '+i,use:v[k+'on'],lo:v[k+'lo'],hi:v[k+'hi'],z:v[k+'mm']})
 }
 return {mode:v.material,rows}
}
function verifyBook(b,v){
 if(!b||!Array.isArray(b.rows)||!Number.isInteger(b.mode)||b.mode<0||b.mode>=b.rows.length+2)throw Error('Проверьте выбор профиля.');
 const seen=new Set(),ranges=[];
 for(const r of b.rows){
  const name=r.name?.trim().toUpperCase();
  if(!name||seen.has(name)||typeof r.match!=='string'||[r.name,r.match].some(x=>x.length>80||/[\x00-\x1f]/.test(x)))throw Error('Задайте каждому профилю уникальное название до 80 символов.');
  seen.add(name);
  if(['use','own','simple','soak'].some(k=>typeof r[k]!=='boolean'))throw Error('Неверные флаги профиля.');
  for(const [k,min,max] of [['lo',180,500],['hi',180,500],['target',0,65],['tap',110,260],['nevermore',-1,100],['evenmore',-1,100],['exhaust',-1,100]]){
   if(!Number.isInteger(r[k])||r[k]<min||r[k]>max)throw Error('Проверьте поле '+k+' в «'+r.name+'».')
  }
  if(!Number.isFinite(r.z)||Math.abs(r.z)>.15||Math.abs(r.z*200-Math.round(r.z*200))>1e-6)throw Error('Проверьте Z в «'+r.name+'». Шаг 0,005 мм.');
  if(!r.simple&&v.sensor&&v.tap&&r.tap>160)throw Error('Выше 160 °C только для Eddy Tap.');
  if(r.use){
   const other=ranges.find(x=>r.lo<=x.hi&&r.hi>=x.lo);
   if(r.lo>r.hi)throw Error('Перепутаны границы «'+r.name+'».');
   if(other)throw Error('Пересечение «'+other.name+'» и «'+r.name+'».');
   ranges.push(r)
  }
 }
 return b
}
function selectedProfile(v,hot,r){
 const b=library||previousBook(v),rows=b.rows;
 let item=b.mode>=2?rows[b.mode-2]:null;
 if(b.mode===1)for(const term of [r?.preset,r?.material]){
  if(!term)continue;
  const found=rows.filter(t=>!t.simple&&(t.match||t.name).trim().toUpperCase()===term.trim().toUpperCase());
  if(found.length===1){item=found[0];break}
 }
 const band=rows.find(t=>t.use&&hot>=t.lo&&hot<=t.hi);
 item=item||band;
 const tip=typeof live==='object'?live?.workshop?.tip:null;
 if(v.tap&&tip?.apply)return {item,mm:tip.trim,name:'Studio · '+tip.name};
 const z=item&&(item.own||item.simple)?item.z:band?.simple?band.z:v.trim;
 return {item,mm:v.tap?z:0,name:item?.name||'Общий'}
}
function node(tag,text,cls){
 const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e
}
function updatePick(){
 const sel=$('pick');sel.innerHTML='';
 ['Общий + диапазоны','Авто по G-коду',...library.rows.map(r=>r.name)].forEach((name,i)=>{
  const o=node('option',name);o.value=String(i);sel.append(o)
 });sel.value=String(library.mode)
}
function changeBook(){
 dirty=true;$('msg').textContent='Есть несохранённые изменения';lock()
}
function renderBook(expanded=-1){
 const box=$('catalogRows'),names=$('rangeNames');box.innerHTML='';names.innerHTML='';updatePick();
 library.rows.forEach((r,i)=>{
  const card=node('details'),head=node('summary'),fields=node('div',null,'matGrid');
  const label=()=>head.textContent=r.name+'  ·  '+(r.use?r.lo+'–'+r.hi+' °C':'без автодиапазона')+'  ·  '+(r.simple||r.own?'Z '+(r.z>0?'+':'')+r.z+' мм':'общая поправка');
  label();card.open=i===expanded;card.append(head);card.append(fields);
  let mirror=null,editName=null,description=null;
  function refresh(){
   label();if(description)description.textContent=(r.use?'✓ ':'○ ')+r.lo+'–'+r.hi+' °C · '+(r.simple||r.own?r.z+' мм':'базовая');
  }
  if(r.simple||r.use){
   const line=node('div',null,'nameLine');mirror=node('input');mirror.type='text';mirror.maxLength=80;mirror.value=r.name;
   mirror.setAttribute('aria-label','Название диапазона '+(i+1));description=node('span');
   mirror.oninput=e=>{e.stopPropagation();r.name=editName.value=mirror.value;updatePick();refresh();changeBook()};
   const edit=node('button','Изменить');edit.type='button';edit.onclick=()=>{go('materials');card.open=true;card.scrollIntoView?.({block:'center'})};
   line.append(mirror);line.append(description);line.append(edit);names.append(line);refresh()
  }
  function field(k,title,type='number',min=0,max=500,step=1,tip=''){
   const wrap=node('label'),inp=node('input');wrap.textContent=title;inp.type=type;
   if(k==='name')editName=inp;
   if(tip){wrap.title=tip;inp.title=tip}
   if(type==='checkbox')inp.checked=r[k];else inp.value=r[k];
   if(type==='number'){inp.min=min;inp.max=max;inp.step=step}
   if(type==='text')inp.maxLength=80;
   const risk=k==='tap'?node('small',translate(heatRisk),'hint warn'):null;
   if(risk){risk.hidden=r.tap<=180;risk.setAttribute('role','alert')}
   inp.oninput=e=>{
    if(risk)risk.hidden=!(inp.valueAsNumber>180);
    e.stopPropagation();r[k]=type==='checkbox'?inp.checked:type==='number'?inp.valueAsNumber:inp.value;
    refresh();if(k==='name'){if(mirror)mirror.value=r.name;updatePick()}if(k==='use'&&!r.simple)renderBook(i);changeBook()
   };
   wrap.append(inp);if(risk)wrap.append(risk);fields.append(wrap)
  }
  field('name','Название','text');
  if(!r.simple)field('match','Имя в OrcaSlicer','text',0,0,1,'Точное имя filament_settings_id или filament_type. Пустое поле использует название профиля.');
  field('use','Выбирать по температуре','checkbox');
  field('lo','От, °C','number',180);field('hi','До, °C','number',180);
  if(!r.simple)field('own','Своя поправка Z','checkbox');
  field('z','Поправка, мм','number',-.15,.15,.005,'Плюс поднимает сопло. Учитывается с Eddy Tap.');
  if(!r.simple){
   field('tap','Температура касания, °C','number',110,260);field('soak','Выдержка','checkbox');field('target','Камера, °C','number',0,65);
   for(const k of ['Nevermore','Evenmore','Exhaust'])field(k.toLowerCase(),(k==='Evenmore'?'Evermore':k)+', %','number',-1,100,1,'−1 сохраняет управление Klipper.')
  }
  const actions=node('div',null,'jump');
  function button(title,fn){const b=node('button',title);b.type='button';b.onclick=fn;actions.append(b)}
  button('Дублировать',()=>appendProfile({...r,name:r.name+' · копия',match:'',use:false}));
  button('Удалить',()=>{
   if(!uiConfirm('Удалить «'+r.name+'»?'))return;
   if(library.mode===i+2)library.mode=0;else if(library.mode>i+2)library.mode--;
   library.rows.splice(i,1);renderBook();changeBook()
  });
  card.append(actions);box.append(card)
 })
}
function appendProfile(r){
 let base=r.name|| (r.simple?'Диапазон':'Материал'),n=2;r.name=base;
 while(library.rows.some(x=>x.name===r.name))r.name=base+' '+n++;
 library.rows.push(r);renderBook(library.rows.length-1);changeBook();
 $('catalogRows').lastElementChild?.scrollIntoView({block:'nearest'})
}
$('addMat').onclick=()=>appendProfile({...blankProfile(),own:false});
$('addBand').onclick=()=>appendProfile(blankProfile(true));
$('pick').oninput=e=>{e.stopPropagation();library.mode=Number($('pick').value);changeBook()};
function setBook(b,v,reset=true){
 const next=b||previousBook(v),stamp=JSON.stringify(next);
 if(reset)originalBook=stamp;
 if(!library||JSON.stringify(library)!==stamp){library=copyBook(next);renderBook()}
}
function encodedBook(){
 return Array.from(new TextEncoder().encode(JSON.stringify(library)),x=>x.toString(16).padStart(2,'0')).join('')
}
