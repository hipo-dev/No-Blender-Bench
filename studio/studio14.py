"""Assembly-aware primitives. Uses the unmodified V13 CPU tracer and compositor."""
import sys
import engine as host
import numpy as np
from scene import unit,grid,axis,lathe
class Assembly(host.Canvas):
 def blade(self,base,tip,width,color,normal=(0,-1,0),curl=.12,vein=True):
  a=np.array(base,float);d=np.array(tip,float)-a;L=np.linalg.norm(d)
  if L<1e-7:return
  direction=d/L;u=np.cross(direction,normal)
  if np.linalg.norm(u)<.01:u=np.cross(direction,np.eye(3)[np.argmin(abs(direction))])
  u=unit(u);n=unit(np.cross(u,direction))
  t=np.linspace(0,1,15)[:,None];v=np.linspace(-1,1,7)[None,:,None]
  w=.5*width*np.maximum(.008,np.sin(t*np.pi)**.72)*(1.12-.24*t)
  center=a+t*d+curl*L*np.sin(t*np.pi)*n
  fold=(.21*abs(v)**1.5+.036*np.sin(14*t[:,None]+v)*v)*w[:,None]
  surface=center[:,None]+u*v*w[:,None]+fold*n
  self.mesh(surface.reshape(-1,3),grid(7,15,False),color,rough=.51)
  if vein:
   tone=np.array(list(bytes.fromhex(color.lstrip('#'))))
   if len(tone)==3:
    c=bytes(np.clip(tone*.86+39,0,255).astype('uint8')).hex()
    self.tube(center[:-1]+.003*width*n,width*.012,c,n=5,rough=.56)
 def fastener(self,point,normal,radius,color='b8b6aa'):
  p=np.array(point,float);n=unit(np.array(normal,float));r=radius
  self.rod(p,p+n*.39*r,r,color,metal=.79,rough=.29,n=12,bevel=.12*r)
  u=axis(p,p+n)[:3,0]
  c=p+n*.39*r
  self.rod(c-u*.68*r,c+u*.68*r,.085*r,'323132',rough=.5,n=5,bevel=0)
 def rim(self,center,size_xyz,wall,color,metal=.3,rough=.32):
  x,y,z=center;a,b,h=size_xyz;w=min(wall,.49*a,.49*b)
  for sign in [-1,1]:
   for c,dim in [((x,y+sign*(b-w)*.5,z),(a,w,h)),((x+sign*(a-w)*.5,y,z),(w,b-2*w,h))]:
    self.box(c,dim,color,metal=metal,rough=rough,bevel=min(.015,.14*w))
 def sleeve(self,a,b,outer,inner,color,metal=.5,rough=.3):
  a,b=np.array(a,float),np.array(b,float)
  h=np.linalg.norm(b-a)/2
  if h<1.e-7:return
  r=min(outer*.99,max(.001*outer,inner));e=min(.12*h,.18*(outer-r))
  profile=[(r,-h+e),(r+e,-h),(outer-e,-h),(outer,-h+e),(outer,h-e),(outer-e,h),(r+e,h),(r,h-e),(r,-h+e)]
  m=self.options(color,metal=metal,rough=rough)[0]
  self.add(m,axis(a,b),*lathe(profile,24))
if __name__=='__main__':
 host.Canvas=Assembly
 host.run(False)
