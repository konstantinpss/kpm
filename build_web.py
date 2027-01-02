from pathlib import Path
from kpm.features import GROUPS
from kpm.geometry import MACHINE
import json
from kpm.lab import DEFAULT
from kpm import sound,studio
w=Path(__file__).resolve().parent/'web'
s=(w/'index.html').read_text(encoding='utf8')
s=s.replace('<!--LAB-->',(w/'lab.html').read_text())
s=s.replace('<!--EDDY-->',(w/'eddy.html').read_text())
s=s.replace('<!--HELP-->',(w/'help.html').read_text())
s=s.replace('<link rel="stylesheet" href="style.css">','<style>'+ (w/'style.css').read_text(encoding='utf8')+'</style>')
for n in ('analyzer','app'):
    s=s.replace('<script src="'+n+'.js"></script>','<script>\n'+(w/(n+'.js')).read_text(encoding='utf8').replace('/*STUDIO*/',(w/'studio.js').read_text().replace('/*BASE*/{}',json.dumps(studio.DEFAULT))).replace('/*LAB*/',(w/'lab.js').read_text().replace('/*MECHANICS*/',(w/'mechanics.js').read_text()).replace('/*DEFAULTS*/{}',json.dumps(DEFAULT))).replace('/*EDDY*/',(w/'eddy.js').read_text()).replace('/*SOUND*/',(w/'sound.js').read_text().replace('/*AUDIO*/{}',json.dumps([sound.DEFAULT,sound.TONES,sound.EVENTS,sound.METRICS]))).replace('/*LIGHTING*/',(w/'lighting.js').read_text()).replace('/*WIZARD*/',(w/'wizard.js').read_text()).replace('/*LANG*/',(w/'language.js').read_text().replace('/*EN*/{}',(w/'en.json').read_text())).replace('/*SCHEMA*/{}',json.dumps(GROUPS,ensure_ascii=False)).replace('/*MACHINE*/{}',json.dumps(MACHINE)).replace('/*LIB*/',(w/'profiles.js').read_text()+(w/'drawing.js').read_text()).replace('/*BEDMAP*/',(w/'bedmap.js').read_text()).replace('/*DASH*/',(w/'dashboard.js').read_text())+'\n</script>')
(w.parent/'kpm.html').write_text(s,encoding='utf8')
