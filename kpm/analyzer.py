"""Read-only, bounded-memory inspection of the active Orca G-code file."""
import json
import math
import os
import re
import sys
import subprocess
import tempfile

if __package__:
    from .geometry import DIMS, measured, zones, rear_route, collision, bed
else:
    # Called as a separate interpreter with -I -S, outside Klipper.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from geometry import DIMS, measured, zones, rear_route, collision, bed


def signature(st):
    return [st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]


def blocked(text):
    return dict(ok=False,reason=text)


WORDS = re.compile(r'([XYZEFIJKR])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))')
PASS = set(('M73 M106 M107 M104 M109 M140 M190 M204 M205 M220 M221 M400 M117 '
            'M118 M486 M900 G4 G21 G17 G10 G11 SET_PRESSURE_ADVANCE '
            'SET_VELOCITY_LIMIT SET_PRINT_STATS_INFO SET_FAN_SPEED '
            'EXCLUDE_OBJECT_DEFINE EXCLUDE_OBJECT_START EXCLUDE_OBJECT_END '
            'SET_HEATER_TEMPERATURE TEMPERATURE_WAIT RESPOND T0').split())


def scan(stream,p):
    planning = p.get("_plan",False)
    if not planning and not measured(p):
        return blocked('Введите размеры головы')
    if not planning and not rear_route(p):
        return blocked('Станция выходит за пределы сервисной зоны')
    zone=zones(p)
    bedbox=bed(p)
    xmin=ymin=math.inf
    xmax=ymax=-math.inf
    start=end=None
    x=y=z=top=None
    absolute=True
    relative_e=False
    count=0
    hit_head=''
    seq=False
    materials=set()
    names=set()
    first=None
    heights=[]
    offset=0
    while True:
        raw = stream.readline(1048577)
        if not raw:
            break
        if len(raw)>1048576 or b'\x00' in raw:
            return blocked('Нужен обычный текстовый G-код')
        pos=offset
        offset+=len(raw)
        if raw.startswith(b';'):
            if b'filament_settings_id' in raw.lower():
                key=re.match(rb';\s*filament_settings_id\s*=\s*(.*?)\s*$',raw,re.I)
                if key:
                    names.add(key[1].strip(b'"')[:160].decode('utf8','replace'))
            if b'filament_type' in raw.lower():
                mat=re.match(rb';\s*filament_type\s*=\s*(.*?)\s*$',raw,re.I)
                if mat:
                    materials.add(mat[1].strip(b'"')[:160].decode("utf8","replace").upper())
            if b'print_sequence'  in raw.lower():
                match=re.match(rb';\s*print_sequence\s*=\s*(.*?)\s*$',raw,re.I)
                if match:
                    if match[1].lower().replace(b'_',b' ') != b'by layer':
                        return blocked('Режим печати отличается от послойного')
                    seq=True
            continue
        line=raw.split(b';',1)[0].strip().decode('ascii').upper()
        if not line:
            continue
        parts=line.split(None,1)
        op=parts[0]
        args=parts[1] if len(parts)>1 else ''
        if op in ('PRINT_START','KPM_START'):
            if start is not None:
                return blocked('Повторный старт')
            start=pos
            continue
        if op in ('PRINT_END','KPM_END'):
            if start is None or end is not None:
                return blocked('Неверные границы печати')
            end=pos
            continue
        if end is not None:
            if op not in PASS and op not in ('M84','M18','M2','M30'):
                return blocked('Дополнительные команды после PRINT_END')
            continue
        if op in ('M82','M83'):
            relative_e=op=='M83'
            continue
        if op in PASS:
            continue
        if op in ('G90','G91'):
            absolute=op=='G90'
            continue
        if op=='G92' and re.fullmatch(r'E\s*[-+]?[\d.]+',args):
            continue
        if start is None or op not in ('G0','G1','G2','G3'):
            return blocked('Не поддерживается команда '+op[:36])
        if not absolute:
            return blocked('Относительные перемещения G91')
        words=WORDS.findall(args)
        if not words or WORDS.sub('',args).strip():
            return blocked('Не распознаны координаты')
        d={k:float(v) for k,v in words}
        if len(d)!=len(words) or not all(math.isfinite(v) for v in d.values()):
            return blocked('Неоднозначные координаты')
        next_z=d.get('Z',z)
        if next_z is not None and not 0 <= next_z <= 1000:
            return blocked('Недопустимый Z в файле')
        xx,yy=d.get('X',x),d.get('Y',y)
        arc=op in ('G2','G3')
        if 'E' in d and ('X' in d or 'Y' in d or arc or not relative_e or d['E']>0):
            if z is None or next_z is None:
                return blocked('Неизвестен Z экструзии')
            top=max(top or 0.,z,next_z)
            if p.get('park') and p.get('park_cancel') and (not heights or math.ceil(top)>heights[-1][1]):
                heights.append([pos,math.ceil(top)])
            if None in (x,y,xx,yy):
                return blocked('Неизвестно начало экструзии')
            # Include even retraction wipes and negative E, never infer extrusion
            # from modal E state. Arc envelope is deliberately the full circle.
            a,b=min(x,xx),min(y,yy)
            c,e=max(x,xx),max(y,yy)
            if arc:
                if 'R' in d or 'K' in d or not ('I' in d or 'J' in d):
                    return blocked('Нужны дуги XY с I/J')
                cx,cy=x+d.get('I',0.),y+d.get('J',0.)
                r=max(math.hypot(x-cx,y-cy),math.hypot(xx-cx,yy-cy))
                a,b,c,e=cx-r,cy-r,cx+r,cy+r
            if min(a,b)<-1000 or max(c,e)>4000:
                return blocked('Траектория за расчётной областью')
            xmin,ymin,xmax,ymax=min(xmin,a),min(ymin,b),max(xmax,c),max(ymax,e)
            if a<bedbox[0] or b<bedbox[1] or c>bedbox[2] or e>bedbox[3]:
                return blocked('Экструзия вне рабочего поля')
            hit_head=hit_head or collision(zone,a,b,c,e,max(z,next_z))
            first=first or [x,y]
            count+=1
        x,y,z=xx,yy,next_z
    if start is None or end is None or not count:
        return blocked('Нет полного цикла с экструзией')
    if not seq:
        return blocked('В файле нет подтверждения print_sequence = by layer')
    reason=hit_head
    if top is None or top<=0 or z is None:
        return blocked('Нет надёжной высоты печати')
    if not measured(p) or not rear_route(p):
        reason='Нет проверенной геометрии головы и щётки'
    elif z<top:
        reason='Конечный Z ниже максимума экструзии'
    elif reason:
        reason='Пересечение · '+reason
    else:
        reason=''
    return dict(ok=not reason,reason=reason or 'Зона очистки свободна',top=top,end_z=z,
                last=[x,y],heights=heights,first=first,material=next(iter(materials)) if len(materials)==1 else '',
                preset=next(iter(names)) if len(names)==1 else '',
                bounds=[xmin,ymin,xmax,ymax],count=count,start=start,end=end)


class Review:
    """A child reads a separate descriptor. Never seek the Klipper SD stream."""
    def __init__(self):
        self.proc=None
        self.output=None
        self.report=blocked('Нет расчёта')
        self.sig=None

    def stop(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc=None
        if self.output is not None:
            self.output.close()
            self.output=None

    def begin(self,sd,p):
        self.stop()
        self.sig=None
        self.report=blocked('Нет активного файла')
        if not sd.get('is_active') or not sd.get('file_path'):
            return
        try:
            self.path=sd['file_path']
            self.sig=signature(os.stat(self.path))
            self.start=sd['file_position']
            # The cancellation height index can exceed a pipe buffer.
            self.output=tempfile.TemporaryFile()
            self.proc=subprocess.Popen([sys.executable,'-I','-S',os.path.abspath(__file__),
                self.path,json.dumps(p),json.dumps(self.sig)],stdin=subprocess.DEVNULL,
                stdout=self.output,stderr=subprocess.DEVNULL,close_fds=True)
            self.report=blocked('Чтение G-кода')
        except Exception:
            self.stop()
            self.report=blocked('Не удалось открыть файл печати')

    def poll(self):
        if self.proc is not None and self.proc.poll() is not None:
            try:
                self.output.seek(0)
                self.report=json.loads(self.output.read(65536))
                self.heights=self.report.pop("heights",[])
            except Exception:
                self.report=blocked('Ошибка анализа файла')
            finally:
                self.stop()
        return dict(self.report)

    def park_report(self,sd,cancel=False):
        r=self.poll()
        try:
            pos=sd['file_position']
            if (sd['is_active'] and self.path==sd['file_path'] and self.start==r['start']
                    and self.sig==signature(os.stat(self.path)) and r.get('bounds')):
                if not cancel and pos==r['end']:
                    return r
                if cancel and r['start']<pos<=r['end']:
                    top=max((z for offset,z in self.heights if offset<pos),default=0)
                    if top:
                        return dict(r,top=top)
        except (KeyError,AttributeError,OSError,TypeError,ValueError):
            pass
        return blocked('Нет подтверждённого файла или позиции')

    def verify(self,sd):
        report=self.poll()
        if not report.get('ok'):
            return report
        try:
            if (not sd['is_active'] or self.path!=sd['file_path'] or
                self.sig!=signature(os.stat(self.path)) or
                self.start!=report['start'] or sd['file_position']!=report['end']):
                return blocked('Файл или позиция PRINT_END не совпадают')
        except Exception:
            return blocked('Не удалось подтвердить файл печати')
        return report


if __name__=='__main__':
    try:
        os.nice(10)
        with open(sys.argv[1],'rb') as f:
            sig=json.loads(sys.argv[3])
            if signature(os.fstat(f.fileno()))!=sig:
                raise ValueError()
            result=scan(f,json.loads(sys.argv[2]))
            if signature(os.fstat(f.fileno()))!=sig:
                raise ValueError()
    except Exception:
        result=blocked('Ошибка чтения или файл изменился')
    print(json.dumps(result,allow_nan=False))
