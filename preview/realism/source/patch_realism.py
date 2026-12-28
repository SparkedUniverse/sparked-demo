import shutil,gzip,struct,json,pathlib,re
from pathlib import Path
src=Path('race-work');dst=Path('realism-work')
for p in [src/'index.html',src/'game.html',src/'favicon.png']+list((src/'assets').glob('*')):
 q=dst/p.relative_to(src);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
model=dst/'models';car=Path('city-build/car-optimized.glb').read_bytes()
for a in ['car','car_red','car_orange','car_yellow','car_green','car_blue','car_indigo','car_violet']: (model/(a+'.glb')).write_bytes(car)
p=dst/'assets/GLTFLoader-BwMWDfuw.js';s=p.read_text();s+='\nexport {il as SparkedCubeTexture};\n';p.write_text(s)
p=dst/'assets/game-B80AgukD.js';s=p.read_text()
s=s.replace('import{inject as dr2}from"https://esm.sh/@vercel/analytics";','').replace('dr2()','void 0')
s=s.replace('import{g as di,','import{SparkedCubeTexture as CubeEnv,g as di,')
s=s.replace('A.isMesh&&(A.castShadow=!0,A.receiveShadow=!0,A.material&&(A.material.roughness=.7,A.material.metalness=.3))','A.isMesh&&(A.visible=!1)')
s=s.replace('./models/maps/${a}/track.glb','./models/maps/map1/track.glb')
s=s.replace('./models/maps/${H}/decorations.glb','./models/maps/map1/decorations.glb')
a=s.index('const l2=new Set;s2.traverse',s.index('function Lr2'));b=s.index(',a.add(s2)',a)
s=s[:a]+'''const l2=new Set;s2.traverse(A=>{if(A.isMesh){A.material&&l2.add(A.material);A.receiveShadow=true;A.castShadow=['facade','roof','leaf','leaf2'].includes(A.material?.name)}}),console.log("City materials loaded")'''+s[b:]
a=s.index('function s42(){');b=s.index('function _42()',a)
s=s[:a]+'''let sparkedSun;function s42(){an.children.forEach(o=>{o.isLight&&an.remove(o)});an.add(new yr2(0xdcebff,1.20));sparkedSun=new hr2(0xffe8cb,2.5);sparkedSun.position.set(-60,100,-40);sparkedSun.castShadow=true;let sh=sparkedSun.shadow;sh.mapSize.set(1024,1024);sh.camera.left=-60;sh.camera.right=60;sh.camera.top=60;sh.camera.bottom=-60;sh.camera.near=1;sh.camera.far=230;sh.normalBias=.11;sh.bias=-.00015;an.add(sparkedSun);an.add(sparkedSun.target);let imgs=[];for(let i=0;i<6;i++){let c=document.createElement('canvas');c.width=c.height=128;let ctx=c.getContext('2d'),g=ctx.createLinearGradient(0,0,0,128);g.addColorStop(0,i===3?'#515255':'#6d91ba');g.addColorStop(.55,'#cbd7e0');g.addColorStop(.7,'#9b9c97');g.addColorStop(1,'#454d56');ctx.fillStyle=g;ctx.fillRect(0,0,128,128);if(i!==2&&i!==3){for(let x=0;x<128;x+=14){let h=12+((x*81+i*23)%38);ctx.fillStyle=['#5c656c','#aab4bb','#7c8085','#c3b9a4'][Math.floor(x/14)%4];ctx.fillRect(x,90-h,12,h)}}imgs.push(c)}let tex=new CubeEnv(imgs);tex.colorSpace='srgb';tex.needsUpdate=true;an.environment=tex;}'''+s[b:]
s=s.replace('Fn.setPixelRatio(window.devicePixelRatio)','Fn.setPixelRatio(Math.min(window.devicePixelRatio,1.5))')
s=s.replace('const H=oe.position.clone(),a=new Se;oe.getWorldDirection(a);const Q=a.clone().multiplyScalar(-10)','const H=oe.position.clone(),a=new Se;oe.getWorldDirection(a);if(sparkedSun){sparkedSun.target.position.copy(H);sparkedSun.position.copy(H).add(new Se(-60,100,-40))}const Q=a.clone().multiplyScalar(-7.6)')
s=s.replace('YO=5,UO=.1,ZO=2','YO=3.35,UO=.13,ZO=6')
s=s.replace('function nQ(){requestAnimationFrame(nQ);','function nQ(){requestAnimationFrame(nQ);window.sparkedQA=oe?{x:oe.position.x,y:oe.position.y,z:oe.position.z,gate:mt?.currentGateIndex,speed:w_,vehicle:!!bi}:null;')
s=s.replace('Vo2.copy(mt.currentGatePosition),zo2.copy(mt.currentGateQuaternion)','window.sparkedCheckpoint=mt.currentGateIndex,Vo2.copy(mt.currentGatePosition),zo2.copy(mt.currentGateQuaternion)')
p.write_text(s)
p=dst/'assets/main-Bd4B4Iui.js';s=p.read_text();s=s.replace('import{inject as Q}from"https://esm.sh/@vercel/analytics";','')
# The analytics alias is invoked exactly once by this bundle near the end.
i=s.rfind('Q()')
if i>=0:s=s[:i]+'void 0'+s[i+3:]
p.write_text(s)
n=struct.unpack_from('<I',car,12)[0];doc=json.loads(car[20:20+n]);buf=car[28+n:]
for color,vals in {'red':[.28,.014,.036,1],'orange':[.72,.18,.02,1],'yellow':[.85,.54,.025,1],'green':[.02,.26,.16,1],'blue':[.025,.13,.52,1],'indigo':[.13,.08,.56,1],'violet':[.30,.02,.49,1]}.items():
 d=json.loads(json.dumps(doc))
 for mat in d['materials']:
  if mat.get('name')=='Body_Color':mat['pbrMetallicRoughness']['baseColorFactor']=vals
 a=json.dumps(d,separators=(',',':')).encode();a+=b' '*((-len(a))%4)
 (model/f'car_{color}.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(a)+len(buf))+struct.pack('<I4s',len(a),b'BIN\0')+a+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
for file in ['index.html','game.html']:
 p=dst/file;s=p.read_text().replace('SPARKED · Signal Run 3D','SPARKED · Lambeau City Racing').replace('Lakefront Escape','Third Ward River Circuit').replace('Casino Causeway','Saint Paul Street Circuit').replace('SPARKED Signal Run is a 3D rescue race through Salk.','SPARKED Signal Run races through Lambeau, inspired by the real street plan of Milwaukee’s Historic Third Ward.')
 p.write_text(s)
p=dst/'game.html';s=p.read_text().replace('<div id="app"></div>','<div id="app"></div><div class="checkpoint-hud"><b>SPARKED / LAMBEAU</b><span id="checkpoint-label">Follow the next checkpoint</span></div><script>setInterval(()=>{const i=window.sparkedCheckpoint||0;document.getElementById("checkpoint-label").textContent=i===8?"FINISH":"Checkpoint "+(i+1)+" of 8 · W A S D · R reset"},250);</script>');p.write_text(s)
with open(dst/'assets/sparked-theme.css','a') as f:f.write('''\n.checkpoint-hud{position:absolute;top:18px;left:50%;transform:translateX(-50%);z-index:10;display:flex;flex-direction:column;gap:5px;background:rgba(8,12,22,.84);border:1px solid #8b75c6;border-radius:10px;padding:10px 18px;text-align:center;pointer-events:none;color:white;font:13px system-ui}.checkpoint-hud b{font-size:10px;letter-spacing:2px;color:#bb9eff}#speedometer .gauge{filter:drop-shadow(0 6px 14px rgba(0,0,0,.45))}.checkpoint-hud span{font-weight:600}\n''')
print('PATCHED')
