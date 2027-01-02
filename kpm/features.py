"""One schema for Klipper and the standalone panel."""
import math
import statistics

GROUPS = {}
SPECS = {}

def add(group,key,label,default,lo=None,hi=None,step=1,unit='',helptext='',choices=None):
    SPECS[key]=(default,) if lo is None else (default,lo,hi)
    GROUPS.setdefault(group,[]).append([key,label,default,lo,hi,step,unit,helptext or label,choices])

def select(g,k,title,items,tip):
    add(g,k,title,0,0,len(items)-1,helptext=tip,choices=items)

g='Парковка головы'
add(g,'park','Парковать после печати',False,helptext='Высокая парковка без спуска. Нужен проверенный файл. Порядок движения берётся из геометрии.')
select(g,'park_mode','Место парковки',['Над корзиной','Сзади слева','Сзади справа','Свои координаты','Дальний угол'],'Дальний угол выбирается по расстоянию до габаритов всех моделей.')
add(g,'park_x','Парковка X',50.,-1000,2000,.1,'мм','Для режима «Свои координаты».')
add(g,'park_y','Парковка Y',355.,-1000,2000,.1,'мм','Для режима «Свои координаты».')
add(g,'park_lift','Подъём для парковки',5.,5,50,.5,'мм','Подъём относительно конечного Z. При нехватке хода перемещение XY отменяется.')
add(g,'park_min','Минимальный Z парковки',30.,0,2000,.5,'мм','Также учитывается безопасная высота над столом. Парковка никогда не опускает голову.')
add(g,'park_speed','Скорость парковки',100,5,200,1,'мм/с','Скорость XY с учётом ограничений принтера.')
add(g,'park_edge','Отступ от пределов осей',5.,1,100,.5,'мм','Только для углов. Отступ от пределов хода X и Y.')
add(g,'park_skip','При пропуске очистки',True,helptext='Если включённая очистка пропущена, проверить возможность высокой парковки.')
add(g,'park_after','После успешной очистки',False,helptext='После щётки снова подняться выше модели до перемещения XY.')
add(g,'park_cancel','При отмене печати',False,helptext='Требуется подключение команд в CANCEL_PRINT по инструкции. В паузе парковка пропускается.')

g='Прогрев'
add(g,'soak','Ждать стабилизации',False,helptext='После нагрева стола проверять разброс температуры стола, камеры и Eddy за всё окно.')
add(g,'chamber','Цель камеры',0,0,65,1,'°C','Ноль отключает порог. Нагрев камеры пассивный.')
add(g,'window_s','Окно стабильности',90,20,600,5,'с','Период наблюдения за температурой. Например, при окне 90 с и допуске 1 °C разница между максимумом и минимумом каждого датчика за последние 90 с должна быть не больше 1 °C. Проверка повторяется каждые 5 с. До заполнения окна печать не начнётся.')
add(g,'swing','Допуск за окно',1.,.1,5,.1,'°C','Максимальный размах каждого из трёх датчиков.')
add(g,'soak_min','Лимит ожидания',30,1,90,1,'мин','При превышении подготовка останавливается, нагрев отключается.')
g='Карта и контроль'
add(g,'adaptive','Адаптивная карта',False,helptext='Учитывает границы карты и точку привязки из Klipper. При нехватке данных используется полная карта.')
add(g,'border','Поля карты',10,2,40,1,'мм')
add(g,'pitch','Шаг сетки',18,10,40,1,'мм','Целевое расстояние между соседними точками. Ограничения ниже действуют по каждой оси.')
add(g,'grid_min','Минимум точек',5,5,31,2,'','Нечётное число по каждой оси. Если точки окажутся ближе 1 мм, используется штатная карта.')
add(g,'grid_max','Максимум точек',15,5,31,2,'','Нечётное число по каждой оси. Для алгоритма Lagrange доступно только 5.')
add(g,'local_tap','Tap в центре задания',False,helptext='Только для Eddy Tap с адаптивной картой. Центр габаритов всех слоёв без линии KPM. Проверьте чистоту всей пластины. При несовместимости до замера используется штатная точка.')
add(g,'guard','Проверять карту и Tap',False,helptext='При выбросе или большом перепаде повторить сканирование один раз. Повторная ошибка останавливает старт.')
add(g,'span_max','Перепад карты',.35,.05,1.,.005,'мм')
add(g,'spike_max','Локальный выброс',.10,.02,.5,.005,'мм','Максимальное отклонение точки от медианы соседей.')
add(g,'drift_max','Предупреждение по Tap',.10,.01,.5,.005,'мм','Сравнение с медианой последних успешных подготовок при тех же температурах.')
add(g,'history','Журнал подготовки',True,helptext='Журнал хранит 30 попыток. Паспорт механики отдельно хранит 120 успешных подготовок. Отключение останавливает запись и сохраняет историю.')
g='Продувка'
select(g,'line_mode','Режим',['Выключена','Спереди','Слева','Справа','Ближе к старту','В корзину'],'Линия строится в свободной области внутри карты. Корзина требует проверенной геометрии и горячей протирки.')
for row in [('length','Длина',80,25,180,1,'мм'),('width','Ширина',.55,.35,.8,.01,'мм'),('height','Высота',.25,.18,.32,.01,'мм'),('flow','Объём',100,70,120,1,'%'),('feed','Скорость',20,5,40,1,'мм/с'),('dist','Зазор до модели',10,4,40,1,'мм'),('bucket_e','Подача в корзину',8,1,20,1,'мм')]:
    add(g,'line_'+row[0],*row[1:])
add(g,'line_prime','Предподача над корзиной',0.,0,20,.5,'мм','Для линии на столе. 0 отключает подачу. После компенсации ретракта и до горячей протирки.')
add(g,'line_passes','Число проходов',1,1,3,1,'','1 отключает повтор. До трёх параллельных линий с разворотом. Если места мало, все проходы пропускаются.')
add(g,'line_log','Расчёт подачи в консоли',False,helptext='Показывать расчётную длину филамента для продувки. Фактический выход пластика не измеряется.')
g='Профили'
select(g,'material','Материал',['Общий','Из файла','PLA','PETG','ABS'],'Приоритет ручного выбора. Для «Из файла» нужен однозначный filament_type в комментарии OrcaSlicer.')
add(g,'air','Управлять вентиляторами',False,helptext='Назначьте fan_generic в разделе «Принтер». Штатные heater_fan не изменяются.')
add(g,'after_min','Фильтрация после печати',0,0,60,1,'мин','Сохранить обороты фильтров и постепенно нарастить вытяжку, затем вернуть исходные скорости.')
add(g,'filter_limit','Ресурс фильтров',100,1,2000,1,'ч')
for mat in ('pla','petg','abs'):
    g=mat.upper()
    add(g,mat+'_soak','Ожидать прогрева',False)
    add(g,mat+'_target','Цель камеры',0,0,65,1,'°C')
    add(g,mat+'_tap','Температура Tap',150,110,260,1,'°C','Выше 160 °C только для Eddy Tap. Выше 180 °C возможно повреждение покрытия.')
    add(g,mat+'_own','Своя поправка Z',False,helptext='Если включено, заменяет температурные диапазоны и базовую поправку только для этого материала.')
    add(g,mat+'_z','Поправка Z',0.,-.15,.15,.005,'мм')
for g in ['Общий','PLA','PETG','ABS']:
    for name in ('Nevermore','Evenmore','Exhaust'):
        add(g,('base' if g=='Общий' else g.lower())+'_'+name.lower(),('Evermore' if name=='Evenmore' else name),-1,-1,100,1,'%','−1 оставляет управление принтеру. 0 выключает. Для вытяжки при заданной цели это максимальная скорость.')
g='Ресурс щётки'
add(g,'alternate','Чередовать проходы',False,helptext='Поочерёдно менять полосу по Y и направление каждого рабочего прохода.')
add(g,'brush_limit','Напомнить через',1000,10,50000,1,'проходов')

def check(p):
    for group in GROUPS.values():
        for k,_,v,lo,hi,step,*rest in group:
            if lo is not None and abs((p[k]-lo)/step-round((p[k]-lo)/step))>1.e-6:
                raise ValueError('Недопустимый шаг '+k)
    if p['grid_min']>p['grid_max']:
        raise ValueError('Минимум точек больше максимума')
    if p['window_s']>=60*p['soak_min']:
        raise ValueError('Окно должно быть меньше лимита ожидания')
    if (p['line_mode']==5 or (1<=p['line_mode']<=4 and p['line_prime'])) and not p['hotwipe']:
        raise ValueError('Для корзины нужна горячая протирка')
    if p['line_width']<p['line_height']:
        raise ValueError('Ширина линии меньше высоты')


def profile_temperature(q,temp):
    # Legacy profiles also controlled the second pre-wipe. Never propagate
    # a hot contact target to a wipe, preheat or non-Eddy driver.
    if temp<=160:
        q['second']=temp
    elif q['sensor'] and q['tap']:
        q['second']=temp  # rejected by the native preflight before heat or motion
    if not q['sensor']:
        q['eddy_temp']=temp

def material(p, detected=''):
    return ('',detected,'PLA','PETG','ABS')[p['material']]

def effective(p,m):
    q=p.copy()
    if m:
        k=m.lower()+'_'
        profile_temperature(q,p[k+'tap'])
        q.update(soak=p[k+'soak'],chamber=p[k+'target'])
        if p[k+'own']:
            q['trim']=p[k+'z']
            for i in range(1,6):
                q['z%d_on'%i]=False
    return q

def passes(p,b,first,region):
    mode=p['line_mode']
    if not b or mode not in range(1,5):
        return []
    x,y,r,t=b
    a,c,u,v=region
    d=p['line_dist']+1
    n=p['line_length']
    X=max(a+3,min(u-3-n,(x+r-n)/2))
    Y=max(c+3,min(v-3-n,(y+t-n)/2))
    options=[(X,c+3,0,1),(x-d,Y,-1,0),(r+d,Y,1,0),
             (X,y-d,0,-1),(X,t+d,0,1)]
    valid=[]
    for i,(l,h,dx,dy) in enumerate(options):
        if mode!=4 and mode!=i+1:
            continue
        tracks=[]
        for j in range(p['line_passes']):
            step=j*(p['line_width']+.5)
            sx,sy=l+dx*step,h+dy*step
            ex,ey=sx+abs(dy)*n,sy+abs(dx)*n
            if not (a+2<=sx<=ex<=u-2 and c+2<=sy<=ey<=v-2 and
                    (ex<=x-d or sx>=r+d or ey<=y-d or sy>=t+d)):
                break
            tracks.append((ex,ey,sx,sy) if j%2 else (sx,sy,ex,ey))
        else:
            valid.append(tracks)
    return min(valid,key=lambda w:math.hypot(w[-1][2]-first[0],w[-1][3]-first[1]),default=[])

def line(p,b,first,region):
    paths=passes(p,b,first,region)
    return paths[0] if paths else None

def grid(p,b,region,algorithm="bicubic"):
    if not b or not p['adaptive']:
        return
    ref=(p['ref_x'],p['ref_y'])
    if any(b[i]<region[i] or b[i+2]>region[i+2] or not region[i]<=ref[i]<=region[i+2] for i in (0,1)):
        return
    low=p.get('grid_min',5)
    high=min(p.get('grid_max',15),5 if algorithm=='lagrange' else 31)
    if low>high:
        return
    lo=[];hi=[];count=[]
    for i in (0,1):
        a=max(region[i],math.floor(min(ref[i]-10,b[i]-p['border'])))
        c=min(region[i+2],math.ceil(max(ref[i]+10,b[i+2]+p['border'])))
        lo.append(a);hi.append(c)
        n=min(high,max(low,2*math.ceil((c-a)/(2*p['pitch']))+1))
        if c-a<n-1:
            return
        count.append(n)
    return lo+hi+count

def metrics(matrix):
    if not matrix or len(matrix)<3 or len(matrix[0])<3:
        raise ValueError('Карта не получена')
    n=len(matrix);m=len(matrix[0])
    if any(len(row)!=m for row in matrix) or not all(math.isfinite(z) for row in matrix for z in row):
        raise ValueError('Неверные данные карты')
    spike=max(abs(matrix[i][j]-statistics.median(
        matrix[a][b] for a in range(max(0,i-1),min(n,i+2))
        for b in range(max(0,j-1),min(m,j+2)) if (a,b)!=(i,j)))
        for i in range(n) for j in range(m))
    return dict(span=round(max(map(max,matrix))-min(map(min,matrix)),5),spike=round(spike,5),
                shape=[m,n],surface=[round(matrix[round(i*(n-1)/4)][round(j*(m-1)/4)],3)
                                      for i in range(5) for j in range(5)])
