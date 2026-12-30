"""Fixed XY bed, rectangular work area. All positions are nozzle coordinates."""
DIMS = dict(head_l=(0.,0,500), head_r=(0.,0,500), head_f=(0.,0,500),gap=(5.,2,30))
MACHINE = dict(
    bed_x=(0.,-1000,2000),bed_y=(0.,-1000,2000),bed_w=(350.,20,2000),bed_d=(350.,20,2000),
    side=(0,0,3), edge=(2.,.5,50), approach=(0,0,3), waypoint_x=(0.,-1000,2000),
    waypoint_y=(0.,-1000,2000),head_rear=(0.,0,500),beam=(False,),axis=(0,0,1),
    beam_lo=(0.,0,500),beam_hi=(0.,0,500),beam_z=(0.,0,500),
    sensor=(0,0,7),level=(0,0,3),ref_x=(175.,-1000,2000),ref_y=(175.,-1000,2000))
XY=('bx','by','bmin','bmax','left','right','front','back')

def measured(p):
    return min(p[k] for k in ('head_l','head_r','head_f'))>0 and (
        p['side']==0 or p['head_rear']>0) and (not p['beam'] or p['beam_lo']+p['beam_hi']>0)

def bed(p):
    x,y=p['bed_x'],p['bed_y']
    return x,y,x+p['bed_w'],y+p['bed_d']

def rear_route(p):
    x,y,u,v=bed(p)
    g=p['edge']
    return (min(p['front'],p['by'])>=v+g,max(p['back'],p['by'])<=y-g,
            max(p['right'],p['bx'])<=x-g,min(p['left'],p['bx'])>=u+g)[p['side']]

def dimensions(p):
    a,b=(p['front'],p['back']) if p['side']>=2 else (p['left'],p['right'])
    pos=p['by'] if p['side']>=2 else p['bx']
    return (p['bmin']<=pos<=p['bmax'] and p['bmin']<p['bmax']
            and (p['bmax']<a or p['bmin']>b)
            and b-a>2*p['margin'] and p['front']<p['back'] and p['left']<p['right']
            and p['station_z']<=p['clearance']
            and ((p['station_z']==p['clearance'] and p['bz']>0) or rear_route(p))
            and max(p['bz'],p['wz'])+2<p['clearance'])

def zones(p):
    # Envelope includes all XY movements at and below the service height.
    g=p['gap']+.01
    dx,dy=(0,p['margin']) if p['side']>=2 else (p['margin'],0)
    x=min(p['bx'],p['left']+dx)
    y=min(p['by'],p['front']+dy)
    u=max(p['bx'],p['right']-dx)
    v=max(p['by'],p['back']-dy)
    head=x-p['head_l']-g,y-p['head_f']-g,u+p['head_r']+g,v+p['head_rear']+g
    beam=(y if not p['axis'] else x)-p['beam_lo']-g,(v if not p['axis'] else u)+p['beam_hi']+g
    return head,beam,p['beam'],p['axis'],min(p['station_z'],p['wz'])+p['beam_z']-g

def collision(zone,a,b,c,d,z):
    (x,y,u,v),(lo,hi),beam,axis,floor=zone
    if a<=u and c>=x and b<=v and d>=y:
        return 'голова'
    if beam and z>=floor and (a if axis else b)<=hi and (c if axis else d)>=lo:
        return 'балка'
    return ''

def route(p,x,y):
    # None leaves an axis in place. Each leg ends at a full stop.
    a,b=p['waypoint_x'],p['waypoint_y']
    return ([(a,None),(None,y),(x,None)],[(None,b),(x,None),(None,y)],
            [(x,y)],[(a,b),(x,y)])[p['approach']]
