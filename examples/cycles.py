"""In a private state directory on an isolated CPU host. Read only this arm's program."""
import sys,os,math,time,random,json,subprocess as sp,hashlib
from pathlib import Path
import numpy as np
arm='blender'
start=time.perf_counter()
random.seed(17);np.random.seed(17)
if arm=='blender':
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True)
else:
 import importlib.util
 assert importlib.util.find_spec('bpy') is None
import cv2 as cv
cv.setNumThreads(1)
source=sys.stdin.read()
ns={'__name__':'submission'}
exec(compile(source,'program.py','exec'),ns)
if arm=='blender':
 ns['build']()
 s=bpy.context.scene;assert s.camera is not None
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=10;s.cycles.use_denoising=True
 s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=4
 s.render.use_persistent_data=True;s.render.threads_mode='FIXED';s.render.threads=64
 s.frame_start=1;s.frame_end=120;s.frame_step=1
 s.render.resolution_x=s.render.resolution_y=1024;s.render.resolution_percentage=100;s.render.fps=24
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=1
 s.render.use_file_extension=True;s.render.filepath=str(Path.cwd()/'F###')
 bpy.ops.render.render(animation=True)
else:raise ValueError
if arm not in ('v7','v8'):
 sp.run(['ffmpeg','-loglevel','error','-framerate','24','-start_number',str(int(arm=='blender')),'-i','F%03d.png','-frames:v','120','-c:v','libx264','-threads','2','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart','movie.mp4'],check=True)
Path('done').write_text(str(time.perf_counter()-start))
