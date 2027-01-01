"""Shared mesh construction for a paired CPU rendering study. Z up, camera towards +Y."""
import numpy as np, math, sys, os, json, hashlib
from math import sin,cos,pi,exp,sqrt,atan2
from functools import lru_cache
from pathlib import Path
TAU=2*pi
I=np.eye(4)
def P(x=0,y=0,z=0,ax=0,ay=0,az=0):
 a,b,c=cos(ax),cos(ay),cos(az);d,e,f=sin(ax),sin(ay),sin(az)
 return np.array([[b*c,c*d*e-a*f,a*c*e+d*f,x],[b*f,a*c+d*e*f,a*e*f-c*d,y],[-e,b*d,a*b,z],[0.,0.,0.,1.]])
def pos(q):
 return q if np.ndim(q)==2 else P(*q)
def transform(T,v):return v@T[:3,:3].T+T[:3,3]
def clamp(t):return min(1,max(0,t))
def smooth(x):
 x=clamp(x);return x*x*(3-2*x)
def unit(q):return q/max(np.linalg.norm(q),1.e-9)
def axis(a,b):
 z=unit(b-a);x=unit(np.cross([0,0,1] if abs(z[2])<.9 else [0,1,0],z))
 T=I.copy();T[:3,:3]=np.column_stack((x,np.cross(z,x),z));T[:3,3]=(a+b)*.5
 return T
@lru_cache(None)
def grid(n,r,closed=True):
 F=[]
 for j in range(r-1):
  for i in range(n if closed else n-1):
   a=j*n+i;b=j*n+(i+1)%n
   F.extend([(a,b,b+n),(a,b+n,a+n)])
 return np.array(F,np.int32)
@lru_cache(64)
def circ(n):
 a=np.arange(n)*TAU/n
 return np.cos(a),np.sin(a)
def lathe(profile,n):
 c,s=circ(n)
 V=np.array([np.stack((r*c,r*s,np.full(n,z)),1) for r,z in profile]).reshape(-1,3)
 return V,grid(n,len(profile))
def tube(path,r,n=10):
 path=np.array(path,float);axes=path[1:]-path[:-1]
 Z=np.concatenate([axes[:1],axes[:-1]+axes[1:],axes[-1:]])
 Z/=np.maximum(np.linalg.norm(Z,axis=1)[:,None],1.e-9)
 ref=np.eye(3)[np.argmin(np.max(abs(Z),axis=0))]
 X=np.cross(Z,ref);X/=np.maximum(np.linalg.norm(X,axis=1)[:,None],1.e-8)
 Y=np.cross(Z,X);c,s=circ(n)
 return (path[:,None,:]+r*(X[:,None,:]*c[None,:,None]+Y[:,None,:]*s[None,:,None])).reshape(-1,3)
def palette(v,k):
 stage=['283949','a4bac7','543f51','c7bba9'][v]
 accent=['ed5343','186cac','16a493','cc4e75'][v]
 metal=['e6b466','d99064','efe0a2','acbac9'][v]
 mats=[('143542',.34,.28),(metal,.94,.19),('18202c',.32,.22),('c47746',.9,.23),('815135',.06,.37),('f4f6fc',1,.065),(accent,.12,.25),('ffe0a2',0,.3),(stage,.05,.54),(stage,.05,.5),('fff0d6',.05,.29),('289a9f',.27,.27),('fab638',.09,.24),('e84639',.13,.25),('2c6dc3',.14,.23),('9571c5',.11,.24),('cbe8ea',.1,.21),('468751',.08,.4),('fa997b',.05,.35),('8fd4b6',.1,.34),('f7fafc',.04,.26),('70482e',0,.39),('121518',.02,.52),('dfb765',.26,.32),('b64056',.29,.2),('5c458d',.34,.23),('52c2cc',.31,.16),('8fc44f',.21,.36),('606c82',.86,.23),('dbd4e7',.05,.39),('ed9661',.06,.33),('ffcdb0',0,.35)]
 return [(*q,0.) for q in mats]
class Scene:
 def __init__(self,k,make=True):
  self.k=k;self.family=(k-1)//4+1;self.v=v=(k-1)%4
  self.parts=[];self.mats=palette(v,k);self.count=v+3
  self.sign=[1,-1,1,-1][v];self.speed=[1.,1.15,.88,1.06][v]
  self.eye=([2.3,-2.5,3.6,-1.45][v],-12,[5.55,6.65,4.85,5.95][v])
  self.target=(0,0,1.72);self.span=[5.32,5.55,5.63,5.35][v]
  self.rng=np.random.default_rng(41000+k)
  if make:
   pr=[(-16,0),(1.9,0)]+[(1.9+2.8*sin(a),2.8*(1-cos(a))) for a in np.linspace(.03,pi/2,45)]+[(4.7,18)]
   self.add(8,I,[(x,y,z) for y,z in pr for x in (-24,24)],grid(2,len(pr),False))
 def add(self,m,T,V,F,g=None,sm=True):
  V=transform(pos(T),np.asarray(V,float));F=np.asarray(F,np.int32)
  assert 0<=m<32 and np.isfinite(V).all() and F.max()<len(V)
  self.parts.append((m,V,F,g,sm))
 def lat(self,m,T,pr,g=None,n=48,sm=True):self.add(m,T,*lathe(pr,n),g,sm)
 def cyl(self,m,T,r,h,g=None,n=40,b=.014):
  a=h/2;b=min(a*.44,b,r*.32)
  self.lat(m,T,[(1e-6,-a),(r-b,-a),(r,-a+b),(r,a-b),(r-b,a),(1e-6,a)],g,n)
 def ball(self,m,T,r,g=None,n=24):
  rad=np.array(r if np.ndim(r) else [r]*3)
  V,F=lathe([(max(.00001,cos(a)),sin(a)) for a in np.linspace(-pi/2,pi/2,n//2+1)],n)
  self.add(m,T,V*rad,F,g)
 def box(self,m,T,d,g=None,b=0):
  x,y,z=np.array(d)/2
  if b:
   b=min(b,x*.45,y*.45,z*.45);V=[]
   for h,a in [(-z,b),(-z+b,0),(z-b,0),(z,b)]:
    for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]:
     V.extend([(i*(x-a),j*(y-b-a*.5),h),(i*(x-b-a*.5),j*(y-a),h)] if i==j else [(i*(x-b-a*.5),j*(y-a),h),(i*(x-a),j*(y-b-a*.5),h)])
   F=grid(8,4).tolist()
   for i in range(1,7):F.extend([(0,i+1,i),(24,24+i,25+i)])
  else:
   V=[(i*x,j*y,k*z) for k in [-1,1] for j in [-1,1] for i in [-1,1]];F=[]
   for a,c,d,e in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:F.extend([(a,c,d),(a,d,e)])
  self.add(m,T,V,F,g,False)
 def ring(self,m,T,r,w,g=None,n=48):
  self.lat(m,T,[(r+w*cos(a),w*sin(a)) for a in np.linspace(0,TAU,13)],g,n)
 def rod(self,m,a,b,r,g=None,n=16):
  a=np.array(a);b=np.array(b)
  self.cyl(m,axis(a,b),r,np.linalg.norm(b-a),g,n)
 def line(self,m,path,r,g=None,n=10):self.add(m,I,tube(path,r,n),grid(n,len(path)),g)
 def base(self,r=2.02,z=.24,m=0):
  self.cyl(m,(0,0,z/2),r,z,n=84,b=.042)
  self.ring(1,(0,0,z*.57),r,.015,n=84)
  self.cyl(2,(0,0,z+.012),r*.92,.024,n=80)
 def when(self,t):
  # Preserve endpoints and vary the trajectory's speed profile.
  return (t+(self.speed-1)*sin(t*TAU)/TAU)
 def vertices(self,v,g,f):
  if g is None:return v
  a=g(self.when(f/119))
  return transform(a,v) if a.shape==(4,4) else a
