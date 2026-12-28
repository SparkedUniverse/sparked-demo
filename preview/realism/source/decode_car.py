import struct, json, DracoPy, numpy as np
from pathlib import Path
p=Path('city-build/three.glb');b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);buf=b[28+n:];oldviews=j['bufferViews']; old=j['accessors']; views=[];acc=[];out=bytearray()
def add(arr,target,typ,ct):
 arr=np.ascontiguousarray(arr); pad=(-len(out))%4;out.extend(b'\0'*pad);i=len(views);views.append({'buffer':0,'byteOffset':len(out),'byteLength':arr.nbytes,'target':target});out.extend(arr.tobytes());a={'bufferView':i,'componentType':ct,'count':len(arr),'type':typ}
 if typ=='VEC3':a.update(min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist())
 acc.append(a);return len(acc)-1
for m in j['meshes']:
 for p in m['primitives']:
  e=p.pop('extensions')['KHR_draco_mesh_compression'];v=oldviews[e['bufferView']];offset=v.get('byteOffset',0);d=DracoPy.decode(buf[offset:offset+v['byteLength']]);p['indices']=add(d.faces.reshape(-1).astype('<u4'),34963,'SCALAR',5125)
  for attr,uid in e['attributes'].items():
   a=d.get_attribute_by_unique_id(uid)['data'];p['attributes'][attr]=add(a.astype('<f4'),34962,'VEC'+str(a.shape[1]),5126)
j['bufferViews']=views;j['accessors']=acc;j['buffers']=[{'byteLength':len(out)}];j.pop('extensionsUsed',None);j.pop('extensionsRequired',None)
# No textures in base model; original materials will be improved.
j.pop('images',None);j.pop('textures',None);j.pop('samplers',None)
for m in j['materials']:
 for k in ['normalTexture','occlusionTexture','emissiveTexture']:m.pop(k,None)
 for k in ['baseColorTexture','metallicRoughnessTexture']:m.get('pbrMetallicRoughness',{}).pop(k,None)
a=json.dumps(j,separators=(',',':')).encode();a+=b' '*((-len(a))%4);out+=b'\0'*((-len(out))%4)
Path('city-build/three-uncompressed.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(a)+len(out))+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(out),b'BIN\0')+out)
print('decoded',len(out))
