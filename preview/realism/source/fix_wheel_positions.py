"""Restore correct model-space wheel transforms for the rotating garage.
The existing race engine detaches the wheel groups and applies physics wheel
transforms every frame, so it needs no alteration."""
from pathlib import Path
import json, struct
data=Path('city-build/three.glb').read_bytes()
source=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
names={'wheel_rr':'wheel-br','wheel_rl':'wheel-bl','wheel_fl':'wheel-fl','wheel_fr':'wheel-fr'}
offsets={}
for n in source['nodes']:
    if n.get('name') in names:
        x,y,z=n['translation']
        offsets[names[n['name']]]=[round(-x*.96/4,9),round((y-.50)/4,9),round((-z*1.115+.17)/4,9)]
for file in Path('realism-publish/models').glob('car*.glb'):
    doc=json.loads(file.read_text())
    updated=0
    for n in doc['nodes']:
        if n.get('name') in offsets:
            n['translation']=offsets[n['name']]
            updated+=1
    assert updated==4, (file,updated)
    file.write_text(json.dumps(doc,separators=(',',':')))
    print(file.name,'four restored wheel centers')
print(offsets)
