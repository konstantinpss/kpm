import math
from . import features
from . import geometry as pathcheck

# Default, lower bound, upper bound. Integers also specify integral settings.
OPTIONS = dict(double=(True,), first=(180,110,500), end_hot=(True,), end_second=(150,110,500),
               second=(150,110,160), eddy_temp=(150,110,260), pattern=(0,0,3), cycles=(4,1,8), hotwipe=(True,),
               tap=(False,), tolerance=(0.010,0.003,0.030), retries=(2,0,2),
               trim=(0.0,-0.15,0.15), rapid=(True,), retract=(2.0,0,3),
               recover=(True,), finish=(False,), 
               fan=(0,0,100), timeout=(360,90,900))


GEOMETRY = dict(bmin=(20.,0,400), bmax=(50.,0,400), bx=(50.,0,400),
                by=(355.,0,400), bz=(.5,-1000,20), station_z=(15.,-1000,50), left=(80.,0,400),
                right=(118.,0,400), front=(352.,0,400), back=(355.,0,400),
                wz=(.5,.1,20), margin=(2.,0,20), clearance=(15.,5,50))
GEOMETRY.update(pathcheck.DIMS)
for k in pathcheck.XY:
    GEOMETRY[k]=(GEOMETRY[k][0],-1000,2000)
GEOMETRY.update(pathcheck.MACHINE)
OPTIONS.update(GEOMETRY, warm_pct=(58,30,85), clean_pct=(70,40,100), clean2_pct=(0,0,100), speed=(40,5,80))


BANDS = {}
for i in range(1, 6):
    key = 'z%d_' % i
    temp = 262 if i == 1 else 180
    BANDS[key+'on'] = (False,)
    BANDS[key+'lo'] = BANDS[key+'hi'] = (temp, 180, 500)
    BANDS[key+'mm'] = (.135 if i == 1 else 0., -.15, .15)
OPTIONS.update(BANDS)
OPTIONS.update(features.SPECS)


def resolve_trim(p, hot):
    if not p['tap']:
        return 0., 'Tap выключен'
    for i in range(1, 6):
        key = 'z%d_' % i
        lo, hi = p[key+'lo'], p[key+'hi']
        if p[key+'on'] and lo <= hot <= hi:
            return p[key+'mm'], 'диапазон %d (%d–%d °C)' % (i, lo, hi)
    return p['trim'], 'базовая поправка'


def temperatures(p, hot):
    if not math.isfinite(hot) or hot < 180:
        raise ValueError('EXTRUDER должен быть не ниже 180 °C')
    warm = min(p['second'], max(100,int(hot*p['warm_pct']/100+.5)))
    clean = min(hot, max(p['second']+10, int(hot*p['clean_pct']/100+.5)))
    return warm,clean


def second_wipe(p,hot):
    if not hot or not p['clean2_pct']:
        return p['second']
    return min(hot,max(p['second'],int(hot*p['clean2_pct']/100+.5)))


def migrate(old):
    old=dict(old)
    old.setdefault('station_z',old.get('clearance',15.))
    old.setdefault('clean2_pct',0)
    old.setdefault('end_hot',True)
    old.setdefault('end_second',old.get('second',150))
    old.setdefault('eddy_temp',old.get('second',150))
    if not pathcheck.MACHINE.keys() & old.keys():
        old=dict(old,**{k:v[0] for k,v in pathcheck.MACHINE.items()})
    if not features.SPECS.keys() & old.keys():
        old = dict(old, **{k:v[0] for k,v in features.SPECS.items()})
    if not {'grid_min','grid_max','local_tap'}.intersection(old):
        old=dict(old,grid_min=5,grid_max=15,local_tap=False)
    for key in ('park',*(k for k in features.SPECS if k.startswith('park_')),'line_prime','line_passes','line_log'):
        old.setdefault(key,features.SPECS[key][0])
    if not BANDS.keys() & old.keys():
        old = dict(old, **{k:v[0] for k,v in BANDS.items()})
    if 'pattern' not in old:
        old=dict(old,pattern=0)
    if 'head_b' in old:
        old=old.copy()
        del old['head_b']
    if 'beam_min' in old or 'beam_max' in old:
        old={k:v for k,v in old.items() if k not in ('beam_min','beam_max')}
        old['finish']=False
    if 'limit' in old and 'preheat' not in old:
        p = dict(old)
        del p['limit']
        p.update({k:v[0] for k,v in pathcheck.DIMS.items()})
        p['finish'] = False
        return p
    if 'preheat' not in old:
        return old
    p = {k:v[0] for k,v in OPTIONS.items()}
    p.update({k:v for k,v in old.items() if k not in ('preheat','limit')})
    p.update(finish=False,tap=False)
    return p


def validate(data):
    if set(data) != set(OPTIONS):
        raise ValueError("Неполный набор параметров")
    for k, spec in OPTIONS.items():
        v = data[k]
        if len(spec) == 1:
            ok = type(v) is bool
        else:
            ok = (type(v) in (int, float) and spec[1] <= v <= spec[2]
                  and (type(spec[0]) != int or int(v) == v))
        if not ok:
            raise ValueError("Недопустимое значение " + k)
    if data['sensor']>2 and data['tap']:
        raise ValueError('Касание поддерживают Eddy, Cartographer и Beacon')
    if not pathcheck.dimensions(data):
        raise ValueError('Проверьте границы корзины, щётки и высоту перехода')
    if data['warm_pct'] > data['clean_pct']:
        raise ValueError('Преднагрев выше предочистки')
    if not data['end_hot'] and data['end_second'] > data['first']:
        raise ValueError('Вторая температура завершения выше первой')
    if data['finish'] and not pathcheck.measured(data):
        raise ValueError("Заполните габариты головы")
    if data['finish'] and not pathcheck.rear_route(data):
        raise ValueError('Для автоочистки вынесите щётку и корзину за выбранный край стола')
    if data['tap'] and not data['double']:
        raise ValueError("Для Tap включите двойную очистку")
    enabled = []
    for i in range(1, 6):
        key = 'z%d_' % i
        lo, hi = data[key+'lo'], data[key+'hi']
        steps = data[key+'mm'] * 200
        if abs(steps-round(steps)) > 1e-6:
            raise ValueError('Строка %d. Шаг поправки 0,005 мм' % i)
        if not data[key+'on']:
            continue
        if lo > hi:
            raise ValueError('Строка %d. Нижняя граница выше верхней' % i)
        for j, a, b in enabled:
            if lo <= b and hi >= a:
                raise ValueError('Пересекаются диапазоны %d и %d' % (j, i))
        enabled.append((i, lo, hi))
    features.check(data)
