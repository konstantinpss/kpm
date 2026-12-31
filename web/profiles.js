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
 const z=item&&(item.own||item.simple)?item.z:band?.simple?band.z:v.trim;
 return plateEstimate({item,mm:v.tap?z:0,name:item?.name||'Общий'},v,hot)
}
// The same plate catalog as KPM Lab. Selection is saved independently of the main form.
const plateText=(ru,en)=>language==='en'?en:ru;
function plateState(){
 if(!demo)return live?.lab||{};
 try{return {settings:JSON.parse(localStorage.getItem('kpm.lab'))||{},pinned:localStorage.getItem('kpm.plate')||''}}catch{return {}}
}
function activePlate(lab){
 const p=lab.settings||{},list=p.plates||[];
 const key=lab.pinned||(live?.active?live.cycle?.plate:list[(live?.workshop?.selection?.plate||0)-1]?.id)||p.plate;
 return list.find(x=>x.id===key)
}
function plateEstimate(profile,v,hot){
 const lab=plateState(),p=lab.settings||{},plate=activePlate(lab),t=plateText;
 const tip=live?.workshop?.tip;
 const name=profile.name+(plate?' · '+plate.name:'');
 if(lab.fault)return {...profile,name,issue:lab.fault};
 if(!v.tap)return {...profile,name,mm:0};
 if(plate&&!plate.tap)return {...profile,name,issue:t('Пластина запрещает Tap','Plate disallows Tap')};
 const temp=plate?.temp??(profile.item&&!profile.item.simple?profile.item.tap:v.eddy_temp);
 let mm=plate?.trim??profile.mm;
 if(p.apply){
  const at=x=>{
   for(let i=1;i<p.curve.length;i++){
    const [a,y]=p.curve[i-1],[b,z]=p.curve[i];
    if(a<=x&&x<=b)return y+(z-y)*(x-a)/(b-a)
   }
   return NaN
  };
  if(v.sensor)return {...profile,name,issue:t('Для кривой нужен Eddy Tap','Curve requires Eddy Tap')};
  mm+=at(hot)-at(temp);
  if(!Number.isFinite(mm)||Math.abs(mm)>.1500000001)return {...profile,name,issue:t('Проверьте диапазон кривой и Z','Check curve range and Z')}
 }
 if(!lab.pinned&&tip?.apply)return {...profile,name:'Studio · '+tip.name,mm:tip.trim,temp};
 return {...profile,name,mm,temp}
}
let plateSaving=false,plateStamp='',plateMessage='';
function showPlates(h,sel){
 const input=$('platePick');if(!input?.add)return;
 const lab=plateState(),p=lab.settings||{},rows=p.plates||[],plate=activePlate(lab),t=plateText;
 const supported=demo||typeof lab.pinned==='string';
 const stamp=JSON.stringify([language,lab.rev,lab.pinned,rows]);
 if(stamp!==plateStamp){
  input.replaceChildren(new Option(t('Авто · файл / Studio / KPM Lab','Auto · file / Studio / KPM Lab'),''));
  for(const a of rows)input.add(new Option(a.name+' · '+a.id+' · Z '+(a.trim>=0?'+':'')+a.trim.toFixed(3)+' mm',a.id));
  plateStamp=stamp
 }
 input.value=lab.pinned||'';
 input.disabled=!!(!supported||!rows.length||plateSaving||saving||busy||!online||live.active||lab.cooling||lab.fault||labPanel?.pending());
 const description=plate?[plate.name,t('стол ≤ ','bed ≤ ')+plate.max+' °C',plate.tap?'Tap '+plate.temp+' °C':t('Tap запрещён','Tap disabled')].join(' · '):'';
 $('plateInfo').textContent=!supported?t('Обновите модуль KPM до 0.19.0','Update KPM to 0.19.0'):
  labPanel?.pending()?t('Сначала сохраните или отмените изменения в KPM Lab.','Save or discard KPM Lab changes first.'):
  !rows.length?t('Создайте первую пластину в KPM Lab.','Create your first plate in KPM Lab.'):
  [description,lab.pinned?t('Выбор сохранён. Пластина имеет приоритет над PLATE из файла и поправкой сопла Studio.','Saved selection overrides file PLATE and Studio nozzle trim.'):t('При старте PLATE из файла имеет приоритет.','File PLATE takes priority at start.')].filter(Boolean).join(' · ');
 $('plateZ').textContent=plateMessage||sel.issue||(!readField('tap')?t('Tap выключен · поправка не применяется','Tap off · no trim applied'):
  t('Расчёт для ','Estimate at ')+h+' °C · Z '+(sel.mm>=0?'+':'')+sel.mm.toFixed(3)+' mm');
 $('plateZ').classList.toggle('warn',!!(plateMessage||sel.issue))
}
async function choosePlate(event){
 event.stopPropagation();
 const input=event.target,id=input.value,lab=plateState(),old=lab.pinned||'',t=plateText;
 input.value=old;
 if(input.disabled||plateSaving||id===old)return;
 const plate=lab.settings?.plates?.find(v=>v.id===id);
 if(id&&!plate)return;
 const label=plate?plate.name+' ('+id+') · Z '+plate.trim.toFixed(3)+' mm · '+(plate.tap?'Tap '+plate.temp+' °C':t('Tap запрещён','Tap disabled')):t('Авто · PLATE из файла имеет приоритет','Auto · file PLATE takes priority');
 if(!window.confirm(label+'\n'+(plate?.tap&&plate.temp>180?t('Tap выше 180 °C может повредить PEI.\n','Tap above 180 °C may damage PEI.\n'):'')+
  t('Сохранить выбор для следующих печатей? Настройки основной формы сохраняются отдельно.','Save this selection for future prints? Main form settings are saved separately.')))return;
 plateSaving=true;plateMessage='';input.disabled=true;
 try{
  if(demo)localStorage.setItem('kpm.plate',id);
  else await request('/printer/gcode/script','KPM_LAB ACTION=PLATE REV='+lab.rev+' ID='+(id||'-'));
  await sync()
 }catch(err){plateMessage=err.message;await sync()}
 finally{plateSaving=false;preview()}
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
