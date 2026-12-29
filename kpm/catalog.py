"""Named profiles. No profile text is interpolated into G-code."""
import math

FIELDS=('soak','target','tap','own','z','nevermore','evenmore','exhaust')
def validate(book,p):
    if book is None:
        return
    if type(book)!=dict or set(book)!={'mode','rows'} or type(book['rows'])!=list:
        raise ValueError('Неверный каталог материалов')
    rows=book['rows']
    if type(book['mode'])!=int or not 0<=book['mode']<len(rows)+2:
        raise ValueError('Проверьте выбранный профиль')
    names=set()
    ranges=[]
    for r in rows:
        if type(r)!=dict or set(r)!=set(FIELDS)|{'name','match','simple','use','lo','hi'}:
            raise ValueError('Неполный профиль')
        for k in ('name','match'):
            if type(r[k])!=str or len(r[k])>80 or any(ord(c)<32 for c in r[k]):
                raise ValueError('Проверьте название профиля')
        name=r['name'].strip().upper()
        if not name or name in names:
            raise ValueError('Названия должны быть непустыми и разными')
        names.add(name)
        for k in ('own','soak','simple','use'):
            if type(r[k])!=bool:
                raise ValueError('Ожидался переключатель '+k)
        for key,lo,hi in [('lo',180,500),('hi',180,500),('target',0,65),('tap',110,160),
                          ('nevermore',-1,100),('evenmore',-1,100),('exhaust',-1,100)]:
            if type(r[key])!=int or not lo<=r[key]<=hi:
                raise ValueError('Проверьте '+key)
        if not r['simple'] and r['tap']+10>p['first']:
            raise ValueError('Высокая температура второй очистки')
        z=r['z']
        if type(z) not in (float,int) or not -.15<=z<=.15 or abs(z*200-round(z*200))>1.e-6:
            raise ValueError('Проверьте поправку Z')
        if r['use']:
            a,b=r['lo'],r['hi']
            if a>b or any(a<=d and b>=c for c,d in ranges):
                raise ValueError('Диапазоны активных профилей пересекаются или перевёрнуты')
            ranges.append((a,b))

def select(book,hot,material='',preset=''):
    mode=book['mode']
    rows=book['rows']
    if mode>=2:
        return rows[mode-2]
    if mode==1:
        for term in (preset,material):
            key=term.strip().upper()
            if key:
                found=[r for r in rows if not r['simple'] and (r['match'] or r['name']).strip().upper()==key]
                if len(found)==1:
                    return found[0]
    return next((r for r in rows if r['use'] and r['lo']<=hot<=r['hi']),None)

def apply(p,book,hot,material='',preset=''):
    r=select(book,hot,material,preset)
    q=p.copy()
    for i in range(1,6):
        q['z%d_on'%i]=False
    if not r:
        return q,''
    if not r['simple']:
        q.update(second=r['tap'],soak=r['soak'],chamber=r['target'])
        for key in ('nevermore','evenmore','exhaust'):
            q['base_'+key]=r[key]
    fallback=next((x for x in book['rows'] if x['simple'] and x['use'] and x['lo']<=hot<=x['hi']),None)
    chosen=r if r['simple'] or r['own'] else fallback
    if chosen:
        q['trim']=chosen['z']
    return q,r['name']
