"""Build the V13 streaming tracer from the pinned V8 source in an isolated build folder."""
from pathlib import Path
s=Path('v8.cpp').read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace('32\n#else\n12','512\n#else\n12')
replace('center;int m;};','center;int m;int tag=0;};')
replace('int m=-1;V n;};','int m=-1;V n;int tag=0;};')
replace('q.B*u+q.C*v};ok=true;', 'q.B*u+q.C*v,q.tag};ok=true;')
s=s[:s.index('V emitter,')]+"""
struct Glow{V center,radiance;};
vector<Glow> sources;
V panelIrradiance(V p,V normal){
 V sum{};
 for(auto &g:sources){
  V dir=g.center-p;float d2=dir.dot(dir);
  sum=sum+g.radiance*(sat(normal.dot(dir.unit()))*.12f/(d2+.32f));
 }
 return sum;
}
"""+s[s.index('V directLighting('):]
s=s[:s.index(' float facing=fabs(emitN')]+''' return m.base*m.em;
'''+s[s.index('\n}',s.index(' float facing=fabs(emitN')):]
s=s[:s.index('int main(')]+"""
int main(){
 static_assert(sizeof(Mat)==24 && sizeof(V)==12);
 k=1;bakeFilm();
 V initial;float scale;
 if(!fread(&initial,12,1,stdin)||!fread(&scale,4,1,stdin))return 1;
 anchor(initial,scale);
 const int n=1024,arg=2;
 vector<unsigned char> pixels(n*n*3),clean;vector<Sample> buf(n*n);
 vector<Blurred> low(n*n/4);
 vector<Hit> fixed(n*n);vector<Primary> vis(n*n);vector<Blurred> tmp(n*n);
 vector<float> depths(n*n);
 vector<unsigned short> ids(n*n);
 while(fread(&frame,4,1,stdin)==1){
  int count; V eye,aim;float span;
  if(frame<0||frame>=120||!fread(&count,4,1,stdin)||count<=0||count>1000000||
     !fread(&eye,12,1,stdin)||!fread(&aim,12,1,stdin)||!fread(&span,4,1,stdin)||
     !fread(mat,sizeof(mat),1,stdin))return 2;
  V z=(aim-eye).unit(),x=z.cross({0,0,1}).unit(),y=x.cross(z);
  for(auto &tree:trees){tree.nodes.clear();tree.tris.clear();}
  sources.clear();V centers[512]{};int samples[512]{};
  for(int j=0;j<count;j++){
   V q[6];float props[2];
   if(!fread(q,sizeof(q),1,stdin)||!fread(props,8,1,stdin))return 3;
   int m=int(props[0]);if(m<0||m>=512)return 4;
   V c=(q[0]+q[1]+q[2])*(1.f/3);
   trees[m==8?0:1].tris.push_back({q[0],q[1]-q[0],q[2]-q[0],q[3],q[4],q[5],c,m,int(props[1])});
   if(mat[m].em>0){centers[m]=centers[m]+c;samples[m]++;}
  }
  for(int m=0;m<512 && sources.size()<8;m++)if(samples[m])
   sources.push_back({centers[m]*(1.f/samples[m]),mat[m].base*mat[m].em});
  for(auto &tree:trees)if(!tree.tris.empty())tree.build(0,tree.tris.size());
  auto floorLight=ground(n,eye,x,y,z,span);
"""+s[s.index('  auto origin=[&]'):]
replace('false,dist,0,1);','false,dist,0,2);')
replace('if(h.m<0)h=background;', 'if(h.m<0)h=background;depths[j*n+i]=h.t;ids[j*n+i]=h.tag;')
replace('clean.size(),stdout);fflush(stdout);','clean.size(),stdout);fwrite(depths.data(),4,n*n,stdout);fwrite(ids.data(),2,n*n,stdout);fflush(stdout);')
# Preserve linear albedo under the specular coat. The 3D stripe rotates via
# its world space axis and contributes to both direct and reflected light.
replace('int frame,k;', '''int frame,k;
float smooth(float t); struct Coat{V axis,band;float width;};
Coat coats[512];
V paint(Mat m,int slot,V n){
 const auto &q=coats[slot];
 if(q.width<=0)return m.base;
 float w=smooth(.5f+(q.width-fabs(q.axis.dot(n)))*95);
 return mix(m.base,q.band,w);
}''')
replace('!fread(mat,sizeof(mat),1,stdin)', '!fread(mat,sizeof(mat),1,stdin)||!fread(coats,sizeof(coats),1,stdin)')
replace('V base=m.base;', 'm.base=paint(m,h.m,n); V base=m.base;')
replace('V n=normalAt(h,d);V r=', 'V n=normalAt(h,d);m.base=paint(m,h.m,n);V r=')
replace('V reflected=m.base*directLighting','V reflected=paint(m,h.m,normalAt(h,d))*directLighting')
replace('float spread=.004f+1.95f*alpha;', 'float spread=.007f+1.79f*alpha;')
replace('V diffuse{};', '''bool coated=coats[h.m].width!=0;
 if(coated){
    float facing=sat(n.z*.5f+.5f);
    spec=spec*(1.25f+.55f*(1-facing));
    detail=detail*(2.05f+1.15f*(1-ndv));
 }
 V diffuse{};''')
replace('diffuse=base*energy*','diffuse=base*energy*(coated?.72f:1.f)*')
replace('ao=1-.91f*f;', 'ao=1-.76f*f;')
replace('visibility=1-.934f*blocked/probes;', 'visibility=1-.86f*blocked/probes;')
replace('x*1.055f','x*.89f')
replace('1.67f*x+.044f','1.61f*x+.045f')
replace('2.45,4.6,485','3.25,4.9,545')
replace('.72,5.8,345','1.25,4.7,278')
replace('3.8,1.15,600','4.8,1.22,512')
replace('.48,4.7,230','.64,3.5,145')
replace('3.2,2.5,180','3.7,2.5,126')
replace('sum+=luma(flux);','sum+=luma(flux);')
# Lock the lamp rig to the opening composition. Preserve projected area
# and the per-unit-area radiance as scene scale changes.
replace('const Lamp lights[]={','Lamp lights[]={')
replace('const V world=', '''void anchor(V target,float span){
 static bool done=false;
 if(done)return;
 done=true;
 float scale=max(.72f,min(1.65f,span/5.32f));
 V shifted={target.x,target.y,max(1.55f*scale,target.z)};
 for(auto &lamp:lights){
   lamp.p=shifted+(lamp.p-V{0,0,1.6f})*scale;
   lamp.w*=scale;lamp.h*=scale;
 }
}
const V world=''')
replace('  auto floorLight=ground','  anchor(aim,span);\n  auto floorLight=ground')
# One visibility solution on the flat receiving floor. On the curve
# transition back to direct probes instead of multiplying full shadows.
replace('int probes=(bg&&count==1&&p.z<.005f)?2:1;', '''float sweep=bg&&p.z<.005f?smooth((1.90f-p.y)/.70f):0.f;
 if(sweep>.999f){visibility=1;return color;}
 int probes=1;''')
replace('visibility=1-.86f*blocked/probes;', 'visibility=1-.86f*(1-sweep)*blocked/probes;')
replace('(.76f-.025f*fill)*f+(.99f-.043f*fill)*proximity','(.65f-.05f*fill)*f+(.55f-.09f*fill)*proximity')
replace('min(.89f-.029f*fill,','min(.78f-.04f*fill,')
replace('max(.18f,1-1.01f*v)','max(.22f,1-v)')
replace('V energy=(lit*1.08f', '''if(bg&&p.z<.005f)ao=.48f+.52f*ao;
    V energy=(lit*1.08f''')
# Distinguish soft wax from clear resin. Approximate scattered light
# using a wrapped diffuse response and a warm edge term.
replace('bool coated=coats[h.m].width!=0;', 'bool wax=coats[h.m].width < -1.5f; bool coated=!wax && coats[h.m].width!=0;')
replace('spec=spec*(.33f+.67f*ao);', '''if(wax){
      V fill=directLighting(p,(n+V{0,0,.55f}).unit());
      diffuse=mix(diffuse,base*fill*V{1.f,.81f,.61f},.18f);
      diffuse=diffuse+base*V{.19f,.10f,.046f}*(sq(1-ndv)+.18f);
      detail=detail*.65f;
    }
    spec=spec*(.33f+.67f*ao);''')
replace('coated?.72f:1.f','coated?.81f:1.f')
replace('2.05f+1.15f*(1-ndv)','1.78f+1.08f*(1-ndv)')
replace('spec=spec*(1.25f+.55f*(1-facing));','spec=spec*(1.32f+.72f*(1-facing));')
# A rough receiving plane has a constant normal. Use the ground buffer for
# visibility and deterministic diffuse radiance. The weave is evaluated AFTER
# interpolation in world coordinates with a grazing-angle attenuation.
replace('if(z.z>-.01f)return result;', 'if(trees[0].tris.empty()||z.z>-.01f)return result;')
replace('if(p.y>1.90f || p.y< -12.f)continue;', 'if(mat[8].rough<.99f && (p.y>1.90f || p.y< -12.f))continue;')
replace('raw[j*m+i]=smooth((1.90f-p.y)/.70f)*','raw[j*m+i]=(mat[8].rough>=.99f?1.f:smooth((1.90f-p.y)/.70f))*')
replace('false,dist,0,2);','false,dist,1,2);')
replace('V base=m.base;', '''V base=m.base;
 if(h.m==8&&m.rough>=.99f){
   return {base*(directLighting(p,n)*1.08f+W*.31f)+W*.004f,n,h.t,h.m};
 }''')
replace('c=mix(c,W*luma(c),.115f*matte);','''c=mix(c,W*luma(c),.115f*matte);
       if(mat[8].rough>=.99f && mat[8].metal>0){
          V p=origin(i+.5f,j+.5f)+z*vis[ix].t;
          float contrast=mat[8].metal*sat(6.f/(span+.1f))*sat(-z.z*1.9f);
          c=c*(1+contrast*(sinf(301*p.x+84*p.y)*cosf(223*p.y-51*p.x)+.47f*sinf(137*p.x+153*p.y)));
       }''')
# Filter fine band transitions on curved surfaces without moving the stripe.
replace(')*95);',')*67);')
# In-process canonical material frame and an antialiased monochrome atlas.
# Decals contribute to bounced colour too, before specular and camera response.
s='#include <sys/mman.h>\n'+s
replace('int main(){','int main(int argc,char **argv){')
replace(' const int n=1024,arg=2;', ''' const int n=1024,arg=2;
 if(argc!=2)return 12;
 auto film=(unsigned char*)mmap(nullptr,n*n*9,PROT_READ|PROT_WRITE,MAP_SHARED,atoi(argv[1]),0);
 if(film==MAP_FAILED)return 13;''')
replace('fwrite(clean.data(),1,clean.size(),stdout);fwrite(depths.data(),4,n*n,stdout);fwrite(ids.data(),2,n*n,stdout);fflush(stdout);','''memcpy(film,clean.data(),n*n*3);
  memcpy(film+n*n*3,depths.data(),n*n*4);
  memcpy(film+n*n*7,ids.data(),n*n*2);
  putchar('R');fflush(stdout);''')
replace('Coat coats[512];','''Coat coats[512];
struct Stamp { V front,up; unsigned char atlas[96*96]; };
Stamp stamps[512];int ink[512];
V imprint(V base,int slot,V normal){
 const auto& a=stamps[slot];
 float front=a.front.dot(normal),up=a.up.dot(normal),x=a.up.cross(a.front).dot(normal);
 if(ink[slot]==2){
  float d=max(abs(x),max(abs(up),abs(front)));
  return mix(base,V{.53f,.009f,.007f},smooth((d-.9971f)*930));
 }
 if(abs(front)<.919f)return base;
 if(front<0)x=-x;
 float r2=x*x+up*up;
 float border=smooth((.133f-r2)*82);
 if(border<=0)return base;
 float u=min(94.99f,max(.0f,47.5f+129*x)),v=min(94.99f,max(.0f,47.5f-129*up));
 int i=(int)u,j=(int)v;
 auto q=&a.atlas[j*96+i];
 float h=u-i,t=v-j;
 float g=((q[0]*(1-h)+q[1]*h)*(1-t)+(q[96]*(1-h)+q[97]*h)*t)/255.f;
 V pad=mix(V{.94f,.91f,.81f},V{.006f,.005f,.005f},g);
 return mix(base,pad,border);
}''')
replace(' if(q.width<=0)return m.base;', ' if(q.width<=0)return ink[slot]?imprint(m.base,slot,n):m.base;')
replace(' return mix(m.base,q.band,w);',' V v=mix(m.base,q.band,w);return ink[slot]?imprint(v,slot,n):v;')
replace('  V z=(aim-eye).unit()', '''  int entries;memset(ink,0,sizeof ink);
  if(!fread(&entries,4,1,stdin)||entries<0||entries>512)return 4;
  for(int b=0;b<entries;b++){
    int slot;
    if(!fread(&slot,4,1,stdin)||slot<10||slot>=512||!fread(ink+slot,4,1,stdin)
       ||!fread(stamps+slot,sizeof(Stamp),1,stdin))return 4;
  }
  V z=(aim-eye).unit()''')
# Preserve paint edges in the spatial reconstruction rather than smearing
# the lettering. Keep subpixel edge coverage and the specular layer.
replace('float v=fall*i*i+', 'float v=fall*i*i+')
replace('v+=.15f*delta.dot(delta);','v+=(ink[h.m]?7.f:.15f)*delta.dot(delta);')
# Analytical hit on the interior planar part of the known sweep. Ignore
# the mesh only when both endpoints are inside the convex studio volume.
replace(' Hit h;h.t=limit;', ''' Hit h;h.t=limit;
 if(first==0&&end>0&&!trees[0].tris.empty()&&d.z<-.0001f&&o.z>.00024f){
   float dist=-o.z/d.z;
   if(dist>.00024f && dist<limit){
     V p=o+d*dist;
     if((mat[8].rough>=.99f&&fabs(p.x)<49.99f&&fabs(p.y)<49.99f)||
        (fabs(p.x)<23.99f&&p.y<1.8f&&p.y>-15.99f&&o.y<1.8f)){
        h={dist,8,{0,0,1},0};first=1;if(any)return h;
     }
   }
 }''')
# Rough diffuse interreflection is low-frequency. Keep strong glossy samples.
replace(':(m.metal>.5f?(rough<.075f?3:4):2)',':(m.metal>.5f?(3):(rough>.23f?1:2))')
replace('for(int sample=0;sample<2;sample++){','for(int sample=0;sample<1;sample++){')
replace('blocked+=.5f;', 'blocked+=1.f;')
replace('proximity+=.1f/', 'proximity+=.2f/')
replace('(.65f-.05f*fill)*f+(.55f-.09f*fill)*proximity','(.68f-.05f*fill)*f+(.76f-.09f*fill)*proximity')
replace('min(.78f-.04f*fill,','min(.84f-.04f*fill,')
replace('float contrast=mat[8].metal*sat(6.f/(span+.1f))*sat(-z.z*1.9f);','float contrast=1.75f*mat[8].metal*sat(5.f/(span+.1f))*sat(-z.z*1.9f);')
replace('sinf(301*p.x+84*p.y)*cosf(223*p.y-51*p.x)+.47f*sinf(137*p.x+153*p.y)','sinf(277*p.x+64*p.y+1.3f*sinf(131*p.y))*cosf(223*p.y-51*p.x)+.46f*sinf(137*p.x+153*p.y+2*sinf(68*p.x-43*p.y))')
# Skip full ground transport for flat matte receivers. Their irradiance
# is low frequency, but retain full-resolution visibility and shadows.
replace('if(trees[0].tris.empty()||z.z>-.01f)return result;', 'if(trees[0].tris.empty()||trees[1].tris.empty()||z.z>-.01f)return result;')
replace('if(h.m<0||h.m==7)return {h.c,h.lightWeight};','if(h.m<0||h.m==7||(h.m==8&&mat[8].rough>=.99f))return {h.c,h.lightWeight};')
# Suppress tiny high-frequency normal jumps while keeping 8 taps at
# silhouettes, where coverage changes are most visible.
replace('&&(edge||mat[p.m].rough<.16f)','&&edge')
Path('v13.cpp').write_text(s)
