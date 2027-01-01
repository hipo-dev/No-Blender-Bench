"""Studio 16. Keep the transport kernel fixed and expose optional layout support."""
def separate(center_xy,half_xy,obstacle_xy,obstacle_half_xy,gap=.04):
 x,y=center_xy
 dx=x-obstacle_xy[0];dy=y-obstacle_xy[1]
 a=half_xy[0]+obstacle_half_xy[0]+gap-abs(dx)
 b=half_xy[1]+obstacle_half_xy[1]+gap-abs(dy)
 if min(a,b)<=0:return x,y
 if a<=b:return (x+a if dx>=0 else x-a),y
 return x,(y+b if dy>=0 else y-b)
if __name__=='__main__':
 import studio15 as s
 s.Studio.separate=staticmethod(separate)
 s.host.frames=s.frames
 s.host.Canvas=s.Studio
 s.host.run(False)
