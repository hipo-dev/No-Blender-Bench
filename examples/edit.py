"""Controlled runners for layers(frames,fps) on a private read-only clip."""
import cv2 as cv,sys,numpy as np,subprocess as sp,random,importlib.util,json,time
from pathlib import Path as P
a=sys.argv[1];random.seed(17);np.random.seed(17);cv.setNumThreads(1)
if a=='blender':
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True)
else:assert importlib.util.find_spec('bpy') is None
if len(sys.argv)>2: P('input.mp4').write_bytes(sys.stdin.buffer.read(int(sys.argv[2])))
v=cv.VideoCapture('input.mp4');fps=v.get(5);n=int(v.get(7))
frames=np.stack([v.read()[1][:,:,::-1] for i in range(n)])
v.release();frames.setflags(write=False)
n,h,w,c=frames.shape
ns={'__name__':'submission'};exec(compile(sys.stdin.buffer.read(),'submission.py','exec'),ns)
it=iter(ns['layers'](frames,fps))
if a=='blender':
 s=bpy.context.scene;s.use_nodes=True;s.render.engine='CYCLES';s.cycles.samples=1;s.cycles.use_denoising=False
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=1
 s.view_settings.view_transform='Standard';s.render.dither_intensity=0
 s.render.use_compositing=True;s.render.use_persistent_data=True
 bpy.ops.object.camera_add(location=(0,0,2));s.camera=bpy.context.object
 t=s.node_tree;t.nodes.clear()
 imgs=[];ports=[]
 for j in range(3):
  im=bpy.data.images.new('field'+str(j),width=w,height=h,alpha=True,float_buffer=True)
  im.colorspace_settings.name='Non-Color';imgs.append(im)
  node=t.nodes.new('CompositorNodeImage');node.image=im;ports.append(node.outputs[1 if j==2 else 0])
 result=ns['mix'](t,*ports)
 end=t.nodes.new('CompositorNodeComposite');t.links.new(result,end.inputs[0])
 assert len(t.nodes)>4 and all(x.is_linked for x in ports)
 lut=np.arange(256,dtype='f')/255;lut=np.where(lut<=.04045,lut/12.92,((lut+.055)/1.055)**2.4)
 def composite(i,rgb,overlay,m):
  v=np.ones((h,w,4),'f')
  for j,r in enumerate((rgb,overlay,None)):
   if j==2:v[:,:,:3]=1.;v[:,:,3]=m[::-1]
   else:v[:,:,:3]=lut[r[::-1]]
   imgs[j].pixels.foreach_set(v.ravel());imgs[j].update()
  s.frame_set(i+1);s.render.filepath=str(P('F%03d.png'%i).resolve())
  bpy.ops.render.render(write_still=True)
  return cv.imread(s.render.filepath)[:,:,::-1]
changes=[];spill=[];mattes=[]
for i,src in enumerate(frames):
 lay,m=next(it);lay=np.asarray(lay);m=np.asarray(m)
 assert lay.shape==src.shape and lay.dtype==np.uint8 and m.shape==(h,w) and np.isfinite(m).all() and m.min()>=-1.e-5 and m.max()<=1.00001
 if a=='pixel':
  y=ns['mix'](src,lay,m)
  assert y.shape==src.shape and y.dtype==np.uint8
  assert cv.imwrite('F%03d.png'%i,y[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,1])
 else:y=composite(i,src,lay,m)
 diff=np.max(np.abs(y.astype(np.int16)-src),axis=2);changes.append(float(np.mean(diff>3)))
 outside=m<=1.e-5
 spill.append([int(outside.sum()),int(((diff>3)&outside).sum())])
 mattes.append(cv.resize(m.astype('float32'),(64,64),interpolation=cv.INTER_AREA))
assert next(it,None) is None
P('delta.json').write_text(json.dumps({'change':changes,'outside_self_mask':spill}))
np.save('alpha.npy',np.array(mattes,dtype=np.float16))
assert max(changes)>0,'No material edit'
sp.run(['ffmpeg','-loglevel','error','-framerate',str(fps),'-i','F%03d.png','-frames:v',str(n),'-c:v','libx264','-threads','2','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart','movie.mp4'],check=True)
