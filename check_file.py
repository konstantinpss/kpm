"""Offline XY review with the same geometry and parser as the Klipper module."""
import argparse
import json
import os
from kpm.analyzer import scan, measured, zones
from kpm.settings import validate, migrate

def main():
    parser=argparse.ArgumentParser(description='KPM · проверка G-кода без запуска печати')
    parser.add_argument('file',help='путь к файлу G-кода')
    parser.add_argument('--config',default='~/printer_data/config/kpm.json')
    args=parser.parse_args()
    try:
        with open(os.path.expanduser(args.config)) as f:
            p=migrate(json.load(f)['settings'])
        validate(p)
        if not measured(p):
            raise ValueError('Сначала сохраните размеры головы в панели KPM')
        head=zones(p)[0]
        print('Зона проверки X %.2f…%.2f, Y %.2f…%.2f мм' % (head[0],head[2],head[1],head[3]))
        with open(args.file,'rb') as f:
            r=scan(f,p)
        if 'bounds' in r:
            print('Верх экструзии %.3f мм, конечный Z %.3f мм' % (r['top'],r['end_z']))
            x,y,rgt,b=r['bounds']
            print('Проекция %.2f × %.2f мм, X %.2f…%.2f, Y %.2f…%.2f' % (rgt-x,b-y,x,rgt,y,b))
        print(r['reason'])
        return 0 if r['ok'] else 1
    except (OSError,ValueError,TypeError,KeyError) as e:
        print('Проверка невозможна —',e)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
