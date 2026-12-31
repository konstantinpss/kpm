const sounds=typeof document.createElementNS==='function'?makeSound():null;
function makeSound(){
 const [initial,tones,events,metrics]=/*AUDIO*/{},tr=(a,b)=>language==='en'?b:a,copy=x=>JSON.parse(JSON.stringify(x));
 const head=$('sndHead'),tabs=$('sndTabs'),body=$('sndBody'),actions=$('sndActions'),storage='kpm.sound.demo';
 let c,rev=-1,tab=0,dirtySound=false,writing=false,ctx,selected='BEEP',draft='MY_SOUND',dragIndex=-1;
 const msg=t=>$('sndMsg').textContent=t;
 const names=()=>tr(['Готовность Klipper','Начало подготовки','Нагрев стола','Стол прогрет','Выравнивание завершено','Очистка сопла','Успешное касание','Повторная попытка Tap','Карта готова','Начало печати','Первый слой завершён','25 %','50 %','75 %','Пауза','Продолжение','Отмена','Печать завершена','Остывание до 45 °C','Ошибка','Запрос выключения'],['Klipper ready','Preparation started','Bed heating','Bed ready','Leveling complete','Wiping','Contact successful','Tap retry','Mesh ready','Print started','First layer complete','25 %','50 %','75 %','Pause','Resume','Cancel','Print complete','Cooled to 45 °C','Error','Shutdown requested']);
 const title=k=>Object.hasOwn(tones,k)?tr(['Одиночный','Двойной','Тройной','Вверх','Вниз','Успех','Внимание','Ошибка','Отсчёт','Приветствие','Старт','Финал','Трель'],['Beep','Double','Triple','Up','Down','Success','Warning','Error','Count','Hello','Start','Finish','Trill'])[Object.keys(tones).indexOf(k)]:k;
 const all=()=>({...tones,...c.custom}),devices=()=>demo?{'pwm_cycle_time beeper':'tone','output_pin buzzer':'pulse'}:live?.sound?.devices||{};
 const el=(p,tag,t='',cls='')=>{let e=document.createElement(tag);e.className=cls;e.textContent=t;p.append(e);return e};
 const row=(p=body)=>el(p,'div','','sndRow'),hint=t=>el(body,'p',t),h=t=>el(body,'h3',t);
 function btn(p,t,f,id){let b=el(p,'button',t);b.type='button';b.onclick=f;if(id)b.id=id;return b}
 function edit(){dirtySound=true;silence();lock()}
 function input(r,label,o,k,type='checkbox',options=[],change=edit){
  let l=el(r,'label'),v=o[k];if(type==='checkbox')l.classList.add('checkField');el(l,'span',label);
  let e=el(l,type==='select'?'select':'input');
  if(type==='select')for(let [id,t] of options)e.add(new Option(t,id));else e.type=type;
  if(type==='checkbox')e.checked=v;else if(type!=='file')e.value=type==='time'?clockText(v):v;
  e.oninput=()=>{o[k]=type==='checkbox'?e.checked:type==='number'?e.valueAsNumber:type==='time'?e.valueAsNumber/60000:e.value;change()};
  return e
 }
 function membership(r,t,a,k){
  let obj={v:a.includes(k)};return input(r,t,obj,'v','checkbox',[],()=>{if(obj.v)a.push(k);else a.splice(a.indexOf(k),1);edit()})
 }
 function clockText(v){return [Math.floor(v/60),v%60].map(x=>String(x).padStart(2,'0')).join(':')}
 function silence(){if(ctx){ctx.close().catch(()=>{});ctx=null}}
 function validateNotes(a){
  if(!Array.isArray(a)||!a.length||a.length>32||a.some(n=>!Array.isArray(n)||n.length!==3||!n.every(Number.isInteger)||n[0]<150||n[0]>4000||n[1]<100||n[1]>1500||n[2]<0||n[2]>2000)||a.reduce((s,n)=>s+n[1]+n[2],0)>15000)throw Error(tr('Проверьте ноты. Максимум 32 ноты и 15 с.','Check notes. Maximum 32 notes and 15 s.'))
 }
 function preview(k){
  silence();
  try{
   if(!k||c.muted.includes(k)||!(c.volume>0&&c.volume<=100)||c.quiet)return;
   let a=all()[k];validateNotes(a);
   if(!(c.speed>=50&&c.speed<=200))throw Error('50–200 %');
   ctx=new AudioContext();let t=ctx.currentTime+.04;
   for(let [hz,ms,gap] of a){
    let osc=ctx.createOscillator(),v=ctx.createGain(),d=Math.max(.12,ms/(c.speed*10));
    osc.type='sine';osc.frequency.value=hz;osc.connect(v).connect(ctx.destination);
    v.gain.setValueAtTime(0,t);v.gain.linearRampToValueAtTime(.001*c.volume,t+.01);
    v.gain.setValueAtTime(.001*c.volume,t+d-.015);v.gain.linearRampToValueAtTime(0,t+d);
    osc.start(t);osc.stop(t+d);t+=d+(gap?Math.max(.12,gap/(c.speed*10)):0)
   }
  }catch(e){silence();msg(e.message)}
 }
 function lock(){
  if(!c||!$('sndSave'))return;
  $('sndBody').inert=writing;
  let s=live?.sound,available=demo||online&&!!s;
  $('sndSave').disabled=writing||!dirtySound||!available||!demo&&rev!==s?.revision;
  $('sndMute').disabled=writing||!available;
  $('sndStatus').textContent=[demo?'DEMO':!available?'KPM ≥ 0.16.0':s?.error,dirtySound?tr('Не сохранено','Unsaved'):'',s?.playing?'♫ '+s.playing:'',!demo&&dirtySound&&rev!==s?.revision?tr('Обновите настройки','Reload settings'):''].filter(Boolean).join(' · ');
  for(let b of body.querySelectorAll('[data-listen]'))b.disabled=!b.dataset.listen||c.muted.includes(b.dataset.listen)||c.quiet||!c.volume;
  for(let b of body.querySelectorAll('[data-beep]'))b.disabled=demo||!available||dirtySound||writing||!c.enabled||c.quiet||!c.volume||c.muted.includes(b.dataset.beep)
 }
 async function send(s){
  if(s==='STOP=1'||s==='MUTE=1')silence();
  if(demo&&s==='STOP=1')return;
  if(writing&&s!=='STOP=1')return;
  let change=s==='SAVE'||s==='MUTE=1';
  if(change)writing=true;
  lock();
  try{
   if(s==='SAVE'){
    Object.values(c.custom).forEach(validateNotes);
    if(c.enabled&&!devices()[c.device])throw Error(tr('Выберите бипер','Choose a beeper'));
    if(!Number.isInteger(c.speed)||c.speed<50||c.speed>200||!Number.isInteger(c.volume)||c.volume<0||c.volume>100||JSON.stringify(c).includes('null'))throw Error(tr('Проверьте поля и диапазоны','Check fields and ranges'));
    let hex=[...new TextEncoder().encode(JSON.stringify(c))].map(x=>x.toString(16).padStart(2,'0')).join('');
    s='REV='+rev+' DATA='+hex
   }
   if(demo){if(s==='MUTE=1')c.enabled=false;localStorage.setItem(storage,JSON.stringify(c))}
   else await request('/printer/gcode/script','KPM_SOUND '+s);
   if(change){dirtySound=false;rev=-1}
   if(demo)update();else await sync();
   msg(change?tr('Сохранено','Saved'):tr('Команда отправлена','Command sent'))
  }catch(e){msg(e.message)}finally{writing=false;lock()}
 }
 function choices(){return Object.keys(all()).map(k=>[k,title(k)+(c.muted.includes(k)?' · ×':'')])}
 function listen(r,k){let b=btn(r,'▶',()=>preview(k));b.title=tr('Слушать в браузере','Play in browser');b.dataset.listen=k}
 function assign(r,label,o,k,fallback){
  input(r,label,o,k,'select',[['',tr('Выключено','Off')],...choices()],()=>{edit();draw()});
  listen(r,o[k]);let b=btn(r,o[k]?'×':'↺',()=>{o[k]=o[k]?'':fallback;edit();draw()});b.title=tr('Отключить / вернуть','Disable / restore')
 }
 function general(){
  let r=el(body,'div','','optionGrid');input(r,tr('Включить звуки принтера','Enable printer sounds'),c,'enabled').id='sndEnable';
  input(r,tr('Бипер','Beeper'),c,'device','select',[['','—'],...Object.entries(devices()).map(([k,v])=>[k,k+' · '+(v==='tone'?'♫':'• •')])]).id='sndDevice';
  input(r,tr('Уровень, 0–100 %','Level, 0–100 %'),c,'volume','number');
  input(r,tr('Темп, 50–200 %','Tempo, 50–200 %'),c,'speed','number');
  hint(tr('♫ — изменение частоты, • • — только ритм. Уровень изменяет заполнение ШИМ. Реальная громкость зависит от бипера.','♫ variable frequency, • • rhythm only. Level controls PWM duty. Loudness depends on hardware.'));
  if(!Object.keys(devices()).length)hint(tr('Нет подходящего выхода. Проверьте [pwm_cycle_time beeper], начальное и аварийное значения 0.','No compatible device. Check [pwm_cycle_time beeper] with initial and shutdown values of 0.'));
  h(tr('Тишина','Quiet hours'));r=el(body,'div','','optionGrid');
  input(r,tr('Тихий режим без исключений','Silent mode, no exceptions'),c,'quiet');
  input(r,tr('Ночное расписание','Night schedule'),c,'night');
  input(r,tr('С','From'),c,'start','time');input(r,tr('До','Until'),c,'end','time');
  hint(tr('По часам сервера Klipper. Сейчас ','Klipper host time now ')+(demo?'—':clockText(live?.sound?.minute??0)));
  hint(tr('Выберите звуки для ночного режима на вкладке «События». Кнопка «Отключить всё» сохраняет выключение сразу и сбрасывает несохранённые изменения.','Choose night permissions under Events. Mute all immediately persists the master switch and discards unsaved edits.'))
 }
 function assignments(){
  hint(tr('Выберите «Выключено» у любого события. Кнопка ▶ воспроизводит пример на этом устройстве.','Choose Off for any event. ▶ previews audio on this device.'));
  const night=tr('Разрешить ночью','Allow at night'),sound=tr('Звук','Sound');
  hint(tr('Ночью звучат только отмеченные события. Тихий режим, отключение события и заглушение мелодии всегда имеют приоритет.','Only selected events can sound at night. Silent mode, disabled events and muted tones always take priority.'));
  const header=el(body,'div','','sndEvent sndHeadings');
  for(const name of [tr('Событие','Event'),sound,'',night])el(header,'span',name);
  header.lastChild.style.textAlign='center';
  const legacy=!demo&&live?.version==='0.16.0';
  if(legacy)hint(tr('Обновите модуль KPM до 0.16.1 для всех ночных переключателей.','Update the KPM module to 0.16.1 for all night switches.'));
  Object.keys(events).forEach((k,i)=>{
   const line=el(body,'div','','sndEvent'),name=names()[i];line.dataset.event=k;
   el(line,'strong',name);
   const select=input(line,sound,c.events,k,'select',[['',tr('Выключено','Off')],...choices()],()=>{edit();draw()});
   select.setAttribute('aria-label',name+' · '+sound);select.parentElement.className='sndSelect';
   const controls=row(line);listen(controls,c.events[k]);
   const toggle=btn(controls,c.events[k]?'×':'↺',()=>{c.events[k]=c.events[k]?'':events[k];edit();draw()});
   toggle.title=tr('Отключить / вернуть','Disable / restore');
   const box=membership(line,night,c.exceptions,k);
   box.parentElement.className='sndNight';box.setAttribute('aria-label',name+' · '+night);
   box.disabled=legacy&&!['error','retry'].includes(k)
  });
  hint(tr('«Ошибка» работает при доступном Klipper. Выключение отслеживается по переменной mode макроса QUIET_SHUTDOWN.','Errors require a running Klipper. Shutdown observes the mode variable of QUIET_SHUTDOWN.'))
 }
 function rules(){
  hint(tr('Каждое условие срабатывает один раз за печать. Для слоёв нужен SET_PRINT_STATS_INFO. Остаток времени оценочный. Z учитывает подъёмы. Остывание стола отслеживается после печати.','Each rule fires once per job. Layers require SET_PRINT_STATS_INFO. Remaining time is estimated. Z includes lifts. Bed cooling is tracked after printing.'));
  let labels=tr(['Прогресс ≥ %','Слой ≥','Z ≥ мм','Chamber ≥ °C','Стол ≤ °C','Осталось ≤ мин'],['Progress ≥ %','Layer ≥','Z ≥ mm','Chamber ≥ °C','Bed ≤ °C','Remaining ≤ min']);
  c.rules.forEach((v,i)=>{let r=row();input(r,tr('Условие','Condition'),v,0,'select',metrics.map((k,j)=>[k,labels[j]]));input(r,tr('Порог','Threshold'),v,1,'number');assign(r,tr('Звук','Tone'),v,2,'BEEP');btn(r,tr('Удалить','Delete'),()=>{c.rules.splice(i,1);edit();draw()})});
  if(c.rules.length<24)btn(row(),tr('+ Условие','+ Rule'),()=>{c.rules.push(['percent',30,'']);edit();draw()},'sndAddRule')
 }
 function library(){
  hint(tr('Заглушённая мелодия отключена везде, включая ручные вызовы. Для проверки бипера сначала сохраните выбор устройства и включите звук.','Muted tones are disabled everywhere, including manual calls. Save your device and enable sound before testing the beeper.'));
  for(let k of Object.keys(all())){
   let r=row();r.dataset.tone=k;el(r,'b',title(k));listen(r,k);
   btn(r,tr('На принтере','On printer'),()=>send('PLAY='+k)).dataset.beep=k;
   membership(r,tr('Заглушить','Mute'),c.muted,k);
   btn(r,tr('Открыть','Open'),()=>{selected=k;tab=4;draw()})
  }
 }
 function editor(){
  let r=row(),state={selected,draft};
  input(r,tr('Мелодия','Tone'),state,'selected','select',choices(),()=>{selected=state.selected;draw()});listen(r,selected);
  let a=all()[selected],custom=Object.hasOwn(c.custom,selected);
  btn(r,'JSON ↓',()=>{let x=document.createElement('a');x.href=URL.createObjectURL(new Blob([JSON.stringify({name:selected,notes:a})],{type:'application/json'}));x.download=selected+'.json';x.click();setTimeout(()=>URL.revokeObjectURL(x.href),1000)});
  function add(k,notes){
   try{
    validateNotes(notes);if(typeof k!=='string'||!/^[A-Z][A-Z0-9_]{0,23}$/.test(k)||Object.hasOwn(all(),k)||Object.keys(c.custom).length>=16)throw Error(tr('Нужно уникальное имя A–Z, 0–9, _ до 24 символов. Максимум 16 мелодий.','Unique name A–Z, 0–9, _ up to 24 characters. Maximum 16 tones.'));
    selected=k;c.custom[k]=copy(notes);edit();draw();msg('')
   }catch(e){msg(e.message)}
  }
  r=row();input(r,tr('Новое имя','New ID'),state,'draft','text',[],()=>draft=state.draft.toUpperCase()).id='sndName';
  btn(r,tr('+ Создать','+ New'),()=>add(draft,[[1000,200,100]]),'sndCreate');btn(r,tr('Копировать','Duplicate'),()=>add(draft,a));
  let file=input(r,'JSON ↑',{},'file','file',[],()=>{});file.accept='.json';file.onchange=async()=>{try{let f=file.files[0];if(!f||f.size>16000)throw Error('JSON ≤ 16 KB');let j=JSON.parse(await f.text());add(Object.hasOwn(all(),j.name)?draft:j.name,j.notes)}catch(e){msg(e.message)}};
  if(custom)btn(r,tr('Удалить','Delete'),()=>{
   if(!confirm(tr('Удалить мелодию и отключить её назначения?','Delete tone and disable its assignments?')))return;
   for(let k in c.events)if(c.events[k]===selected)c.events[k]='';
   for(let v of c.rules)if(v[2]===selected)v[2]='';
   c.muted=c.muted.filter(x=>x!==selected);delete c.custom[selected];selected='BEEP';edit();draw()
  });
  hint(tr('Скопируйте встроенную мелодию для редактирования. Перетаскивайте строки или используйте стрелки. 150–4000 Гц, 100–1500 мс, пауза 0–2000 мс.','Duplicate a preset to edit. Drag rows or use arrows. 150–4000 Hz, 100–1500 ms, gap 0–2000 ms.'));
  const pitch=tr(['До','До♯','Ре','Ре♯','Ми','Фа','Фа♯','Соль','Соль♯','Ля','Ля♯','Си'],['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B']);
  function move(i,j){if(i<0||j<0||j>=a.length)return;a.splice(j,0,...a.splice(i,1));edit();draw()}
  a.forEach((v,i)=>{
   let r=row();el(r,'b',String(i+1));
   let midi=Math.round(69+12*Math.log2(v[0]/440)),s={tone:String(midi%12),oct:String(Math.floor(midi/12)-1)};
   function tune(){let f=Math.round(440*2**(((+s.oct+1)*12+ +s.tone-69)/12));if(f>=150&&f<=4000){v[0]=f;edit()}else msg('150–4000 Hz');draw()}
   input(r,tr('Нота ≈','Note ≈'),s,'tone','select',pitch.map((n,j)=>[j,n]),tune);
   input(r,tr('Октава','Octave'),s,'oct','select',[3,4,5,6,7].map(x=>[x,x]),tune);
   input(r,'Hz',v,0,'number').onchange=draw;input(r,'ms',v,1,'number');input(r,tr('Пауза, мс','Gap, ms'),v,2,'number');
   if(!custom){for(let e of r.querySelectorAll('input,select'))e.disabled=true;return}
   r.draggable=true;r.ondragstart=()=>dragIndex=i;r.ondragover=e=>e.preventDefault();r.ondrop=e=>{e.preventDefault();move(dragIndex,i);dragIndex=-1};r.ondragend=()=>dragIndex=-1;
   btn(r,'↑',()=>move(i,i-1));btn(r,'↓',()=>move(i,i+1));btn(r,'×',()=>{a.splice(i,1);edit();draw()}).disabled=a.length===1
  });
  if(custom&&a.length<32)btn(row(),tr('+ Нота','+ Note'),()=>{a.push([...a.at(-1)]);edit();draw()},'sndNote')
 }
 function draw(){
  if(!c)return;
  for(let e of [head,tabs,body,actions])e.replaceChildren();
  if(!Object.hasOwn(all(),selected))selected='BEEP';
  el(head,'h1',tr('Звуковая индикация','Sound alerts'));let r=row(head);el(r,'span','','sndStatus').id='sndStatus';
  btn(r,tr('■ Стоп','■ Stop'),()=>send('STOP=1'),'sndStop');btn(r,tr('Отключить всё','Mute all'),()=>send('MUTE=1'),'sndMute');
  tr(['Настройки','События','Условия','Библиотека','Редактор'],['Settings','Events','Rules','Library','Editor']).forEach((t,i)=>btn(tabs,t,()=>{silence();tab=i;draw()}).setAttribute('aria-pressed',String(tab===i)));
  $('sndTitle').textContent=tabs.children[tab].textContent;
  [general,assignments,rules,library,editor][tab]();
  btn(actions,tr('Сохранить звук','Save sound'),()=>send('SAVE'),'sndSave');
  btn(actions,tr('Перечитать','Reload'),()=>{dirtySound=false;rev=-1;update()});
  lock()
 }
 function update(){
  if($('sound').hidden)return;
  let s=live?.sound;
  if(!c||!dirtySound&&rev!==(s?.revision??0)){
   silence();
   c=copy(s?.config||initial);rev=s?.revision??0;
   if(demo)try{c=JSON.parse(localStorage.getItem(storage))||c}catch{}
   if(!c.device&&Object.keys(devices()).length===1)c.device=Object.keys(devices())[0];
   draw()
  }
  lock()
 }
 return {page(id){if(id==='sound')update();else silence()},redraw:draw,sync:update}
}
