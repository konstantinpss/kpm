"""XY paths within the usable brush strip. No extrusion or Z motion."""
import math


def brush_path(p, cycles):
    n = int(cycles)
    a, b = p['left']+p['margin'], p['right']-p['margin']
    f, h = p['front'], p['back']
    y = (f+h)/2
    w = b-a
    mode = p['pattern']
    if not (1 <= n <= 8 and w > 0 and h > f):
        raise ValueError('Некорректная геометрия или число циклов')
    if mode == 0:
        return [(a+w*i/(2*n), f if i%2 else h) for i in range(2*n+1)]
    if mode == 1:
        return [(b if i%2 else a, y) for i in range(n+1)]
    if mode == 2:
        r = min(h-y,w/(2*n))
        points = [(a,y+r)]
        for i in range(n):
            x = a+w*(i+.5)/n
            for j in range(25):
                t = 2*math.pi*j/24
                points.append((x+r*math.sin(t),y+r*math.cos(t)))
        return points+[(b,y+r)]
    if mode == 3:
        return [(a+w*i/(24*n),y+(h-y)*math.cos(2*math.pi*i/24))
                for i in range(24*n+1)]
    raise ValueError('Неизвестная траектория щётки')
