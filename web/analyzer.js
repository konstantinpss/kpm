function work(p){return [p.bed_x,p.bed_y,p.bed_x+p.bed_w,p.bed_y+p.bed_d]}
function measured(p){return Math.min(p.head_l,p.head_r,p.head_f)>0&&(!p.side||p.head_rear>0)&&(!p.beam||p.beam_lo+p.beam_hi>0)}
function outside(p){
 const [x,y,u,v]=work(p),g=p.edge;
 return [Math.min(p.front,p.by)>=v+g,Math.max(p.back,p.by)<=y-g,Math.max(p.right,p.bx)<=x-g,Math.min(p.left,p.bx)>=u+g][p.side]
}
function station(p){
 const [a,b,pos]=p.side>=2?[p.front,p.back,p.by]:[p.left,p.right,p.bx];
 return p.bmin<=pos&&pos<=p.bmax&&p.bmin<p.bmax&&(p.bmax<a||p.bmin>b)&&b-a>2*p.margin&&p.front<p.back&&p.left<p.right&&p.station_z<=p.clearance&&((p.station_z===p.clearance&&p.bz>0)||outside(p))&&Math.max(p.bz,p.wz)+2<p.clearance
}
function sweep(p){
 const g=p.gap+.01,dx=p.side>=2?0:p.margin,dy=p.side>=2?p.margin:0;
 const x=Math.min(p.bx,p.left+dx),y=Math.min(p.by,p.front+dy),u=Math.max(p.bx,p.right-dx),v=Math.max(p.by,p.back-dy);
 return {head:[x-p.head_l-g,y-p.head_f-g,u+p.head_r+g,v+p.head_rear+g],
 beam:[(p.axis?x:y)-p.beam_lo-g,(p.axis?u:v)+p.beam_hi+g],enabled:p.beam,axis:p.axis,floor:Math.min(p.station_z,p.wz)+p.beam_z-g}
}
function clash(zone,a,b,c,d,z){
 const {head:[x,y,u,v],beam:[lo,hi],enabled,axis,floor}=zone;
 if(a<=u&&c>=x&&b<=v&&d>=y)return 'голова';
 if(enabled&&z>=floor&&(axis?a:b)<=hi&&(axis?c:d)>=lo)return 'балка';
 return ''
}
async function inspect(stream,p,signal,progress,audit=null){
 const pass=new Set('M73 M106 M107 M104 M109 M140 M190 M204 M205 M220 M221 M400 M117 M118 M486 M900 G4 G21 G17 G10 G11 SET_PRESSURE_ADVANCE SET_VELOCITY_LIMIT SET_PRINT_STATS_INFO SET_FAN_SPEED EXCLUDE_OBJECT_DEFINE EXCLUDE_OBJECT_START EXCLUDE_OBJECT_END SET_HEATER_TEMPERATURE TEMPERATURE_WAIT RESPOND T0'.split(' '));
 const zone=sweep(p),bed=work(p),names=new Set();
 if(!outside(p))throw Error('Станция не вынесена за выбранный край');
 const segments=[],materials=new Set();let first,last;
 let start=false,end=false,seq=false,absolute=true,relative=false,x,y,z,top,n=0,count=0,head=0,x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
 function fail(s){throw Error('Строка '+n+' · '+s)}
 function line(raw){
  n++;if(audit)audit.read(raw);
  if(raw.length>=1048576||raw.includes('\0'))fail('Нужен текстовый G-код');
  if(raw.startsWith(';')){
   const ft=raw.match(/^;\s*filament_type\s*=\s*(.*?)\s*$/i);
   const id=raw.match(/^;\s*filament_settings_id\s*=\s*(.*?)\s*$/i);
   if(id)names.add(id[1].replace(/^"|"$/g,''));
   if(ft)materials.add(ft[1].replace(/^"|"$/g,'').toUpperCase());
   const m=raw.match(/^;\s*print_sequence\s*=\s*(.*?)\s*$/i);
   if(m){if(!/^by[ _]layer$/i.test(m[1]))fail('Только послойная печать');seq=true}
   return
  }
  const cmd=raw.split(';',1)[0].trim();
  if(!cmd)return;
  if(/[^\x00-\x7f]/.test(cmd))fail('Неизвестная кодировка команды');
  const str=cmd.toUpperCase(),op=str.split(/\s+/,1)[0],args=str.slice(op.length).trim();
  if(op==='PRINT_START'||op==='KPM_START'){if(start)fail('Повторный старт');start=true;return}
  if(op==='PRINT_END'||op==='KPM_END'){if(!start||end)fail('Неверные границы печати');end=true;last=[x,y];return}
  if(pass.has(op))return;
  if(end){if(!['M84','M18','M2','M30'].includes(op))fail('Дополнительная команда после PRINT_END');return}
  if(op==='M82'||op==='M83'){relative=op==='M83';return}
  if(op==='G90'||op==='G91'){absolute=op==='G90';return}
  if(op==='G92'&&/^E\s*[-+]?[\d.]+$/.test(args))return;
  if(!start||!['G0','G1','G2','G3'].includes(op))fail('Не поддерживается '+op.slice(0,36));
  if(!absolute)fail('Относительные перемещения G91');
  const d={};
  if(!args||args.replace(/([XYZEFIJKR])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))/g,(_,k,v)=>{
   if(k in d||!Number.isFinite(+v))fail('Неоднозначные координаты');d[k]=+v;return ''
  }).trim())fail('Не распознаны координаты');
  const nextZ=d.Z??z;
  if(nextZ!==undefined&&(nextZ<0||nextZ>1000))fail('Недопустимый Z в файле');
  const xx=d.X??x,yy=d.Y??y,arc=op==='G2'||op==='G3';
  if('E' in d&&('X' in d||'Y' in d||arc||!relative||d.E>0)){
   if(z===undefined||nextZ===undefined)fail('Неизвестен Z экструзии');
   top=Math.max(top||0,z,nextZ);
   if(x===undefined||y===undefined)fail('Неизвестно начало экструзии');
   let a=Math.min(x,xx),b=Math.min(y,yy),c=Math.max(x,xx),e=Math.max(y,yy);
   if(arc){
    if('R' in d||'K' in d||!('I' in d||'J' in d))fail('Нужны дуги XY с I/J');
    const cx=x+(d.I||0),cy=y+(d.J||0),r=Math.max(Math.hypot(x-cx,y-cy),Math.hypot(xx-cx,yy-cy));
    a=cx-r;b=cy-r;c=cx+r;e=cy+r
   }
   if(Math.min(a,b)<-1000||Math.max(c,e)>4000)fail('Траектория за расчётной областью');
   x0=Math.min(x0,a);y0=Math.min(y0,b);x1=Math.max(x1,c);y1=Math.max(y1,e);
   if(a<bed[0]||b<bed[1]||c>bed[2]||e>bed[3])fail('Экструзия вне рабочего поля');
   if(!head){const part=clash(zone,a,b,c,e,Math.max(z,nextZ));if(part)head=part+' (строка '+n+')'}
   first||=[x,y];
   if(segments.length<6000)segments.push(arc?[a,b,c,e,1]:[x,y,xx,yy]);
   count++
  }
  x=xx;y=yy;z=nextZ
 }
 const reader=stream.getReader(),decoder=new TextDecoder('utf-8');
 let carry='',size=0,t=performance.now(),done=false;
 try{
  while(!done){
   if(signal.aborted)throw Error('Проверка отменена');
   const chunk=await reader.read();done=chunk.done;
   if(done){if(carry)line(carry);break}
   size+=chunk.value.byteLength;
   const lines=(carry+decoder.decode(chunk.value,{stream:true})).split('\n');carry=lines.pop();
   if(carry.length>1048576)fail('Слишком длинная строка');
   for(const s of lines)line(s);
   if(performance.now()-t>40){progress(size);await new Promise(r=>setTimeout(r,0));t=performance.now()}
  }
 }finally{if(!done)await reader.cancel().catch(()=>{});reader.releaseLock()}
 if(!start||!end||!count)throw Error('Нет полного цикла с экструзией');
 if(!seq)throw Error('В файле нет подтверждения print_sequence = by layer');
 if(!(top>0)||z===undefined)throw Error('Нет надёжной высоты печати');
 const hits=[!measured(p)&&'нет размеров головы',head].filter(Boolean);
 if(z<top)hits.unshift('конечный Z ниже максимума экструзии');
 const material=materials.size===1?[...materials][0]:'';
 return {material,preset:names.size===1?[...names][0]:'',segments,first,last,top,end_z:z,bounds:[x0,y0,x1,y1],count,ok:!hits.length,reason:hits.length?'Очистка заблокирована · '+hits.join(', '):'Файл прошёл проверку XY и Z'}
}
