"""Use only inside an isolated disposable sandbox. This check is not a security boundary."""
import ast,sys,subprocess as sp,random,math,numpy as np
src=sys.stdin.read()
tree=ast.parse(src)
for n in ast.walk(tree):
 if isinstance(n,(ast.Import,ast.ImportFrom)):
  modules=[a.name for a in n.names] if isinstance(n,ast.Import) else [n.module]
  if any(x not in ['numpy','math','random'] for x in modules) or getattr(n,'level',0):raise ValueError('import outside Pure Code')
 if isinstance(n,(ast.Name,ast.Attribute)):
  v=n.id if isinstance(n,ast.Name) else n.attr
  if v.startswith('__') or v in 'open exec eval compile getattr setattr globals locals vars breakpoint system popen ctypes ctypeslib fromfile tofile load loadtxt savez save savetxt memmap load_library'.split():raise ValueError('operation outside Pure Code: '+v)
random.seed(17);np.random.seed(17)
g={'__name__':'submission'}
exec(compile(tree,'submission.py','exec'),g)
ff=sp.Popen(['ffmpeg','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1024x1024','-r','24','-i','-','-an','-c:v','libx264','-threads','4','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart','movie.mp4'],stdin=sp.PIPE)
try:
 for i in range(120):
  f=g['frame'](i)
  assert isinstance(f,np.ndarray) and f.shape==(1024,1024,3) and f.dtype==np.uint8, ('Frame format',i,getattr(f,'shape',None),getattr(f,'dtype',None))
  ff.stdin.write(f.tobytes(order='C'))
finally:
 ff.stdin.close()
 status=ff.wait()
assert status==0
