"""Write ../MV_HeadwindSensation.jsx from mv_template.jsx + timeline.py."""
import json, os
from timeline import build

here = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(here, 'mv_template.jsx'), encoding='utf-8').read()
data = json.dumps(build(), separators=(',', ':'))
out = os.path.join(here, '..', 'MV_HeadwindSensation.jsx')
# UTF-8 with BOM so After Effects reads the Korean text correctly
with open(out, 'w', encoding='utf-8-sig', newline='\r\n') as f:
    f.write(tpl.replace('/*__TIMELINE__*/', data))
print('wrote', os.path.normpath(out))
