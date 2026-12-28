from pathlib import Path
import json,struct,shutil,gzip
base=Path('realism-work');out=Path('realism-publish');out.mkdir(exist_ok=True)
for rel in ['index.html','game.html','favicon.png','assets/main-Bd4B4Iui.js','assets/GLTFLoader-BwMWDfuw.js','assets/game-CNX8W6Fa.css','assets/main-mH0DfUls.css','assets/sparked-theme.css','models/maps/map1/track.glb','models/maps/map1/gates.glb','models/maps/map2/gates.glb','models/maps/map1/track-outline.glb','models/maps/map2/track-outline.glb','models/maps/map1/facades.jpg']:
 p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(base/rel,p)
for src in (base/'models/maps/map1').glob('*.jpg'):
 shutil.copyfile(src,out/'models/maps/map1'/src.name)
def split(raw,parent,prefix,size=450*1024):
 parent.mkdir(parents=True,exist_ok=True);names=[]
 for i in range(0,len(raw),size):
  name=f'{prefix}-{i//size}.part';(parent/name).write_bytes(raw[i:i+size]);names.append(name)
 return names
# Compact actual city scene streamed through browser's native gzip decompression.
city=split(gzip.compress((base/'models/maps/map1/decorations.glb').read_bytes(),compresslevel=6),out/'models/maps/map1','district')
# Source city loader extension, inherits original Three.js version.
p=out/'assets/GLTFLoader-BwMWDfuw.js';s=p.read_text()
s+='''\nconst cityParts='''+json.dumps(city)+''';const originalLoad=b_.prototype.load;let cityPromise; b_.prototype.load=function(url,onLoad,onProgress,onError){if(typeof url==='string'&&/models\\/maps\\/map[12]\\/track\\.glb$/.test(url)){url=url.replace('/map2/','/map1/')}if(typeof url!=='string'||!url.endsWith('/decorations.glb'))return originalLoad.call(this,url,onLoad,onProgress,onError);let base=new URL('./models/maps/map1/',document.baseURI).href,manager=this.manager;manager.itemStart(url);if(!cityPromise)cityPromise=Promise.all(cityParts.map(n=>fetch(base+n).then(r=>{if(!r.ok)throw Error('District asset '+n+' '+r.status);return r.arrayBuffer()}))).then(parts=>new Response(new Blob(parts).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());cityPromise.then(bytes=>this.parse(bytes,base,result=>{try{onLoad(result)}finally{manager.itemEnd(url)}},err=>{manager.itemError(url);manager.itemEnd(url);onError?.(err)})).catch(err=>{manager.itemError(url);manager.itemEnd(url);onError?.(err)});};\n'''
p.write_text(s)
# Car manifests share all mesh buffers; no duplicated car per color.
def read(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
j,buf=read(base/'models/car_red.glb');groups=[];g=bytearray()
for v in j['bufferViews']:
 offset=v.get('byteOffset',0);n=v['byteLength'];pad=(-len(g))%4
 if len(g)+pad+n>450*1024 and g:groups.append(g);g=bytearray();pad=0
 g+=b'\0'*pad;v['buffer']=len(groups);v['byteOffset']=len(g);g+=buf[offset:offset+n]
groups.append(g);j['buffers']=[]
for i,g in enumerate(groups):
 name=f'car-mesh-{i}.bin';(out/'models'/name).write_bytes(g);j['buffers'].append({'uri':name,'byteLength':len(g)})
for p in base.glob('models/car*.glb'):
 color,_=read(p);j['materials']=color['materials'];(out/p.relative_to(base)).write_text(json.dumps(j,separators=(',',':')))
# Large existing engine is transferred compressed, then executed unchanged except the verified rendering hooks.
engine=split(gzip.compress((base/'assets/game-B80AgukD.js').read_bytes(),6),out/'assets','engine')
(out/'assets/boot.js').write_text('''const parts='''+json.dumps(engine)+''';try{const buffers=await Promise.all(parts.map(n=>fetch(new URL(n,import.meta.url)).then(r=>{if(!r.ok)throw Error('Engine part '+n+' '+r.status);return r.arrayBuffer()})));let code=await new Response(new Blob(buffers).stream().pipeThrough(new DecompressionStream('gzip'))).text();code=code.replace('./GLTFLoader-BwMWDfuw.js',new URL('./GLTFLoader-BwMWDfuw.js',import.meta.url).href);const u=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));await import(u)}catch(e){console.error(e);document.querySelector('.loading-text').textContent='Game loading error: '+e.message;}''')
p=out/'game.html';p.write_text(p.read_text().replace('./assets/game-B80AgukD.js','./assets/boot.js'))
# Static lobby with no duplicate city meshes, retain original working lobby/garage/selection.
p=out/'assets/main-Bd4B4Iui.js';s=p.read_text();x=s.index('let E;document.addEventListener("DOMContentLoaded",()=>{E=new R("map1")');s=s[:x]+'''window.addEventListener("DOMContentLoaded",()=>{let el=document.getElementById("loading-screen");if(el){el.style.opacity="0";setTimeout(()=>el.style.display="none",350)}});''';p.write_text(s)
# Add data and code for transparent asset reuse.
(out/'source').mkdir(exist_ok=True)
shutil.copyfile('city-build/osm.osm.gz',out/'source/third-ward.osm.gz')
for name in ['build_city.py','decode_car.py','prepare_car.py','patch_realism.py','package_realism.py']:shutil.copyfile(Path('city-build')/name,out/'source'/name)
(out/'THIRD_PARTY_NOTICES.md').write_text('''# SPARKED – Lambeau City Racing
Original racing engine: MIT web-racing foundation; existing game mechanics retained.
City data: © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright. Source geographic subset is included in source/third-ward.osm.gz; the geographic database is available under ODbL. Buildings and streets are adapted into fictional Lambeau. Original facade texture atlas created for this project. Photographic asphalt, concrete and sky materials from Poly Haven (CC0): https://polyhaven.com/a/asphalt_02, https://polyhaven.com/a/concrete_floor_02, https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky.
Sports car: Ferrari 458 Italia model by vicent091036, original https://sketchfab.com/models/57bf6cc56931426e87494f554df1dab6, distributed with three.js examples https://threejs.org/examples/webgl_materials_car.html. Model credits reporting Creative Commons Attribution 4.0 or CC0: https://www.maxpark.net/pp2-vehicle-credits.html. Adaptations: mesh decimation, materials, proportions, wheel separation, game integration. Original listing is unavailable; third-party licensing credit retained for verification. No endorsement by Ferrari.
''')
for f in ['index.html','game.html']:
 p=out/f;s=p.read_text().replace('</body>','<a href="THIRD_PARTY_NOTICES.md" style="position:fixed;bottom:5px;right:5px;z-index:1000;font:10px system-ui;color:#ddd;background:#13131c;padding:3px 6px;text-decoration:none">© OpenStreetMap contributors · Credits</a></body>');p.write_text(s)
print('FILES',len(list(out.rglob('*'))),'bytes',sum(p.stat().st_size for p in out.rglob('*') if p.is_file()))
