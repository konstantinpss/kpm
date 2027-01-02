
const $=id=>document.getElementById(id),demo=location.protocol==='file:';
/*LANG*/
// Presentation preferences belong to this browser only.
const appearanceKey='kpm.appearance.v1';
function appearance(){
 const root=document.documentElement;
 const design=$('design'),theme=$('theme'),system=window.matchMedia?.('(prefers-color-scheme: dark)');
 let saved;
 try{saved=JSON.parse(localStorage.getItem(appearanceKey))}catch{}
 design.value=saved?.design==='classic'?'classic':'mainsail';
 theme.value=['day','night','auto'].includes(saved?.theme)?saved.theme:'night';
 function apply(){
  root.dataset.design=design.value;
  root.dataset.theme=theme.value==='auto'?(system?.matches?'night':'day'):theme.value;
 }
 function change(){
  apply();
  try{localStorage.setItem(appearanceKey,JSON.stringify({design:design.value,theme:theme.value}));$('lookNote').hidden=true}
  catch{$('lookNote').hidden=false}
 }
 design.onchange=theme.onchange=change;
 if(system?.addEventListener)system.addEventListener('change',apply);
 else system?.addListener?.(apply);
 apply()
}
appearance();

const tips={
 "warm_pct": "Преднагрев ограничен базовой температурой второй предочистки. Уставка Eddy Tap задаётся отдельно.",
 "clean2_pct": "0 % берёт базовую температуру второго прохода. 100 % берёт температуру первого слоя. Перед Eddy Tap сопло выходит на температуру касания над корзиной.",
 "station_z": "Только от корзины до щётки. Нижняя граница — Z min принтера. Проверьте зазор над бортиком вручную. Низкий переход выполняется только за краем стола.",
 "clean_pct": "Первый проход выполняется минимум на 10 °C выше базовой температуры второго прохода, максимум при температуре первого слоя.",
 "double": "Две протирки после выравнивания. Для касания нужны обе. Проверьте допустимую температуру щётки.",
 "hotwipe": "Протирка при температуре первого слоя. Обязательна для предподачи перед линией и для продувки в корзину.",
 "recover": "Над корзиной KPM вернёт столько прутка, сколько втянул в конце предыдущей печати. Если пруток уже подан вручную, выполните KPM_RESET_RETRACT.",
 "eddy_temp": "Температуру касания Eddy задаёт выбранная пластина, затем профиль материала или общая настройка. Выше 180 °C появляется предупреждение.",
 "tap": "Eddy использует три касания и медиану. Cartographer Touch и Beacon Contact сами устанавливают ноль. Сначала откалибруйте датчик.",
 "rapid": "При Rapid Scan катушка Eddy измеряет поверхность в движении. При обычном Scan головка останавливается в точках измерения. Карта строится в обоих режимах.",
 "tolerance": "Максимальная разница между самым высоким и низким результатами серии Tap. Например, для 0,041 и 0,049 мм разброс равен 0,008 мм.",
 "retries": "Сколько дополнительных серий разрешено при превышении допуска. Перед каждой KPM повторяет очистку. При ошибке обнаружения контакта цикл сразу прерывается.",
 "trim": "Положительная поправка поднимает сопло. При включённом касании диапазон, материал, пластина или сопло Studio могут заменить это значение. Проверьте KPM_Z_PREVIEW.",
 "speed": "Скорость движения по щётке в мм/с. Для проверки высоты командой CLEAN_NOZZLE TEST_Z=5 используется медленный проход со скоростью 5 мм/с.",
 "second": "Базовая температура второго прохода и охлаждения. У Cartographer и Beacon также задаёт температуру касания.",
 "pattern": "Рисунок движения вдоль щётки. На боковой станции основное движение идёт по Y, на передней или задней по X.",
 "cycles":"Один цикл — один зубец зигзага, один проход по прямой, один круг или одна волна. При линейном движении каждый проход меняет направление.",
 "fan": "Мощность обдува детали во время охлаждения сопла. 0 % оставляет естественное охлаждение. Перед проходом по щётке обдув выключается.",
 "timeout": "Сколько секунд KPM ждёт выхода сопла на заданную температуру на каждом этапе. При превышении времени цикл прерывается и нагрев отключается.",
 "end_hot": "Использовать уставку сопла на момент PRINT_END. Если нагрев уже отключён, KPM пропустит очистку.",
 "first": "Выключите автоматический выбор, чтобы задать температуру первого прохода. Она не должна превышать уставку сопла в конце печати.",
 "end_second": "Укажите температуру не выше первого прохода. Настройка не влияет на предочистку и Tap.",
 "retract": "Сколько миллиметров прутка втянуть после печати для снижения давления в сопле. 0 отключает ретракт KPM. Проверьте, не выполняет ли слайсер дополнительный ретракт.",
 "finish": "Перед спуском KPM проверяет проекцию головы и, если включено, высоту балки над каждым участком. При неопределённости спуск пропускается.",
 "gap": "Запас вокруг головы и балки в плане и под балкой по высоте. Учитывайте ширину экструзии, погрешность измерений и выступающие крепления.",
 "head_l":"От оси сопла до крайней левой точки головы, включая воздуховод, вентилятор и крепёж. Введите положительное расстояние.",
 "head_r":"Расстояние от оси сопла до самой правой выступающей точки. Левая и правая стороны могут быть разными.",
 "head_f":"Вылет головы от сопла в сторону дверей, к меньшим Y. Введите положительное расстояние.",
 "bmin": "Начало зоны продувки. Для передней и задней станции укажите X, для боковой Y. Порядок координат от меньшей к большей.",
 "bmax": "Конец зоны продувки по той же оси. Ручная продувка чередует семь точек между границами.",
 "bx": "Положение парковки сопла над корзиной по оси X.",
 "by": "Положение парковки сопла над корзиной по оси Y.",
 "bz": "Высота продувки над корзиной. Для Z ≤ 0 корзина и щётка должны находиться за столом.",
 "clearance": "Высота безопасного перемещения над столом. Оставьте запас над бортиком и крепежом.",
 "left": "Минимальная координата X щётки. При боковой станции это граница поперечного хода.",
 "right": "Максимальная координата X щётки.",
 "margin": "Отступ от обоих концов щётки по длинной оси. Например, X80…118 с отступом 2 даёт X82…116.",
 "front": "Меньшая координата Y рабочей полосы, ближе к передней стороне принтера. Обе линии должны проходить по щетине.",
 "back":"Задняя граница рабочей полосы щётки. Вместе с передней ограничивает амплитуду и диаметр кругов.",
 "wz": "Высота кончика сопла при рабочем проходе. Чем меньше Z, тем глубже сопло входит в щетину. Сначала проверьте зазор на пустом столе командой CLEAN_NOZZLE TEST_Z=5."
};
let shown=null,pinned=false,hideTimer;
const box=$('tip');
function dismiss(){
 clearTimeout(hideTimer);box.hidden=true;shown=null;pinned=false;
}
function place(){
 if(!shown)return;
 const r=shown.getBoundingClientRect(), w=box.offsetWidth,h=box.offsetHeight;
 box.style.left=Math.max(10,Math.min(innerWidth-w-10,r.left+(r.width-w)/2))+'px';
 const y=r.top>h+18?r.top-h-8:r.bottom+8;
 box.style.top=Math.max(8,Math.min(innerHeight-h-8,y))+'px';
}
function reveal(btn){
 clearTimeout(hideTimer);if(shown===btn)return;
 shown=btn;pinned=false;box.textContent=translate(tips[btn.dataset.key]);box.hidden=false;place();
}
function delayClose(){clearTimeout(hideTimer);if(!pinned)hideTimer=setTimeout(dismiss,200)}
box.onpointerenter=()=>clearTimeout(hideTimer);
box.onpointerleave=delayClose;
document.addEventListener('keydown',e=>{if(e.key==='Escape')dismiss()});
document.addEventListener('pointerdown',e=>{if(shown&&!shown.contains(e.target)&&!box.contains(e.target))dismiss()},true);
window.addEventListener('resize',place);
window.addEventListener('scroll',dismiss);
function bindHelp(row,id,title){
 const b=row.querySelector('button'), caption=row.querySelector('.caption');
 b.dataset.key=id;b.setAttribute('aria-label','Подсказка. '+title);
 caption.onpointerenter=e=>{if(e.pointerType!=='touch'&&!pinned)reveal(b)};
 caption.onpointerleave=delayClose;
 b.onfocus=()=>reveal(b);
 b.onblur=()=>{if(shown===b)dismiss()};
 b.onclick=()=>{if(shown===b&&pinned){dismiss();return}reveal(b);pinned=true};
}

const blocks=[
['Начало печати',[
['warm_pct','Преднагрев до G28',58,30,85,1,'%'],
['clean_pct','Первая предочистка',70,40,100,1,'%'],
['clean2_pct','Вторая предочистка',0,0,100,1,'%'],
['double','Двойная очистка',true],
['hotwipe','Очистка при температуре печати',true],
['recover','Вернуть втянутый пластик',true]],
'Хоуминг и выравнивание настраиваются отдельно. Возврат проходит над корзиной перед горячей очисткой.'],
['Стол и Eddy Duo',[
['tap','Касание соплом',false],
['eddy_temp','Температура Eddy Tap',150,110,260,1,'°C'],
['rapid','Rapid Scan',true,null,null,null,null,'При отключении используется Scan'],
['tolerance','Допуск трёх касаний',.01,.003,.03,.001,'мм'],
['retries','Повторные серии',2,0,2,1,''],
['trim','Базовая поправка Z',0,-.15,.15,.005,'мм']],
'Точка привязки из настроек. Положительная поправка поднимает сопло.'],
['Профиль очистки',[
['speed','Скорость по щётке',40,5,80,1,'мм/с'],
['second','Вторая предочистка',150,110,160,1,'°C'],
['pattern','Траектория',0,0,3,1,''],
['cycles','Циклов за очистку',4,1,8,1,''],
['fan','Обдув при охлаждении',0,0,100,1,'%'],
['timeout','Тайм-аут сопла',360,90,900,1,'с']],
'Вторая температура общая для начала и конца. Скорость и число циклов действуют на все проходы.'],
['Завершение печати',[
['end_hot','Первый проход при температуре печати',true],
['first','Первый проход вручную',180,110,500,1,'°C'],
['end_second','Второй проход после печати',150,110,500,1,'°C'],
['retract','Длина ретракта',2,0,3,.1,'мм'],
['finish','Очистка после печати',false],
['gap','Запас XY и Z балки',5,2,30,.1,'мм']],
'После подъёма голова следует к корзине по маршруту из раздела «Геометрия». Спуск только над корзиной. Только для послойной печати.'],
['Голова относительно сопла',[
['head_l','Влево · −X',0,0,500,.1,'мм'],
['head_r','Вправо · +X',0,0,500,.1,'мм'],
['head_f','Вперёд · −Y',0,0,500,.1,'мм']],
'Три положительных расстояния до крайних точек всей головы, включая обдув.'],
['Корзина',[
['bmin','Начало корзины',20,0,400,.1,'мм'],
['bmax','Конец корзины',50,0,400,.1,'мм'],
['bx','Парковка X',50,0,400,.1,'мм'],
['by','Положение Y',355,0,400,.1,'мм'],
['bz','Высота продувки Z',.5,-1000,20,.001,'мм'],
['station_z','Высота перехода Z',15,-1000,50,.001,'мм'],
['clearance','Безопасная высота над столом',15,5,50,.1,'мм']],
'Раздельно проверьте безопасную высоту, высоту продувки и переход от корзины до щётки.'],
['Щётка',[
['left','Начало X',80,0,400,.1,'мм'],
['right','Конец X',118,0,400,.1,'мм'],
['margin','Отступ с каждой стороны',2,0,20,.1,'мм'],
['front','Передняя линия Y',352,0,400,.1,'мм'],
['back','Задняя линия Y',355,0,400,.1,'мм'],
['wz','Рабочая высота Z',.5,.1,20,.05,'мм']],
'После изменения проверьте маршрут на пустом столе. Сохранение не двигает головку.']];
let printState=null,orig=null,live=null,dirty=false,online=false,busy=false,key='',saving=false;
const layout=[
 ['grid','Нагрев сопла',['warm_pct','clean_pct','clean2_pct','recover'],'Проценты считаются от температуры первого слоя. Пластик возвращается над корзиной перед горячей протиркой.'],
 ['grid','Стабилизация принтера',['soak','chamber','window_s','swing','soak_min'],'Общие параметры. Выбранный профиль материала может менять выдержку и цель камеры.'],
 ['grid','Очистка перед печатью',['double','hotwipe'],'При включённом Tap двойная очистка обязательна. Параметры щётки общие для всего цикла.'],
 ['grid','Определение нуля Z',['tap','eddy_temp','tolerance','retries'],'Eddy Tap · Cartographer Touch · Beacon Contact. Для Cartographer задайте до 147 °C в профиле и для измерения.'],
 ['grid','Карта стола',['rapid','adaptive','border','pitch','grid_min','grid_max','local_tap'],'Адаптивная карта включает точку привязки Tap. Без подтверждённых границ используется полная карта.'],
 ['grid','Контроль измерений',['guard','span_max','spike_max','drift_max'],'Подозрительная карта проверяется повторно. Отклонение Tap от истории вызывает предупреждение.'],
 ['printFields','Материал и первый слой',['material','trim'],'При Tap поправка пластины заменяет поправку материала, диапазона или базовую. Выбор сохраняется отдельно после подтверждения.'],
 ['printFields','Фильтры и вытяжка',['air','base_nevermore','base_evenmore','base_exhaust'],'Обороты общего профиля для fan_generic. Значение −1 оставляет управление Klipper. Обороты PLA, PETG и ABS задаются в «Материалах».'],
 ['printFields','Способ продувки',['line_mode','line_bucket_e'],'Подача в корзину применяется только в режиме «В корзину». Для него нужна горячая протирка.'],
 ['printFields','Линия продувки',['line_length','line_width','line_height','line_flow','line_feed','line_dist','line_prime','line_passes','line_log'],'Если места в пределах карты нет, линия пропускается.'],
 ['endFields','Ретракт и очистка',['retract','finish','end_hot','first','end_second'],'Ретракт и сброс временного Z выполняются и без очистки. Вызовите PRINT_END до отключения нагрева сопла.'],
 ['endFields','Парковка головы',['park', 'park_mode', 'park_x', 'park_y', 'park_lift', 'park_min', 'park_speed', 'park_edge', 'park_skip', 'park_after', 'park_cancel'],'Для отмены настройте CANCEL_PRINT. Проверьте путь кабеля для каждого выбранного угла.'],
 ['endFields','Фильтрация после печати',['after_min'],'Таймер работает при включённом управлении вентиляторами. После завершения KPM восстанавливает прежние обороты.'],
 ['wipeFields','Траектория щётки',['pattern','cycles','speed','alternate'],'Для проверки на пустом столе используйте KPM_DRY_RUN.'],
 ['wipeFields','Охлаждение и предочистка',['second','fan','timeout'],'Для Eddy температура касания задаётся отдельно в разделе «Подготовка».'],
 ...blocks.slice(4).map(([title,rows,note])=>['measure',title,rows.map(r=>r[0]),note]),
 ['measure','Запас при спуске',['gap'],'Запас вокруг головы. Допуск действует по XY и при проверке высоты балки.'],
 ['advanced','Журнал и обслуживание',['history','brush_limit','filter_limit'],'Статистика доступна в журнале. Команды сброса счётчиков находятся в разделе «Сервис».']
];
const bandRows=[];
for(let i=1;i<=5;i++){
 const k='z'+i+'_',t=i===1?262:180;
 bandRows.push([k+'on','№ '+i,false],[k+'lo','От',t,180,500,1,'°C'],[k+'hi','До',t,180,500,1,'°C'],[k+'mm','Z',i===1 ? .135 : 0,-.15,.15,.005,'мм']);
 tips[k+'on']='Включить строку '+i+'. Учитывается только при включённом Tap.';
 tips[k+'lo']='Минимальная температура сопла первого слоя включительно. Для одной температуры задайте одинаковые границы.';
 tips[k+'hi']='Максимальная температура включительно. Активные диапазоны не должны пересекаться.';
 tips[k+'mm']='Заменяет базовую поправку. Плюс поднимает сопло, минус опускает. Шаг 0,005 мм. Ноль отменяет базовую поправку в этом диапазоне.';
}
blocks.push(['Поправка Z',bandRows,'']);
layout.push(['printFields','Поправка Z по температуре',bandRows.map(r=>r[0]),'Используется EXTRUDER из PRINT_START один раз после Tap. Обе границы входят в диапазон. Вне диапазонов действует базовая поправка. Положительное Z поднимает сопло.']);
const extraGroups=/*SCHEMA*/{}, choices={},extraKeys=[];
for(const [title,items] of Object.entries(extraGroups)){
 const rows=items.map(([id,label,init,min,max,step,u,tip,options])=>{
  tips[id]=tip;extraKeys.push(id);if(options)choices[id]=options;
  return [id,label,init,min,max,step,u]
 });
 blocks.push([title,rows,'']);
 if(['PLA','PETG','ABS'].includes(title))layout.push(['profiles',title,rows.map(r=>r[0]),'Настройки применяются только при выборе '+title+'.'])
}
const parkKeys=['park', 'park_mode', 'park_x', 'park_y', 'park_lift', 'park_min', 'park_speed', 'park_edge', 'park_skip', 'park_after', 'park_cancel'];
const machineSchema=/*MACHINE*/{};
const machineDefs={
 bed_x:['Левая граница X','Координата левого края рабочего поля. Может отличаться от минимума хода.'],
 bed_y:['Передняя граница Y','Координата переднего края рабочего поля.'],
 bed_w:['Ширина X','Ширина печатной поверхности. Не включайте область парковки.'],
 bed_d:['Глубина Y','Например, при ходе Y357 и столе 350 укажите 350 мм.'],
 side:['Сторона станции','Корзина и щётка должны находиться за одной стороной стола.',['Сзади +Y','Спереди −Y','Слева −X','Справа +X']],
 edge:['Отступ от стола','Минимальное расстояние от края до парковки и ближайшего края рабочей полосы щётки.'],
 approach:['Порядок движения','Промежуточная точка задаётся ниже. Переход выполняется после подъёма.',['Через X, затем Y','Через Y, затем X','Прямой','Через точку XY']],
 waypoint_x:['Промежуточный X','Укажите промежуточную координату X с учётом хода каретки и кабеля. В примере Voron используется X0 без повторного хоуминга.'],
 waypoint_y:['Промежуточный Y','Используется в режиме Y → X или при проходе через заданную точку.'],
 head_rear:['Назад · +Y','От сопла до заднего края головы. При задней станции допускается 0, если вылет ещё не измерен.'],
 beam:['Учитывать балку','Включите, если при спуске балка может находиться над деталью. Отключайте только при проверенном зазоре.'],
 axis:['Ориентация','Для балки вдоль X измеряйте вылеты по Y, для балки вдоль Y — по X.',['Вдоль X','Вдоль Y']],
 beam_lo:['К минусу оси','Расстояние от сопла до ближней к −Y или −X кромки, включая крепления. Если обе кромки с одной стороны, укажите 0 для противоположной стороны.'],
 beam_hi:['К плюсу оси','Максимальный вылет от сопла в направлении +Y или +X.'],
 beam_z:['Низ балки над соплом','Вертикальный зазор от кончика сопла до самой нижней части балки или крепежа.'],
 sensor:['Датчик / режим','Для сторонних датчиков используйте настроенный в Klipper хоуминг и BED_MESH_CALIBRATE. Специальные команды можно задать макросами.',['Eddy · Tap опционально','Cartographer','Beacon','Voron TAP','BLTouch','CR Touch','Индуктивный','Свои макросы']],
 level:['Выравнивание','После QGL или Z Tilt выполняется повторный G28 Z. Пользовательский макрос сам отвечает за повторный поиск Z.',['QGL','Z Tilt','Без выравнивания','Свой макрос']],
 ref_x:['Точка Tap X','Координата сопла. Должна совпадать с zero_reference_position из bed_mesh.'],
 ref_y:['Точка Tap Y','Проверьте физическую доступность этой точки на столе.']
};
const deviceKeys=Object.keys(machineSchema);
blocks.push(['Принтер',deviceKeys.map(k=>{
 const [title,tip,opts]=machineDefs[k],[v,min,max]=machineSchema[k];tips[k]=tip;if(opts)choices[k]=opts;
 return [k,title,v,min,max,opts?1:.01,opts?'':'мм']
}),'']);
for(const [,rows] of blocks)for(const row of rows){
 if(['bx','by','bmin','bmax','left','right','front','back'].includes(row[0])){row[3]=-1000;row[4]=2000}
 if(['head_l','head_r','head_f'].includes(row[0]))row[4]=500
}
for(const a of layout){
 if(a[2].includes('head_f'))a[2].push('head_rear');
 if(a[2].includes('material'))a[2].splice(a[2].indexOf('material'),1);
 if(a[2].includes('z1_on')){a[1]='Поправка Z по температуре';a[3]='Переименуйте диапазон здесь. Границы, поправку и условия применения можно изменить в разделе «Материалы».'}
}
layout.push(['legacy','Выбор',['material'],''],
 ['machineFields','Оборудование',['sensor','level'],'Пользовательские команды задаются в [print_manager]. Датчик и концевики настраиваются в Klipper.'],
 ['machineFields','Рабочее поле',['bed_x','bed_y','bed_w','bed_d'],'Укажите реальную поверхность для печати без парковки.'],
 ['machineFields','Опорная точка Z',['ref_x','ref_y'],'Должна совпадать с zero_reference_position. Для Beacon проверьте также home_xy_position.'],
 ['measure','Балка портала',['beam','axis','beam_lo','beam_hi','beam_z'],'Вылеты измеряются перпендикулярно балке от оси сопла.'],
 ['measure','Расположение и маршрут',['side','edge','approach','waypoint_x','waypoint_y'],'Для боковой станции продольная ось щётки и корзины — Y.']);
const rowsById=Object.fromEntries(blocks.flatMap(b=>b[1].map(r=>[r[0],r])));
for(const [dest,title,keys,note] of layout){
 const rows=keys.map(k=>rowsById[k]);
 let s=document.createElement('section');
 s.innerHTML='<h2><span>0'+(1+$(dest).children.length)+'</span>'+title+'</h2>';
 for(const [id,title,v,min,max,step,u,hint] of rows){
 let label=document.createElement('div');label.className='row';
 if(/^z[1-5]_/.test(id))label.hidden=true;
 label.innerHTML='<span class="caption"><label for="'+id+'">'+title+(hint?'<small>'+hint+'</small>':'')+'</label><button type="button" class="help" aria-describedby="hint-'+id+'"></button><span class="sr" id="hint-'+id+'">'+tips[id]+'</span></span>'+(choices[id]?'<select id="'+id+'" type="select">'+choices[id].map((s,i)=>'<option value="'+i+'">'+s+'</option>').join('')+'</select>':id==='pattern'?'<select id="pattern"><option value="0">Зигзаг</option><option value="1">Линейная</option><option value="2">Круги</option><option value="3">Волна</option></select>':typeof v==='boolean'?'<input id="'+id+'" type="checkbox">':'<span class="field"><input required type="number" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'"><span class="unit">'+u+'</span></span>');
 bindHelp(label,id,title);const input=label.querySelector(choices[id]||id==='pattern'?'select':'input');input.disabled=true;input.setAttribute('aria-describedby','hint-'+id);s.append(label)}
 if(keys.includes('trim')&&typeof document.createElementNS==='function'){
  const group=document.createElement('div');group.className='plateChoice';
  group.innerHTML='<label for="platePick">Установленная пластина</label><select id="platePick" disabled></select><p class="hint" id="plateInfo"></p><output id="plateZ" aria-live="polite"></output><button type="button" id="plateLibrary">База пластин</button>';
  s.append(group);
  group.querySelector('select').oninput=e=>e.stopPropagation();
  group.querySelector('select').onchange=choosePlate;
  group.querySelector('button').onclick=()=>{go('health');labPanel?.plates()}
 }
 if(keys.includes('z1_on')){
  s.className='bands';
  const panel=document.createElement('div');panel.className='bandTest';
  panel.innerHTML='<label for="ztemp">Проверить без нагрева</label><span><input id="ztemp" type="text" inputmode="decimal" value="262" maxlength="7"> °C</span><output id="zResult" aria-live="polite"></output>';
  const names=document.createElement('div');names.id='rangeNames';s.append(names);s.append(panel)
 }
 if(keys.includes('eddy_temp')){
  const danger=document.createElement('p');danger.id='eddyHeatWarning';danger.className='hint warn';danger.hidden=true;
  danger.setAttribute('role','alert');s.append(danger)
 }
 if(keys.includes('pattern')){let view=document.createElement('div');view.id='brushPreview';s.append(view)}
 let n=document.createElement('p');n.textContent=note;n.className='hint'+(title.startsWith('Заверш')?' warn':'');s.append(n);$(dest).append(s)}
const defaults=Object.fromEntries(blocks.flatMap(b=>b[1].map(r=>[r[0],r[2]])));
const storeKey='kpm.voron350.profile.v1';
const geoKeys=[...deviceKeys,'bx','by','bz','bmin','bmax','left','right','back','front','wz','station_z','clearance','margin','head_l','head_r','head_f','gap'];
/*LIB*/
function enabledBands(v){
 const list=[];
 for(let i=1;i<=5;i++){
  const k='z'+i+'_',lo=v[k+'lo'],hi=v[k+'hi'];
  if(!v[k+'on'])continue;
  if(lo>hi)throw Error('Строка '+i+'. Нижняя граница выше верхней.');
  const other=list.find(b=>lo<=b.hi&&hi>=b.lo);
  if(other)throw Error('Пересекаются диапазоны '+other.i+' и '+i+'.');
  list.push({i,lo,hi,mm:v[k+'mm']})
 }
 return list
}
function bandPreview(){
 try{
  const v=values(),hot=Number(String($('ztemp').value).replace(',','.'));
  if(!Number.isFinite(hot)||hot<180||hot>500)throw Error('Введите температуру 180–500 °C.');
  verifyBook(library,v);
  const pick=selectedProfile(v,hot,result);
  $('zResult').textContent=pick.issue||(v.tap?pick.name+' · Z '+(pick.mm>0?'+':'')+pick.mm.toFixed(3).replace('.',',')+' мм':'Касание выключено · поправка не применяется');
  if(library.mode===1&&!result)$('zResult').textContent+=' · без файла'
 }catch(e){$('zResult').textContent=e.message}
}
$('ztemp').oninput=e=>{e.stopPropagation();bandPreview()};
$('ztemp').onkeydown=e=>{if(e.key==='Enter')e.preventDefault()};
function checkProfile(v){
 if(!v||typeof v!=='object'||Array.isArray(v)||Object.keys(v).length!==Object.keys(defaults).length)
  throw Error('Нужен полный профиль KPM со всеми параметрами.');
 for(const [,rows] of blocks)for(const [k,title,init,min,max,step] of rows){
  const n=v[k];
  if(typeof n!==typeof init||typeof n==='number'&&(!Number.isFinite(n)||n<min||n>max||Math.abs((n-min)/step-Math.round((n-min)/step))>1e-6))
   throw Error('Недопустимое значение поля «'+title+'».');
 }
 if(v.grid_min>v.grid_max)throw Error('Минимум точек больше максимума');
 if(v.window_s>=60*v.soak_min)throw Error('Окно должно быть меньше времени ожидания.');
 if((v.line_mode===5||(v.line_mode>=1&&v.line_mode<=4&&v.line_prime))&&!v.hotwipe)throw Error('Для корзины нужна горячая протирка.');
 if(v.line_width<v.line_height)throw Error('Ширина линии меньше высоты.');

 enabledBands(v);
 if(v.sensor<=2&&v.tap&&(v.ref_x<v.bed_x||v.ref_x>v.bed_x+v.bed_w||v.ref_y<v.bed_y||v.ref_y>v.bed_y+v.bed_d))throw Error('Точка Tap вне стола.');
 if(!station(v))
  throw Error('Проверьте границы корзины, отступы щётки и высоту перехода.');
 if(v.warm_pct>v.clean_pct)throw Error('Преднагрев выше температуры предочистки.');
 if(v.park&&v.park_mode===3&&live?.machine?.lo&&[v.park_x,v.park_y].some((x,i)=>x<live.machine.lo[i]||x>live.machine.hi[i]))throw Error('Парковка вне хода принтера.');
 if(v.finish&&!measured(v))throw Error('Задайте габариты головы.');
 if(v.finish&&!outside(v))throw Error('Станция должна быть за выбранным краем.');
 if(v.sensor>2&&v.tap)throw Error('Отключите касание для этого датчика.');
 if(v.tap&&v.sensor===1&&v.second>147)throw Error('Cartographer Touch · задайте до 147 °C.');
 if(typeof live!=='undefined'&&live?.machine?.lo&&[v.station_z,v.bz].some(z=>z<live.machine.lo[2]||z>live.machine.hi[2]))throw Error('Высота корзины или перехода вне хода Z.');
 if(v.tap&&!v.double)throw Error('Для Tap нужна двойная очистка.');
 if(!v.end_hot&&v.end_second>v.first)throw Error('Вторая температура завершения выше первой');
 if(typeof live!=='undefined'&&Math.max(v.end_second,v.end_hot?0:v.first)>=live?.machine?.setup?.max_temp)throw Error('Температура завершения должна быть ниже max_temp хотэнда.');
 return Object.fromEntries(Object.keys(defaults).map(k=>[k,v[k]]))
}
function values(){
 return checkProfile(Object.fromEntries(Object.keys(defaults).map(k=>[k,$(k).type==='checkbox'?$(k).checked:(choices[k]||k==='pattern')?Number($(k).value):$(k).valueAsNumber])))
}
function pack(settings,b=null){
 return JSON.stringify({format:'KPM',schema:1,catalog:b&&verifyBook(b,settings),settings:checkProfile(settings)},null,2)
}
function unpack(text,onLegacy=()=>{}){
 const d=JSON.parse(text.replace(/^\uFEFF/,''));
 if(!d||typeof d!=='object'||('format' in d&&(d.format!=='KPM'||d.schema!==1)))throw Error('Неизвестный формат или версия профиля.');
 const v=d.settings??d;
 if(v&&typeof v==='object'){v.station_z??=v.clearance;v.clean2_pct??=0;v.eddy_temp??=v.second;v.end_hot??=true;v.end_second??=v.second}
 if(v&&typeof v==='object'&&!deviceKeys.some(k=>k in v))for(const k of deviceKeys)v[k]=defaults[k];
 if(v&&typeof v==='object'&&!extraKeys.some(k=>k in v))for(const k of extraKeys)v[k]=defaults[k];
 if(v&&typeof v==='object')for(const k of [...parkKeys,'line_prime','line_passes','line_log'])if(!(k in v))v[k]=defaults[k];
 if(v&&typeof v==='object'&&!['grid_min','grid_max','local_tap'].some(k=>k in v))Object.assign(v,{grid_min:5,grid_max:15,local_tap:false});
 if(v&&typeof v==='object'&&!bandRows.some(([k])=>k in v))for(const [k,,init] of bandRows)v[k]=init;
 if(v&&typeof v==='object'&&!('pattern' in v))v.pattern=0;
 if(v&&typeof v==='object')delete v.head_b;
 if(v&&typeof v==='object'&&('beam_min' in v||'beam_max' in v)){
  delete v.beam_min;delete v.beam_max;v.finish=false;
  onLegacy('Параметры балки удалены. Очистка после печати выключена.');
 }
 const clean=checkProfile(v);
 if(d.catalog)imported.set(clean,verifyBook(d.catalog,clean));
 return clean
}
let localMessage='',localState={revision:0,settings:defaults,stage:'Локальный профиль',samples:[]};
if(demo){
 $('save').textContent='Сохранить локально';
 $('where').textContent='Настройки сохраняются в этом браузере для текущего файла. Для переноса на принтер экспортируйте JSON.';
 $('authPanel').hidden=true;
 try{
  const data=localStorage.getItem(storeKey);
  if(data!==null){localState.settings=unpack(data,msg=>localMessage=msg);localState.catalog=imported.get(localState.settings);localMessage||='Загружены локальные настройки'}
  else localMessage='Заводские значения · локальный режим'
 }catch(e){localMessage='Не удалось прочитать локальный профиль. Доступен импорт JSON.'}
}
function stageSettings(v,action,note=''){
 if(!online||busy||saving||!orig||orig.revision!==live.revision)throw Error('Обновите настройки, когда принтер будет свободен.');
 const changed=Object.keys(defaults).filter(k=>orig.settings[k]!==v[k]);
 const disable=!demo&&v.finish&&geoKeys.some(k=>orig.settings[k]!==v[k]);
 const warning=note?'\n'+note:disable?'\nИзменилась геометрия. Очистка после печати будет выключена до повторной проверки.':'';
 if(!uiConfirm(action+'?\nИзменений относительно сохранённых настроек: '+changed.length+'. Текущие поля будут заменены. Для применения нажмите «Сохранить».'+warning))return;
 const draft={...v};if(disable)draft.finish=false;
 const before=orig;
 const original=originalBook;fill({...before,settings:draft,catalog:imported.get(v)});orig=before;originalBook=original;
 dirty=JSON.stringify(library)!==originalBook||Object.keys(defaults).some(k=>draft[k]!==orig.settings[k]);
 go('prefs');$('profileNote').textContent=(dirty?'Проверьте поля и сохраните изменения.':'Значения совпадают с сохранёнными.')+warning;
 $('msg').textContent=dirty?'Изменения не сохранены':'Изменений нет';lock()
}
$('toJson').onclick=()=>{
 try{
  const url=URL.createObjectURL(new Blob([pack(values(),library)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='KPM-settings.json';
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  $('profileNote').textContent='Экспортированы текущие поля. Сохранённые настройки не менялись.'
 }catch(e){uiAlert(e.message)}
};
$('fromJson').onclick=()=>$('jsonFile').click();
$('jsonFile').onchange=async()=>{
 const file=$('jsonFile').files[0];$('jsonFile').value='';
 if(!file)return;
 try{
  if(file.size>1048576)throw Error('Файл профиля превышает 1 МБ.');
  let note='';const profile=unpack(await file.text(),msg=>note=msg);
  stageSettings(profile,'Загрузить настройки из '+file.name,note)
 }catch(e){uiAlert('Импорт отменён. '+e.message)}
};
$('factory').onclick=()=>{try{stageSettings(defaults,'Восстановить заводские значения KPM')}catch(e){uiAlert(e.message)}};

const roles=['nevermore','evenmore','exhaust'];
const fanFields=()=>Object.fromEntries(roles.map(k=>[k,$('fan_'+k).value||'']));
let fanStamp='';
function fillFans(v){
 const names=v.fan_names||[], map=v.fan_map||{};
 $('fanNote').textContent=demo?'Список доступен при подключении к принтеру.':!names.length?'В Klipper нет доступных fan_generic.':'Каждую роль можно отключить. Один вентилятор на одну роль.';
 for(const k of roles){
  const el=$('fan_'+k),name=map[k]||'',tag=JSON.stringify([names,name]);
  if(el.fanTag!==tag){
   el.innerHTML='';
   for(const n of ['',...names,...(name&&!names.includes(name)?[name]:[])]){
    const opt=node('option',n?(names.includes(n)?n:n+' · недоступен'):'Не назначен');
    opt.value=n;el.append(opt)
   }
   el.fanTag=tag
  }
  el.value=name;
  el.oninput=e=>{e.stopPropagation();changeBook()}
 }
 fanStamp=JSON.stringify(fanFields())
}
function fill(v){orig=v;fillFans(v);setBook(v.catalog,v.settings);dirty=false;for(const k in defaults){let e=$(k);if(e.type==='checkbox')e.checked=v.settings[k];else e.value=v.settings[k]}}
const dims=geoKeys;
let result=null,task=null;
function readField(k){const e=$(k);return e.type==='checkbox'?e.checked:(choices[k]||k==='pattern'?Number(e.value):e.valueAsNumber)}
function draftGeometry(){return Object.fromEntries(dims.map(k=>[k,readField(k)]))}
function shape(){
 const p=draftGeometry();
 if(!dims.every(k=>typeof p[k]==='boolean'||Number.isFinite(p[k]))||!station(p))throw Error('Проверьте геометрию станции.');
 if(!outside(p))throw Error('Проверьте сторону и отступ от рабочего поля.');
 return p
}
function nextStep(){
 const selected=$('localFile').files?.length||$('remoteFile').value;
 let problem='';
 try{shape()}catch(e){problem=e.message}
 $('analyze').disabled=!task&&(!selected||!!problem);
 $('nextStep').textContent=task?'Идёт проверка файла…':problem||(
 result?'Проверка завершена. При печати KPM повторит расчёт по сохранённым настройкам.':
 !measured(draftGeometry())?'Можно проверить карту и линию. Для разрешения спуска введите габариты головы.':
 !selected?'Габариты заполнены. Выберите файл .gcode в этом блоке.':
 'Файл выбран. Нажмите «Проверить без печати». Расчёт использует текущие поля, сохранять их для проверки не нужно.');
 $('nextStep').style.color=problem?'var(--warning)':'var(--good)';
}
function clearFile(){if($('auditReport'))$('auditReport').textContent='';
 if(task)task.abort();
 result=null;$('report').textContent='';$('backLive').hidden=true;
 if(orig)preview()
}
$('backLive').onclick=clearFile;
$('localFile').onchange=()=>{$('remoteFile').value='';clearFile()};
$('remoteFile').onchange=()=>{$('localFile').value='';clearFile()};
$('listFiles').hidden=$('remoteFile').hidden=demo;
$('listFiles').onclick=async()=>{
 clearFile();$('listFiles').disabled=true;
 try{
  const files=(await request('/server/files/list?root=gcodes')).filter(f=>/\.(gcode|gco|g)$/i.test(f.path)).sort((a,b)=>b.modified-a.modified);
  $('remoteFile').replaceChildren(new Option(files.length?'Выберите файл Mainsail':'Нет файлов',''));
  for(const f of files)$('remoteFile').add(new Option(f.path,f.path));
  $('report').textContent='Файлов в Mainsail · '+files.length
 }catch(e){$('report').textContent='Не удалось получить список · '+e.message}
 finally{$('listFiles').disabled=false;nextStep()}
};
$('analyze').onclick=async()=>{
 if(task){task.abort();return}
 clearFile();
 const file=$('localFile').files[0],remote=$('remoteFile').value;
 let current=new AbortController();task=current;
 const audit=workshop?.audit();$('auditReport').textContent='';
 try{
  if(!file&&!remote)throw Error('Выберите G-код для проверки');
  const p=shape(),snapshot=JSON.stringify(p);
  $('analyze').textContent='Отменить проверку';nextStep();$('report').textContent='Чтение файла…';
  let stream;
  if(file)stream=file.stream();
  else{
   const path=remote.split('/');
   if(path.some(v=>!v||v==='..'||v==='.'||v.includes('\\')))throw Error('Недопустимый путь');
   const resp=await fetch('/server/files/gcodes/'+path.map(encodeURIComponent).join('/'),{headers:key?{'X-Api-Key':key}:{},cache:'no-store',redirect:'error',signal:current.signal});
   if(!resp.ok)throw Error('Не удалось получить файл · HTTP '+resp.status);
   stream=resp.body
  }
  const outline=outlineReader();
  const r=await inspect(stream,p,current.signal,b=>{$('report').textContent='Проверено '+(b/1048576).toFixed(1)+' МБ'},{read(line){audit?.read(line);if(!outline.done())outline.read(line)}});
  if(current.signal.aborted)return;
  if(snapshot!==JSON.stringify(shape()))throw Error('Геометрия изменилась. Повторите проверку.');
  result={...r,outline:outline.shape(),snapshot,name:file?file.name:remote};$('backLive').hidden=false;
  $('report').textContent=result.name+' · '+r.reason+' · проверено участков '+r.count;
  preview()
 }catch(e){$('report').textContent=current.signal.aborted?'Проверка отменена':'Проверка не выполнена · '+e.message}
 finally{if(audit&&!current.signal.aborted)$('auditReport').textContent=audit.report();task=null;$('analyze').textContent='Проверить без печати';nextStep()}
};

/*BEDMAP*/
/*DASH*/
function brushPoints(mode,n,w,d){
 const pts=[],y=d/2;
 if(mode===0)for(let i=0;i<=2*n;i++)pts.push([w*i/(2*n),i%2?d:0]);
 if(mode===1)for(let i=0;i<=n;i++)pts.push([i%2?w:0,y]);
 if(mode===2){
  const r=Math.min(y,w/(2*n));pts.push([0,y-r]);
  for(let i=0;i<n;i++)for(let j=0;j<=24;j++){
   const t=Math.PI*j/12;pts.push([w*(i+.5)/n+r*Math.sin(t),y-r*Math.cos(t)])
  }
  pts.push([w,y-r])
 }
 if(mode===3)for(let i=0;i<=24*n;i++)pts.push([w*i/(24*n),y-y*Math.cos(Math.PI*i/12)]);
 return pts
}
function drawBrush(num){
 const view=$('brushPreview'),mode=Number($('pattern').value),n=num('cycles'),vertical=num('side')>=2,w=(vertical?num('back')-num('front'):num('right')-num('left'))-2*num('margin'),d=vertical?num('right')-num('left'):num('back')-num('front');
 if(!(w>0&&d>0&&Number.isInteger(n)&&n>=1&&n<=8&&mode>=0&&mode<=3)){view.textContent='Проверьте границы щётки и число циклов.';return}
 const pts=wearPath(brushPoints(mode,n,w,d),d),scale=Math.min(300/w,68/d),ox=(320-w*scale)/2,oy=(88-d*scale)/2;
 const length=pts.slice(1).reduce((s,[x,y],i)=>s+Math.hypot(x-pts[i][0],y-pts[i][1]),0);
 view.innerHTML='<svg viewBox="0 0 320 88" aria-label="Вид сверху, начало отмечено точкой" role="img"><rect x="'+ox+'" y="'+oy+'" width="'+w*scale+'" height="'+d*scale+'" fill="#7796ad22" stroke="var(--edge)"/><polyline fill="none" stroke="var(--good)" stroke-width="2" points="'+pts.map(([x,y])=>[ox+x*scale,oy+y*scale].join(',')).join(' ')+'"/><circle cx="'+ox+'" cy="'+(oy+pts[0][1]*scale)+'" r="3.5" fill="var(--warning)"/></svg><div class="hint">Старт отмечен точкой · путь '+length.toFixed(1)+' мм'+(mode===2?' · Ø '+Math.min(d,w/n).toFixed(2)+' мм':'')+'</div>';
}

const heatRisk='Внимание! Eddy Tap выше 180 °C может повредить PEI. Подтекание пластика может исказить ноль Z. Проверьте поправку Z.';
function highEddy(v,book){
 return Math.max(v.eddy_temp,...(book?.rows||[]).filter(r=>!r.simple).map(r=>r.tap))
}
function preview(){
 bandPreview();showLog();
 const n=readField,h=live?.source||260,sel=selectedProfile({tap:n('tap'),trim:n('trim'),sensor:n('sensor'),eddy_temp:n('eddy_temp')},h,result),profileTap=sel.item&&!sel.item.simple?sel.item.tap:null,t=profileTap!=null&&profileTap<=160?profileTap:n('second'),contact=!n('sensor')&&n('tap')?(sel.temp??profileTap??n('eddy_temp')):t,w=Math.round(h*n('warm_pct')/100),c=Math.round(h*n('clean_pct')/100);
 const warning=$('eddyHeatWarning');
 if(warning){
  warning.hidden=!!n('sensor')||!(n('eddy_temp')>180||contact>180);
  warning.textContent=warning.hidden?'':translate(heatRisk)
 }
 drawPlan(n);drawBrush(n);nextStep();drawMachine();renderBedMap();
 $('summary').textContent=choices.sensor[n('sensor')]+' · '+choices.level[n('level')]+(n('sensor')?(n('tap')?(n('sensor')===1?' · Touch':' · Contact'):''):' · '+(n('tap')?'Tap → ':'')+(n('rapid')?'Rapid Scan':'Scan'));
 showPlates(h,sel);
 const name=sel.name;
 $('pickNote').textContent=sel.issue||'Пример для '+h+' °C · '+name+' · Z '+sel.mm.toFixed(3)+' мм';
 $('printSummary').textContent='Профиль · '+name+' · '+($('air').checked?'Управление фильтрами включено':'Фильтры под управлением принтера');
 $('lineSummary').textContent='Продувка · '+(choices.line_mode[n('line_mode')]||'Выключена');
 $('endSummary').textContent='Ретракт '+n('retract')+' мм · '+($('finish').checked?'Очистка '+(n('end_hot')?'при температуре печати':n('first')+' °C')+' → '+n('end_second')+' °C':'Очистка выключена');
 $('lastTap').textContent=live?.samples?.length?'Последняя серия Tap, мм · '+live.samples.map(x=>x.toFixed(4)).join(' / '):'Нет измерений Tap';
 if(n('park'))$('endSummary').textContent+=' · '+(language==='en'?'Parking':'Парковка')+' · '+($('park_mode').selectedOptions?.[0]?.textContent||choices.park_mode[n('park_mode')]||'');
 $('routeState').textContent=!$('finish').checked?'Очистка выключена':demo?'Очистка включена в профиле':live?.route?.reason||'Ожидание файла';
 const warm=Math.min(t,Math.max(100,w)),clean=Math.min(h,Math.max(t+10,c)),secondClean=Math.min(h,Math.max(t,Math.round(h*n('clean2_pct')/100)));
 $('sourceLabel').textContent=live?.source?'Последний EXTRUDER':'Пример · первый слой';
 const deg=v=>Number.isFinite(v)?v+' °C':'—';
 $('sourceTemp').textContent=deg(h);$('warmView').textContent=deg(warm);$('cleanView').textContent=$('double').checked?deg(clean):'Выкл.';$('secondCleanView').textContent=$('double').checked?deg(secondClean):'Выкл.';$('tapView').textContent=$('double').checked?deg(contact):'Выкл.';
 $('calc').textContent=(clean!==c||warm!==w?'Применено ограничение. ':'')+'Оба прохода до 100 % температуры первого слоя. Перед касанием KPM ждёт достижения температуры измерения.';
}
function markChanges(){
 const pages={machineFields:'machine',grid:'prep',printFields:'printing',endFields:'ending',measure:'geometry',wipeFields:'brush',profiles:'materials',advanced:'prefs'};
 const edited=new Set();if(fanStamp&&JSON.stringify(fanFields())!==fanStamp)edited.add('machine');if(library&&JSON.stringify(library)!==originalBook){edited.add('materials');if(originalBook&&library.mode!==JSON.parse(originalBook).mode)edited.add('printing')}
 if(dirty&&orig)for(const [dest,,keys] of layout){
  if(keys.some(k=>{
   const e=$(k),value=e.type==='checkbox'?e.checked:(choices[k]||k==='pattern'?Number(e.value):e.valueAsNumber);
   return value!==orig.settings[k]
  }))edited.add(pages[dest])
 }
 for(const b of document.querySelectorAll('[data-tab]')){
  const changed=edited.has(b.dataset.tab);
  b.setAttribute('data-edited',changed?'yes':'no');
  b.setAttribute('aria-label',b.textContent.trim()+(changed?' · есть несохранённые изменения':''))
 }
}
function profileFooter(){
 const bar=$('profileBar');
 if(!bar)return;
 const separate=['lighting','sound','health','eddy','studio'].some(id=>!$(id).hidden);
 bar.hidden=separate&&online&&!dirty&&!saving;
 bar.setAttribute('data-reminder',String(separate&&dirty));
}
function lock(){profileFooter();eddyPanel?.visibility();wizardLock();if(orig)preview();markChanges();let locked=!online||busy||saving;$('toJson').disabled=!orig||saving;
 $('factory').disabled=$('fromJson').disabled=locked;
 for(const k in defaults)$(k).disabled=locked;
 $('first').disabled=locked||$('end_hot').checked;
 for(const k of roles)$('fan_'+k).disabled=locked||demo;
 for(const x of document.querySelectorAll('#rangeNames input,#rangeNames button,#catalogRows input,#catalogRows button,#pick,#addMat,#addBand'))x.disabled=locked;
 $('useLimits').disabled=locked||!live?.machine?.lo;$('useRef').disabled=locked||!live?.machine?.ref;
 $('double').disabled=locked||$('tap').checked;$('save').disabled=locked||!dirty||orig?.revision!==live?.revision;$('undo').disabled=!dirty||saving}
async function request(path,script,timeout=6000){
 let headers=key?{'X-Api-Key':key}:{};
 let opts={headers,cache:'no-store',redirect:'error',signal:AbortSignal.timeout(timeout)};
 if(script){headers['Content-Type']='application/json';opts.method='POST';opts.body=JSON.stringify({script})}
 let r=await fetch(path,opts), j=await r.json();if(!r.ok||j.error)throw Error(j.error?.message||r.status);return j.result}
let loading=false;
async function sync(){
 if(loading)return;loading=true;
 try{
 let s=demo?{print_manager:localState}:(await request('/printer/objects/query?print_manager&extruder&heater_bed&print_stats')).status;
 let p=s.print_manager;if(!p?.settings)throw Error('Модуль print_manager не загружен');
 if(!['0.10.0','0.10.1','0.11.0','0.12.0','0.12.1','0.13.0','0.13.1','0.13.2','0.14.0','0.14.1','0.14.2','0.15.0','0.16.0','0.16.1','0.16.2','0.17.0','0.18.0','0.19.0','0.19.1','0.19.2','0.19.3','0.20.0','0.21.0','0.22.0'].includes(p.version)&&!demo)throw Error('Для этой панели обновите Python-модуль KPM до версии 0.22.0');
 if(!['0.15.0','0.16.0','0.16.1','0.16.2','0.17.0','0.18.0','0.19.0','0.19.1','0.19.2','0.19.3','0.20.0','0.21.0','0.22.0'].includes(p.version)){p.settings.station_z??=p.settings.clearance;p.settings.clean2_pct??=0;p.settings.eddy_temp??=p.settings.second;p.settings.end_hot??=true;p.settings.end_second??=p.settings.second}
 if(!['0.18.0','0.19.0','0.19.1','0.19.2','0.19.3','0.20.0','0.21.0','0.22.0'].includes(p.version)&&!demo){
  for(const k of ['line_prime','line_passes','line_log'])p.settings[k]=defaults[k];
 }
 for(const k of parkKeys)p.settings[k]??=defaults[k];
 mapJob=s.print_stats||{};
 live=p;online=true;
 renderWarmup($('warmChart'),p.lab);printState=s.print_stats?.state;busy=p.busy||['printing','paused'].includes(printState);
 if(!dirty)fill(p);
 eddyPanel?.data(s);
 $('net').textContent=demo?'Локально · без принтера':'Moonraker подключён';
 $('stage').textContent=p.stage;
 for(let [id,v,u,n] of [['noz',s.extruder?.temperature,' °C',1],['bed',s.heater_bed?.temperature,' °C',1],['pending',p.pending,' мм',1],['offset',p.offset,' мм',3]])$(id).textContent=v==null?'—':v.toFixed(n)+u;
 $('error').textContent=p.last||'';
 $('net').className=demo?'offline':'connected';
 if(p.samples.length)$('stage').title=p.samples.join(' / ');
 $('msg').textContent=demo?(dirty?'Есть несохранённые изменения':localMessage):busy?'Печать или цикл KPM · настройки заблокированы':dirty?(orig.revision!==live.revision?'Настройки изменились. Нажмите «Отменить» для обновления.':'Есть изменения'):'Параметры принтера · версия '+p.revision;
 }catch(e){online=false;$('net').className='disconnected';$('net').textContent='Нет связи';$('msg').textContent='Проверьте Moonraker и доступ';$('error').textContent=e.message}
 finally{loading=false;lock();sounds?.sync();lights?.sync();eddyPanel?.sync();labPanel?.sync();workshop?.sync()}}
$('controls').oninput=()=>{if(readField('sensor')>2)$('tap').checked=false;if($('tap').checked)$('double').checked=true;if(!result&&!task)$('report').textContent='';dirty=true;$('msg').textContent=demo?'Изменения не сохранены':'Есть изменения';lock()};
$('undo').onclick=()=>{$('profileNote').textContent='';fill(live);lock();sync()};
$('connect').onclick=()=>{key=$('key').value;$('key').value='';sync()};
$('form').onsubmit=async ev=>{
 ev.preventDefault();if($('save').disabled)return;
 let settings;
 try{settings=values();verifyBook(library,settings)}catch(e){uiAlert(e.message);return}
 const hottest=highEddy(settings,library);
 if(!settings.sensor&&hottest>=live?.machine?.setup?.max_temp)return uiAlert('Температура Eddy Tap должна быть ниже max_temp хотэнда.');
 if(!settings.sensor&&hottest>180&&(settings.eddy_temp!==orig.settings.eddy_temp||settings.tap!==orig.settings.tap||settings.sensor!==orig.settings.sensor||JSON.stringify(library)!==originalBook)){
  if(!uiConfirm(translate(heatRisk)+'\n'+hottest+' °C · '+translate('Сохранить настройки?')))return
 }
 if(demo){
  try{
   localStorage.setItem(storeKey,pack(settings,library));
   localState={...localState,settings,catalog:copyBook(library),revision:localState.revision+1};
   localMessage='Сохранено в этом браузере';dirty=false;$('profileNote').textContent='';
   await sync()
  }catch(e){uiAlert('Браузер не разрешил локальное сохранение. Используйте «Экспорт JSON».')}
  return
 }
 const v=Object.fromEntries(Object.entries(settings).map(([k,x])=>[k,Number(x)]));
 if(geoKeys.some(k=>settings[k]!==orig.settings[k])&&v.finish)return uiAlert('Отключите очистку после печати, сохраните координаты и проверьте маршрут.');
 if(!['0.18.0','0.19.0','0.19.1','0.19.2','0.19.3','0.20.0','0.21.0','0.22.0'].includes(live.version)&&['line_prime','line_passes','line_log'].some(k=>settings[k]!==orig.settings[k]))return uiAlert('Для этой панели обновите Python-модуль KPM до версии 0.22.0');
 if(parkKeys.some(k=>settings[k]!==orig.settings[k])){
  if(!['0.21.0','0.22.0'].includes(live.version))return uiAlert('Для этой панели обновите Python-модуль KPM до версии 0.22.0');
  if(v.park&&!uiConfirm('Проверены высота, координаты и маршрут парковки?'))return;
 }
 if(v.line_mode&&(v.line_mode!==orig.settings.line_mode||v.line_prime!==orig.settings.line_prime||v.line_passes!==orig.settings.line_passes)&&!uiConfirm('Проверены высота первого слоя, свободная трасса и координаты продувки?'))return;
 if(v.air&&!orig.settings.air&&!uiConfirm('Проверены имена fan_generic и скорости фильтров?'))return;
 if(v.tap&&(!orig.settings.tap||v.sensor!==orig.settings.sensor)&&!uiConfirm('Датчик откалиброван, касание и поправка Z проверены для этого датчика?'))return;
 if((v.station_z<v.clearance||v.bz<=0)&&geoKeys.some(k=>settings[k]!==orig.settings[k])&&!uiConfirm('Проверен зазор по всему пути от корзины до щётки, включая бортик и поправку карты?'))return;
 if(v.finish&&!orig.settings.finish&&!uiConfirm('Габариты проверены, печать идёт по слоям, по пути к корзине нет других препятствий?'))return;
 const fans=fanFields(),fanChanged=JSON.stringify(fans)!==fanStamp;
 const used=Object.values(fans).filter(Boolean);
 if(new Set(used).size!==used.length)return uiAlert('Один вентилятор нельзя назначить дважды.');
 if(fanChanged&&used.some(n=>!live.fan_names?.includes(n)))return uiAlert('Замените недоступный вентилятор или отключите роль.');
 if(fanChanged&&v.air&&orig.settings.air&&!uiConfirm('Проверены имена fan_generic и скорости фильтров?'))return;
 const fanArg=fanChanged?' FANS='+Array.from(new TextEncoder().encode(JSON.stringify(fans)),x=>x.toString(16).padStart(2,'0')).join(''):'';
 const bookChanged=JSON.stringify(library)!==originalBook;
 if(!fanChanged&&!bookChanged&&!Object.entries(v).some(([k,x])=>x!==Number(orig.settings[k]))){dirty=false;lock();return}
 saving=true;lock();
 try{await request('/printer/gcode/script','KPM_SET REV='+orig.revision+' '+Object.entries(v).filter(([k,x])=>x!==Number(orig.settings[k])).map(([k,x])=>k.toUpperCase()+'='+x).join(' ')+fanArg+(bookChanged?' CATALOG='+encodedBook():''));dirty=false;$('profileNote').textContent=''}
 catch(e){uiAlert('Не удалось подтвердить сохранение. '+e.message)}
 finally{saving=false;await sync();lock()}};
function go(id){
 if(!document.querySelector('[data-page][id="'+id+'"]'))id='home';
 dismiss();
 for(const node of document.querySelectorAll('[data-page]'))node.hidden=node.id!==id;
 for(const b of document.querySelectorAll('[data-tab]'))b.setAttribute('aria-current',b.dataset.tab===id?'page':'false');
 mapHome=id==="home";renderBedMap();
 if(id==="printing"&&orig)preview();
 profileFooter();workshop?.page(id);sounds?.page(id);lights?.page(id);eddyPanel?.page(id);labPanel?.page(id);
 window.scrollTo(0,0)
}
$('prefs').append($('authPanel'));
for(const b of document.querySelectorAll('[data-tab],[data-link]'))b.onclick=()=>go(b.dataset.tab||b.dataset.link);
for(const [cmd,label] of [
 ['KPM_Z_PREVIEW EXTRUDER=240 MATERIAL=PETG','Проверить PETG для автоматического профиля'],
 ['KPM_Z_PREVIEW EXTRUDER=262 MATERIAL=ABS','Проверить поправку Z без нагрева и движения'],
 ['KPM_SKIP_SOAK','Пропустить выдержку один раз до следующего старта'],
 ['KPM_SERVICE_RESET PART=BRUSH','Сброс после замены щётки'],
 ['KPM_SERVICE_RESET PART=FILTER','Сброс после замены фильтров'],
 ['KPM_SERVICE_RESET PART=BUCKET','Сброс после очистки корзины'],
 ['KPM_CHECK','Проверить конфигурацию без движения'],
 ['KPM_STATUS','Получить состояние KPM'],
 ['KPM_DRY_RUN','Пройти маршрут на высоте перехода, без нагрева и контакта'],
 ['CLEAN_NOZZLE TEST_Z=5','Пройти щётку на Z5 при проверенном зазоре'],
 ['KPM_PREPARE EXTRUDER=260','Двойная очистка с нагревом для профиля 260 °C'],
 ['KPM_TAP_TEST EXTRUDER=260','После QGL и калибровки Tap проверить три касания с нагревом'],
 ['KPM_RESET_RETRACT','Забыть записанный ретракт после ручной подачи']
]){
 const row=document.createElement('div'),b=document.createElement('button'),l=document.createElement('span');
 row.className='row';b.textContent=cmd;l.textContent=label;
 b.onclick=async()=>{try{await navigator.clipboard.writeText(cmd);$('copied').textContent='Скопировано · '+cmd}catch{$('copied').textContent='Скопируйте вручную — '+cmd}};
 row.append(l,b);$('commands').append(row)
}
/*WIZARD*/
/*SOUND*/
/*LIGHTING*/
let eddyPanel=null,labPanel=null;
/*STUDIO*/
function renderWarmup(node,lab){
 const d=lab?.drift, points=lab?.progress||[], en=language==='en', t=(ru,eng)=>en?eng:ru;
 if(!node)return;
 node.hidden=!d?.state;
 if(node.hidden){node.innerHTML='';return}
 const names={window:t('Набор измерений','Sampling'),span:t('Размах выше допуска','Range above limit'),rate:t('Дрейф выше допуска','Drift above limit'),bed:t('Ожидание стола','Waiting for bed'),ready:t('Z стабилен','Z stable'),error:t('Проверка прервана','Check interrupted')};
 const clock=s=>s==null?'—':Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
 const end=points.at(-1)?.[0]||0, unit=t(' мкм',' µm'), per=unit+t('/мин','/min');
 let html='<h3>'+t('Интеллектуальный прогрев','Smart warm-up')+' · '+names[d.state]+'</h3>';
 const metric=(label,v)=>'<div><small>'+label+'</small><strong>'+v+'</strong></div>';
 html+='<div class="warmMetrics">'+metric(t('Прошло','Elapsed'),clock(end))+
 metric(t('Дрейф Z','Z drift'),d.rate==null?'—':d.rate.toFixed(2)+per)+
 metric(t('Размах','Range'),d.span==null?'—':(1000*d.span).toFixed(2)+unit)+
 metric(t('Осталось ≈','Remaining ≈'),clock(d.eta))+'</div>';
 if(points.length){
  const values=points.map(v=>1000*(v[1]-points[0][1])),lo=Math.floor(Math.min(-1,...values)),hi=Math.ceil(Math.max(1,...values));
  const x=s=>65+510*s/Math.max(1,end),y=v=>14+112*(hi-v)/(hi-lo),start=x(Math.max(0,end-d.window));
  const label=t('ΔZ от первого замера, мкм','ΔZ since first sample, µm');
  html+='<svg class="warmPlot" role="img" aria-label="'+label+'" viewBox="0 0 640 164"><rect x="'+start+'" y="14" width="'+(575-start)+'" height="112" fill="var(--accent)" opacity=".09"/>';
  for(const v of [hi,0,lo])html+='<path stroke="var(--line)" d="M65 '+y(v)+' H575"/><text x="55" y="'+(y(v)+5)+'" text-anchor="end">'+v+'</text>';
  for(const sec of end>=6?[0,end/2,end]:[0])html+='<text x="'+x(sec)+'" y="151" text-anchor="middle">'+clock(sec)+'</text>';
  html+='<polyline stroke="var(--accent)" stroke-width="2.5" fill="none" points="'+points.map(([s],i)=>x(s)+','+y(values[i])).join(' ')+'"/><circle cx="'+x(end)+'" cy="'+y(values.at(-1))+'" r="4" fill="var(--accent)"/></svg>';
  html+='<small>'+label+' · '+t('выделено окно ','shaded window ')+Number(d.window)+t(' с',' s')+' · '+Number(d.count)+t(' замеров',' samples')+'</small>';
 }
 if(!['ready','error'].includes(d.state))html+='<p>'+t('Прогноз до конца проверки Z, если показания больше не изменятся.','Time left for the Z check if readings stay flat.')+'</p>';
 node.innerHTML=html
}
/*LAB*/
/*EDDY*/
if(typeof ResizeObserver==='function'){const bar=document.querySelector('main>header');if(bar)new ResizeObserver(()=>document.documentElement.style.setProperty('--sticky-top',Math.ceil(bar.getBoundingClientRect().height)+'px')).observe(bar)}
go('home');
setupLanguage();

sync();if(!demo)setInterval(()=>{if(!saving)sync()},4000)
