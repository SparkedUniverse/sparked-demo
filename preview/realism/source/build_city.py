import os, math, heapq, random, json, struct, collections, pathlib, xml.etree.ElementTree as E
import numpy as np
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union,triangulate
from PIL import Image
from pathlib import Path
R=Path('realism-work'); R.mkdir(exist_ok=True)
rng=random.Random(1999)
tree=E.parse('city-build/osm.osm').getroot()
# Project Milwaukee's actual road centerlines and footprint polygons into local meters. Start on Water Street.
lon0,lat0=-87.909225,43.03307
def xy(lo,la):return np.array([(lo-lon0)*81385,-(la-lat0)*111132])
# Heading north along Water Street becomes +Z for original driving engine.
theta=math.atan2(.18,.984);rot=np.array([[-math.cos(theta),-math.sin(theta)],[math.sin(theta),-math.cos(theta)]])
nds={n.attrib['id']:rot@xy(float(n.attrib['lon']),float(n.attrib['lat'])) for n in tree.findall('node')}
# rotation maps north to +Z, east to -X (right-handed world).
ways=[]; graph=collections.defaultdict(list)
for w in tree.findall('way'):
 t={n.attrib['k']:n.attrib['v'] for n in w.findall('tag')}; ids=[n.attrib['ref'] for n in w.findall('nd') if n.attrib['ref'] in nds]
 if len(ids)<2:continue
 ways.append((ids,t))
 if t.get('highway') in ('tertiary','secondary','primary','unclassified','residential') and t.get('name'):
  for a,b in zip(ids,ids[1:]):
   d=float(np.linalg.norm(nds[b]-nds[a]));graph[a].append((b,d,t['name']));graph[b].append((a,d,t['name']))
def path(a,b,street):
 q=[(0,a,[a])];best={}
 while q:
  d,k,p=heapq.heappop(q)
  if k in best:continue
  best[k]=d
  if k==b:return [nds[i] for i in p]
  for v,l,n in graph[k]:
   if n==street and v not in best:heapq.heappush(q,(d+l,v,p+[v]))
 raise ValueError((a,b,street))
def route(legs):
 out=[]
 for a,b,n in legs:out.extend(path(a,b,n)[:-1])
 out.append(out[0]);return np.array(out)
# Chicago -> Buffalo or Saint Paul -> Milwaukee -> Chicago -> Water.
r1=route([('196624061','196621051','North Water Street'),('196621051','4030888074','East Buffalo Street'),('4030888074','4030887992','North Milwaukee Street'),('4030887992','196624061','East Chicago Street')])
# More northerly route, using actual Saint Paul and Broadway.
r2=route([('196624061','196640037','North Water Street'),('196640037','196640041','East Saint Paul Avenue'),('196640041','196624066','North Broadway'),('196624066','196624061','East Chicago Street')])
# Align both starting directions by exact Water Street centerline, move origin to spawn segment.
start=LineString(r1).interpolate(60); shift=np.array(start.coords[0]); a=np.asarray(LineString(r1).interpolate(65).coords[0])-shift
ang=math.atan2(a[0],a[1]);align=np.array([[math.cos(ang),-math.sin(ang)],[math.sin(ang),math.cos(ang)]])
nds={k:align@(v-shift) for k,v in nds.items()};r1=(r1-shift)@align.T;r2=(r2-shift)@align.T
# Rotate circuit order to spawn point; keep first tangent facing +Z.
def reorder(r):
 line=LineString(r);dist=line.project(Point(0,0));a=list(line.coords);d=0
 for i in range(len(a)-1):
  length=math.dist(a[i],a[i+1])
  if d+length>=dist:return np.array([(0,0)]+a[i+1:-1]+a[:i+1]+[(0,0)])
  d+=length
 return r
r1=reorder(r1);r2=reorder(r2)
print('Routes meters',LineString(r1).length,LineString(r2).length,'spawn',r1[:3])
mats={
 'ground':([.19,.21,.18,1],.95,0),'road':([.085,.094,.101,1],.98,0),'pave':([.42,.40,.36,1],.85,0),'curb':([.64,.62,.55,1],.92,0),'white':([.82,.83,.78,1],.92,0),'yellow':([.95,.67,.12,1],.92,0),'roof':([.14,.16,.17,1],.92,0),'brick':([.30,.16,.10,1],.88,0),'stone':([.49,.43,.34,1],.82,0),'metal':([.105,.13,.15,1],.72,.5),'glass':([.08,.16,.22,1],.22,.35),'water':([.035,.16,.20,1],.2,.35),'grass':([.12,.21,.10,1],.96,0),'leaf':([.08,.16,.045,1],.93,0),'leaf2':([.13,.25,.07,1],.9,0),'trunk':([.16,.105,.07,1],.95,0),'lamp':([.76,.67,.44,1],.35,.1),'gold':([.75,.38,.06,1],.32,.7),'purple':([.24,.045,.46,1],.45,.2),'cyan':([.03,.55,.68,1],.4,.15),'facade':([1,1,1,1],.83,0)}
class Mesh:
 def __init__(self):self.g=collections.defaultdict(lambda:[[],[],[],[]])
 def quad(self,k,pts,uv=None):
  # Normal and winding consistent with ordered corners.
  p=np.array(pts,dtype=float); a=np.cross(p[1]-p[0],p[2]-p[0]);norm=np.linalg.norm(a)
  if norm<1e-8:return
  n=a/norm;v,ns,us,idx=self.g[k];i=len(v);v.extend((p/8).tolist());ns.extend([n.tolist()]*len(p));us.extend(uv or [(0,0),(1,0),(1,1),(0,1)][:len(p)])
  idx.extend([i,i+1,i+2]+([i,i+2,i+3] if len(p)==4 else []))
 def flat(self,k,geom,y):
  if geom.is_empty:return
  if geom.geom_type!='Polygon':
   for g in getattr(geom,'geoms',[]):self.flat(k,g,y)
   return
  for t in triangulate(geom):
   if not geom.covers(t.representative_point()) or t.intersection(geom).area<t.area*.98:continue
   p=list(t.exterior.coords)[:3];pts=[(x,y,z) for x,z in p]
   if np.cross(np.subtract(pts[1],pts[0]),np.subtract(pts[2],pts[0]))[1]<0:pts=pts[::-1]
   self.quad(k,pts,[(x/3.5,z/3.5) for x,_,z in pts])
 def wall(self,k,a,b,y,h,uv=None):
  self.quad(k,[(a[0],y,a[1]),(b[0],y,b[1]),(b[0],y+h,b[1]),(a[0],y+h,a[1])],uv)
 def cuboid(self,k,x,y,z,w,h,d):
  p=[(x-w/2,z-d/2),(x-w/2,z+d/2),(x+w/2,z+d/2),(x+w/2,z-d/2)]
  for a,b in zip(p,p[1:]+p[:1]):self.wall(k,a,b,y,h)
  self.flat(k,Polygon(p),y+h)
 def cyl(self,k,x,z,y,h,r,top=None,n=8):
  top=r if top is None else top
  a=[(x+r*math.cos(2*math.pi*i/n),z+r*math.sin(2*math.pi*i/n)) for i in range(n)]
  b=[(x+top*math.cos(2*math.pi*i/n),z+top*math.sin(2*math.pi*i/n)) for i in range(n)]
  for i in range(n):
   v=(i+1)%n;self.quad(k,[(a[v][0],y,a[v][1]),(a[i][0],y,a[i][1]),(b[i][0],y+h,b[i][1]),(b[v][0],y+h,b[v][1])])
  self.flat(k,Polygon(b),y+h)
 def ball(self,k,x,y,z,rx,ry,rz):
  nr=5;ns=8
  for j in range(nr):
   a=-math.pi/2+j*math.pi/nr;b=-math.pi/2+(j+1)*math.pi/nr
   for i in range(ns):
    t=i*2*math.pi/ns;u=(i+1)*2*math.pi/ns
    def p(v,q):return (x+rx*math.cos(v)*math.cos(q),y+ry*math.sin(v),z+rz*math.cos(v)*math.sin(q))
    self.quad(k,[p(a,t),p(b,t),p(b,u),p(a,u)])
 def save(self,path,atlas=False,nodes=None):
  views=[];acc=[];buf=bytearray();ml=[];prims=[]
  def add(a,dtype,ct,typ,target):
   a=np.asarray(a,dtype=dtype);offset=len(buf);buf.extend(a.tobytes());buf.extend(b'\0'*((-len(buf))%4));views.append({'buffer':0,'byteOffset':offset,'byteLength':a.nbytes,'target':target});q={'bufferView':len(views)-1,'componentType':ct,'count':len(a),'type':typ}
   if typ=='VEC3':q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
   acc.append(q);return len(acc)-1
  for k,(v,ns,us,idx) in self.g.items():
   if not idx:continue
   col,rough,metal=mats[k]; material={'name':k,'pbrMetallicRoughness':{'baseColorFactor':col,'roughnessFactor':rough,'metallicFactor':metal},'doubleSided':True}
   if k=='facade' and atlas:material['pbrMetallicRoughness']['baseColorTexture']={'index':0}
   if k in ('cyan','lamp'):material['emissiveFactor']=[v*.5 for v in col[:3]]
   ml.append(material)
   # Chunk each primitive to small buffers for browser upload.
   for off in range(0,len(idx),12000):
    sub=np.array(idx[off:off+12000]);ids,sub=np.unique(sub,return_inverse=True);i=add(sub,'<u2',5123,'SCALAR',34963)
    at={'POSITION':add(np.asarray(v)[ids],'<f4',5126,'VEC3',34962),'NORMAL':add(np.asarray(ns)[ids],'<f4',5126,'VEC3',34962),'TEXCOORD_0':add(np.asarray(us)[ids],'<f4',5126,'VEC2',34962)}
    prims.append({'attributes':at,'indices':i,'material':len(ml)-1})
  doc={'asset':{'version':'2.0','generator':'Sparked map builder'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Lambeau'}],'meshes':[{'primitives':prims}],'materials':ml,'bufferViews':views,'accessors':acc,'buffers':[{'byteLength':len(buf)}]}
  if atlas:
   doc.update(images=[{'uri':n} for n in ['facades.jpg','asphalt.jpg','asphalt-normal.jpg','concrete.jpg']],textures=[{'source':i,'sampler':0 if i==0 else 1} for i in range(4)],samplers=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071},{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}])
   for mat in ml:
    k=mat['name'];pbr=mat['pbrMetallicRoughness']
    if k=='road':pbr['baseColorTexture']={'index':1};pbr['baseColorFactor']=[.62,.64,.66,1];mat['normalTexture']={'index':2,'scale':.7}
    elif k in ['pave','curb']:pbr['baseColorTexture']={'index':3};pbr['baseColorFactor']=[.65,.63,.60,1]
  saveglb(path,doc,buf)
def saveglb(path,doc,buf):
 path.parent.mkdir(parents=True,exist_ok=True);a=json.dumps(doc,separators=(',',':')).encode();a+=b' '*((-len(a))%4);buf=bytes(buf)+b'\0'*((-len(buf))%4)
 path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(a)+len(buf))+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
bounds=box(-420,-290,420,400)
roads=[];river=[];buildings=[];parks=[]
for ids,t in ways:
 p=[tuple(nds[i]) for i in ids];line=LineString(p)
 if not bounds.intersects(line):continue
 h=t.get('highway')
 if h in ('tertiary','secondary','primary','unclassified','residential','service') and t.get('layer','0')=='0':
  width=12 if h in ('tertiary','secondary','primary') else 8 if h!='service' else 5
  if t.get('oneway')=='yes':width*=.7
  roads.append((line,width,t))
 if t.get('waterway')=='river':river.append(line.buffer(17 if t.get('name')=='Milwaukee River' else 20))
 if ids[0]==ids[-1] and len(ids)>3:
  poly=Polygon(p).buffer(0)
  if poly.geom_type!='Polygon' or poly.area<8:continue
  if 'building' in t and t.get('building') not in ('roof','bridge','shed','service') and poly.area>30:buildings.append((poly,t))
  if t.get('landuse')=='grass' or t.get('leisure') in ('park','garden'):parks.append(poly)
# waterfront uses true mapped river centerlines, clipped to district.
water=unary_union(river).intersection(bounds)
roadgeom=unary_union([p.buffer(w/2,cap_style=2,join_style=1) for p,w,t in roads]).intersection(bounds)
sidewalk=unary_union([p.buffer(w/2+2.4,cap_style=2,join_style=1) for p,w,t in roads]).intersection(bounds).difference(roadgeom).difference(water)
world=Mesh();c=Mesh()
land=bounds.difference(water)
world.flat('ground',land,-.06);world.flat('water',water,-.28)
c.flat('road',land.union(roadgeom),0)
world.flat('pave',sidewalk,.065);world.flat('road',roadgeom,.012)
for park in parks:world.flat('grass',park.difference(roadgeom),.025)
# Real road centerline dashes, edge markings, street lamps, sidewalks and detailed crossings.
for line,width,t in roads:
 if width<7:continue
 for d in np.arange(4,line.length-4,10):
  a=line.interpolate(d);b=line.interpolate(min(line.length,d+4))
  world.flat('yellow' if t.get('oneway')!='yes' else 'white',LineString([a,b]).buffer(.10,cap_style=2),.027)
 for d in np.arange(12,line.length-8,25):
  a=np.array(line.interpolate(d).coords[0]);b=np.array(line.interpolate(min(line.length,d+1)).coords[0]);v=b-a;v/=max(np.linalg.norm(v),.001);n=np.array([-v[1],v[0]])
  for sign in [-1,1]:
   pos=a+n*sign*(width/2+1.4);x,z=pos
   if water.contains(Point(x,z)) or any(p.contains(Point(x,z)) for p,t in buildings):continue
   world.cyl('metal',x,z,.08,5.1,.085,.045,8)
   world.cuboid('metal',x,5.05,z,.58,.095,.14);world.cuboid('lamp',x,4.98,z,.48,.07,.19)
 # edge lines subtle
 for side in [-1,1]:
  l=line.offset_curve(side*(width/2-.25));world.flat('white',l.buffer(.075,cap_style=2),.025)
# Buildings follow genuine footprint, heights and material typology. Draw textured facades, parapets and rooftop utilities.
for poly,t in buildings:
 if not bounds.intersects(poly):continue
 try:levels=float(t.get('building:levels',0))
 except:levels=0
 if levels<=0:levels=rng.choice([2,3,4,5,6,7])
 try:h=float(t.get('height','').split()[0])
 except:h=3.45*levels
 h=max(5,min(h,55))
 p=list(poly.exterior.coords)[:-1]
 # force clockwise x/z exterior for outward normals.
 if poly.exterior.is_ccw:p=p[::-1]
 tile=0 if t.get('building')=='industrial' else rng.choices([0,1,2,3],[3,4,1,3])[0]
 if levels>=8:tile=2
 for a,b in zip(p,p[1:]+p[:1]):
  L=math.dist(a,b)
  if L<.4:continue
  k=max(1,round(L/15));a=np.array(a);b=np.array(b)
  for i in range(k):
   aa=a+(b-a)*i/k;bb=a+(b-a)*(i+1)/k
   u0=(tile%2)*.5+.004;u1=u0+.492;v0=(tile//2)*.5+.004;v1=v0+.492
   rows=max(1,round(h/13.5))
   for r in range(rows):
    world.wall('facade',aa,bb,.08+h*r/rows,h/rows,[(u0,v1),(u1,v1),(u1,v0),(u0,v0)])
  c.wall('road',a,b,0,h)
  world.wall('stone' if tile in (2,3) else 'brick',a,b,h,.45)
 world.flat('roof',poly,h+.15)
 # Framed mechanical bulkheads with vents
 q=poly.representative_point();x,z=q.x,q.y
 if poly.area>120:
  world.cuboid('roof',x,h+.15,z,min(5,math.sqrt(poly.area)*.24),1.6,min(4,math.sqrt(poly.area)*.19));world.cuboid('metal',x,h+1.77,z,1.3,.25,1.2)
# Actual parks and urban vegetation
def addtree(x,z,seed):
 rr=random.Random(seed);h=rr.uniform(3.2,5.2);world.cyl('trunk',x,z,.08,h*.7,.12,.075,8)
 for dx,dz,dy,r in [(0,0,.6,1.35),(.8,0,.18,1),(-.66,.25,.4,1.1),(.1,.78,.45,.95),(.2,-.7,.4,1.0)]:
  world.ball('leaf' if rr.random()<.5 else 'leaf2',x+dx,h*.75+dy,z+dz,r,1.55,r)
for n in tree.findall('node'):
 t={x.attrib['k']:x.attrib['v'] for x in n.findall('tag')}
 if t.get('natural')=='tree' and n.attrib['id'] in nds:
  x,z=nds[n.attrib['id']]
  if bounds.contains(Point(x,z)) and not roadgeom.contains(Point(x,z)):addtree(x,z,int(n.attrib['id']))
for p in parks:
 if p.area<70:continue
 q=p.representative_point();addtree(q.x,q.y,int(abs(q.x)*100))
# Corners, marked pedestrian crossings, traffic signals and street trees.
intersections=[]
for id,adj in graph.items():
 names={v[2] for v in adj}
 if len(names)<2 or id not in nds:continue
 x,z=nds[id];p=Point(x,z)
 if not bounds.contains(p) or not roadgeom.contains(p) or any(math.dist((x,z),q)<14 for q in intersections):continue
 intersections.append((x,z))
 # Each actual intersection receives markings aligned to its mapped street axes.
 used=[]
 for node,dist,name in adj:
  if node not in nds:continue
  d=nds[node]-nds[id];d=d/max(np.linalg.norm(d),.001)
  if any(abs(np.dot(d,v))>.93 for v in used):continue
  used.append(d);n=np.array([-d[1],d[0]])
  for side in [-1,1]:
   center=np.array([x,z])+d*side*7
   if not roadgeom.contains(Point(center)):continue
   for k in range(-3,4):
    a=center+n*k*1.2;b=a+d*.55
    world.flat('white',LineString([a,b]).buffer(.35,cap_style=2),.034)
   pole=center+n*side*6.6;px,pz=pole
   if any(b.contains(Point(px,pz)) for b,t in buildings):continue
   world.cyl('metal',px,pz,.07,4.8,.085,.065,7)
   world.cuboid('yellow',px,4.2,pz,.46,.74,.38)
   world.cuboid('metal',px,4.28,pz-.20,.29,.61,.05)
   world.cuboid('leaf2',px,4.34,pz-.235,.14,.14,.03)
# Tree pits/green street furniture in sidewalks, in addition to actual mapped trees.
for line,width,t in roads:
 if width<8 or t.get('highway')=='service':continue
 for d in np.arange(17,line.length-12,40):
  a=np.array(line.interpolate(d).coords[0]);b=np.array(line.interpolate(min(line.length,d+1)).coords[0]);v=b-a;v/=max(np.linalg.norm(v),.001);n=np.array([-v[1],v[0]])
  sign=1 if rng.random()<.5 else -1;x,z=a+n*sign*(width/2+1.45)
  pt=Point(x,z)
  if not sidewalk.contains(pt) or any(p.distance(pt)<1.5 for p,t in buildings) or water.distance(pt)<2 or any(pt.distance(Point(*q))<8 for q in intersections):continue
  if rng.random()<.75:
   world.cuboid('brick',x,.07,z,1.3,.08,1.3);addtree(x,z,int(abs(x*13+z*41)))
  else:
   world.cuboid('metal',x,.07,z,.11,.43,.115)
   world.cuboid('brick',x,.5,z,1.6,.11,.5);world.cuboid('brick',x,.8,z,1.6,.33,.11)
# Distant original downtown skyline; not playable scenery, visually distinguishes the river district.
for x,z,w,d,h in [(-65,470,33,26,92),(-98,495,27,30,118),(-20,530,31,29,75),(28,465,27,26,69),(68,520,33,27,96),(-148,500,44,32,65),(-190,460,23,24,54),(129,520,27,28,72)]:
 world.cuboid('glass' if h>80 else 'stone',x,-.1,z,w,h,d)
 for y in np.arange(6,h-2,3.7):
  for k in [-1,1]:
   world.cuboid('glass',x,y,z+k*(d/2+.04),w*.94,2.25,.10)
   world.cuboid('glass',x+k*(w/2+.04),y,z,.10,2.25,d*.94)
 world.cuboid('roof',x,h,z,w*.52,2.9,d*.52)
# Original spired historic civic tower with setbacks on horizon.
world.cuboid('brick',40,0,515,18,42,18);world.cuboid('stone',40,42,515,11,24,11)
world.cyl('roof',40,515,66,19,6,.1,8)
# Riverwalk retaining wall and detailed guardrail on dry shore.
for rg in getattr(water,'geoms',[water]):
 if rg.geom_type!='Polygon':continue
 coords=list(rg.exterior.coords)
 for a,b in zip(coords,coords[1:]):
  if math.dist(a,b)<.2 or bounds.boundary.distance(Point(a))<.2:continue
  segment=LineString([a,b]);p=segment.interpolate(.5,normalized=True);x,z=p.x,p.y
  if roadgeom.distance(p)<2:continue
  world.wall('stone',a,b,-.6,.7);world.wall('metal',a,b,.83,.08)
  for d in np.arange(0,segment.length,3.2):
   q=segment.interpolate(d);world.cyl('metal',q.x,q.y,.05,.86,.035,.035,6)
# Add original Sparked event banners near starting district, without modifying existing race mechanics.
for x,z in [(-8,7),(8,7),(-8,36),(8,36)]:
 world.cyl('metal',x,z,.1,4.6,.06,.06,8);world.cuboid('purple',x,2.6,z,.82,1.9,.07);world.cuboid('gold',x,4.15,z,.82,.12,.08)
dest=R/'models/maps/map1';dest.mkdir(parents=True,exist_ok=True)
world.save(dest/'decorations.glb',atlas=True);c.save(dest/'track.glb')
im=Image.open(next(Path('generated_images').glob('*.png'))).convert('RGB');im.save(dest/'facades.jpg',quality=87,optimize=True)
# Adapt original eight checkpoint model and preserve original game checkpoint trigger contract.
b=Path('race-work/models/maps/map1/gates.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);gb=b[28+n:]
for mapid,r in [('map1',r1),('map2',r2)]:
 folder=R/'models/maps'/mapid;folder.mkdir(parents=True,exist_ok=True);line=LineString(r);doc=json.loads(json.dumps(g))
 for i,node in enumerate(doc['nodes']):
  d=(i+1)*line.length/8
  if i==7:d=line.length-.01
  p=np.array(line.interpolate(d).coords[0]);a=np.array(line.interpolate(max(0,d-2)).coords[0]);b=np.array(line.interpolate(min(line.length,d+2)).coords[0]);v=b-a;angle=math.atan2(v[0],v[1])
  node['translation']=[p[0]/8,0,p[1]/8];node['rotation']=[0,math.sin(angle/2),0,math.cos(angle/2)]
  node['scale']=[2.3,2.3,2.3]
 saveglb(folder/'gates.glb',doc,gb)
 # Minimap reads mesh vertex order, only needs a path sequence.
 m=Mesh()
 for i in range(0,len(r)-1):
  a,b=r[i:i+2];m.quad('white',[(a[0],0,a[1]),(b[0],0,b[1]),(b[0]+.02,0,b[1]+.02)])
 m.save(folder/'track-outline.glb')
# Files shared between both maps at runtime.
print('Scenery buildings',len(buildings),'roads',len(roads),'atlas',im.size)
