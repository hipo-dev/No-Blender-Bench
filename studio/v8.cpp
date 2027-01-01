#include<bits/stdc++.h>
using namespace std;
struct V{
 float x,y,z;
 float operator[](int i)const{return (&x)[i];}
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
 V operator*(float k)const{return {x*k,y*k,z*k};}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V cross(V a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 V unit()const{return *this*(1.f/sqrtf(max(1e-20f,dot(*this))));}
};
V W{1,1,1};
V mix(V a,V b,float t){return a+(b-a)*t;}
float sat(float x){return min(1.f,max(0.f,x));}
float sq(float x){return x*x;}
V mn(V a,V b){return {min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
V mx(V a,V b){return {max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
struct T{V x,y,z,p;V inv(V a)const{return {a.dot(x),a.dot(y),a.dot(z)};} V rot(V n)const{return x*n.x+y*n.y+z*n.z;}} tr[120][3];
struct Mat{V base;float metal,rough,em;} mat[
#ifdef BAKED_MOTION
32
#else
12
#endif
];
struct Tri{V a,e,f,A,B,C,center;int m;};
struct Ray{V o,d,inv;};
struct Hit{float t=60;int m=-1;V n;};
struct Node{V lo,hi;int l,r,start,count;};
struct Tree{
 vector<Node> nodes;vector<Tri> tris;
 int build(int a,int b){
  int id=nodes.size();nodes.push_back({});
  V lo=W*1e6f,hi=lo*-1,cl=lo,ch=hi;
  for(int i=a;i<b;i++){
   auto&t=tris[i];V u=t.a+t.e,v=t.a+t.f;
   lo=mn(lo,mn(t.a,mn(u,v)));hi=mx(hi,mx(t.a,mx(u,v)));cl=mn(cl,t.center);ch=mx(ch,t.center);
  }
  Node n{lo-W*.00001f,hi+W*.00001f,-1,-1,a,b-a};
  if(b-a>4){
   // A binned surface-area split isolates large backdrop triangles.
   V s=ch-cl;int ax=s.x>s.y?0:1;if(s.z>s[ax])ax=2;
   float low=cl[ax],width=s[ax];
   int mid=(a+b)/2;
   if(width>1e-8f){
    constexpr int K=10;
    struct Bucket{
     V lo=W*1e6f,hi=W*-1e6f;int count=0;
     void join(V l,V h,int c){lo=mn(lo,l);hi=mx(hi,h);count+=c;}
     float cost()const{V d=hi-lo;return count*(d.x*d.y+d.y*d.z+d.z*d.x);}
    } bins[K],acc,suffix;
    auto bucket=[&](const Tri&t){return min(K-1,max(0,int((t.center[ax]-low)*(K/width))));};
    for(int i=a;i<b;i++){
     auto&t=tris[i];V u=t.a+t.e,v=t.a+t.f;
     bins[bucket(t)].join(mn(t.a,mn(u,v)),mx(t.a,mx(u,v)),1);
    }
    float costs[K]={};
    for(int i=0;i<K-1;i++){
     auto&q=bins[i];acc.join(q.lo,q.hi,q.count);costs[i]=acc.cost();
    }
    int cut=K/2;float best=1e38f;
    for(int i=K-1;i>0;i--){
     auto&q=bins[i];suffix.join(q.lo,q.hi,q.count);
     float c=costs[i-1]+suffix.cost();if(c<best){best=c;cut=i;}
    }
    mid=partition(tris.begin()+a,tris.begin()+b,[&](const Tri&t){return bucket(t)<cut;})-tris.begin();
    if(mid==a||mid==b)mid=(a+b)/2;
   }
   n.l=build(a,mid);n.r=build(mid,b);
  }
  nodes[id]=n;return id;
 }
 inline float box(int i,const Ray&r,float best)const{
  const Node&n=nodes[i];V a=(n.lo-r.o)*r.inv,b=(n.hi-r.o)*r.inv;
  V l=mn(a,b),h=mx(a,b);float t=max(0.f,max(l.x,max(l.y,l.z)));
  return t<=min(best,min(h.x,min(h.y,h.z)))?t:1e6f;
 }
 bool visit(int id,const Ray&r,Hit&h,bool any)const{
  const Node&n=nodes[id];bool ok=false;
  if(n.l>=0){
    int l=n.l,b=n.r;float u=box(l,r,h.t),v=box(b,r,h.t);
    if(v<u){swap(u,v);swap(l,b);}
    if(u<h.t)ok=visit(l,r,h,any);
    if(any&&ok)return true;
    if(v<h.t)ok=visit(b,r,h,any)||ok;
    return ok;
  }
  for(int i=n.start;i<n.start+n.count;i++){
    const auto&q=tris[i];V p=r.d.cross(q.f);
    float det=p.dot(q.e);if(abs(det)<1e-12f)continue;
    V a=r.o-q.a;float invDet=1.f/det;float u=a.dot(p)*invDet;if(u<0||u>1)continue;
    V b=a.cross(q.e);float v=r.d.dot(b)*invDet;if(v<0||v+u>1)continue;
    float t=q.f.dot(b)*invDet;if(t<.00024f||t>=h.t)continue;
    if(any)return true;
    h={t,q.m,q.A*(1-u-v)+q.B*u+q.C*v};ok=true;
  }return ok;
 }
} trees[3];
int frame,k;
Hit cast(V o,V d,bool any=false,float limit=60,int first=0,int end=3){
 Hit h;h.t=limit;
 for(int i=first;i<end;i++){
  auto&tree=trees[i];if(tree.nodes.empty())continue;
  const auto&m=tr[frame][i];
#ifdef BAKED_MOTION
  V q=d;
#else
  V q=i==0?d:m.inv(d);
#endif
  Ray r{
#ifdef BAKED_MOTION
  o,
#else
  i==0?o:m.inv(o-m.p),
#endif
  q,{1/(q.x+1e-16f),1/(q.y+1e-16f),1/(q.z+1e-16f)}};
  if(tree.box(0,r,h.t)<h.t&&tree.visit(0,r,h,any)){
   if(any){h.m=1;return h;}
#ifndef BAKED_MOTION
   if(i)h.n=m.rot(h.n);
#endif
  }
 }return h;
}
// Reflection study. Rectangular emitters in the same world coordinates as the Cycles rig.
// A CDF approximation prefilters the softboxes. Mesh reflections use sampled GGX slopes.
constexpr float pi=3.14159265f;
float frac(float s){return s-floorf(s);}
float fifth(float t){return t*t*t*t*t;}
float smooth(float t){t=sat(t);return t*t*(3-2*t);}
float random01(unsigned q){
 q^=q>>16;q*=0x7feb352dU;q^=q>>15;q*=0x846ca68bU;q^=q>>16;
 return (q>>8)*(1.f/16777216.f);
}
struct Lamp{
 V p,u,v,n,radiance;float w,h;
 Lamp(V pos,float width,float height,float watts,V color,V target={0,0,1.6}):p(pos),w(width*.5f),h(height*.5f){
  n=(pos-target).unit();u=V{0,0,1}.cross(n).unit();v=n.cross(u);
  radiance=color*(watts/(width*height*4.f));
 }
 // Width is the projected footprint of a reflected cone on each emitter axis.
 static float edge(float x,float w,float blur){
  float a=w-x,b=w+x;
  return .5f*(a/sqrtf(a*a+blur*blur)+b/sqrtf(b*b+blur*blur));
 }
 V lobe(V pos,V dir,float alpha,float tMax)const{
  float cosine=n.dot(dir);if(cosine<=.015f)return {};
  float t=(p-pos).dot(n)/cosine;if(t<=0||t>tMax)return {};
  V hit=pos+dir*t-p;
  float rad=t*alpha;
  float a=edge(hit.dot(u),w,rad*sqrtf(1+sq(dir.dot(u)/cosine)));
  float b=edge(hit.dot(v),h,rad*sqrtf(1+sq(dir.dot(v)/cosine)));
  return radiance*(a*b);
 }
};
const Lamp lights[]={
 {{-3.3,-4.1,4.65},2.45,4.6,485,{1,.88,.706}},
 {{4,-1.6,3.2},.72,5.8,345,{.68,.8,1}},
 {{1,2.1,5.7},3.8,1.15,600,{1,.94,.79}},
 {{-3,1.4,2.4},.48,4.7,230,{.58,.84,1}},
 {{0,-1,6},3.2,2.5,180,{.83,.87,1}},
 {{-.4,2,2.2},2.2,1.8,95,{.54,.76,1},{-1,4.7,2.2}}
};
const V world={.104,.126,.17};
V emitter,emitN;
void setupPanel(){
 // Locate the emissive mesh from the material data, including the dark-panel test.
 int count=0;
 for(auto&t:trees[0].tris)if(mat[t.m].em>0){
    emitter=emitter+t.center;count++;
    if(fabs(t.A.z)<.1f&&t.A.x>.65f)emitN=t.A;
 }
 if(count)emitter=emitter*(1.f/count);
}
V panelIrradiance(V p,V normal){
 if(emitN.dot(emitN)<.1f)return {};
 V l=emitter-p;float d=l.dot(l);l=l.unit();
 float side=sat(-emitN.dot(l));
 return mat[7].base*(sat(l.dot(normal))*mat[7].em*side*2.6f/(d+1.3f));
}
V directLighting(V p,V normal){
 V result=world*.8f;
 for(const auto& lamp:lights){
  V to=lamp.p-p;float d=to.dot(to);to=to.unit();
  result=result+lamp.radiance*(sat(normal.dot(to))*sat(lamp.n.dot(to))*4*lamp.w*lamp.h/(pi*d+4*lamp.w*lamp.h));
 }
 return result+panelIrradiance(p,normal);
}
V normalAt(Hit h,V d){
 V n=h.n.unit();return n.dot(d)>0?n*-1:n;
}
V fresnel(Mat m,float cosine){
 V f=mix(W*.04f,m.base,m.metal);
 return mix(f,W,fifth(1-sat(cosine)));
}
V emit(Mat m,V p,V d){
 float facing=fabs(emitN.dot(d));
 // Gentle falloff near the outer edges of the diffuser.
 return m.base*V{1.17f,1.f,1.f}*(m.em*(1.f-.045f*(p-emitter).dot(p-emitter)))+W*(.186f+.064f*facing);
}
V softboxes(V p,V r,float spread,float limit){
 V spec{};for(auto &l:lights) spec=spec+l.lobe(p,r,spread,limit);return spec;
}
// A single extra mirror ray on polished surfaces carries bright panels into the base.
V indirect(V start,V d,Hit h,float parentRough){
 if(h.m<0)return world;
 Mat m=mat[h.m];V p=start+d*h.t;
 if(m.em>0)return emit(m,p,d);
 V n=normalAt(h,d);V r=d-n*(2*n.dot(d));
 V bg=world;
 float limit=60;
 if(m.metal>.5f&&parentRough<.32f){
  Hit j=cast(p+n*.0013f,r);limit=j.t;
  if(j.m>=0){
   Mat other=mat[j.m];
   bg=other.em>0?emit(other,p+r*j.t,r):other.base*.28f;
  }
 }
 float spread=.015f+2*sq(m.rough)+sq(parentRough);
 V e=softboxes(p,r,spread,limit);
 // Limit high-variance reflected lamp paths inside broad glossy footprints.
 float intensity=.2126f*e.x+.7152f*e.y+.0722f*e.z;
 e=e*(1/(1+sq(parentRough)*intensity*.49f));
 V spec=(bg+e)*fresnel(m,-n.dot(d));
 return m.base*directLighting(p,n)*(1-m.metal)+spec;
}
// V7. Estimate direct visibility in proportion to each lamp's projected solid angle.
// One cosine-distributed secondary ray supplies short-range diffuse transfer and occlusion.
struct Sample{V c,n;float depth;int m;V detail{};float lightWeight=1,rawVis=1;};
struct Primary{V n;float t;int m;};
inline float luma(V v){return .2126f*v.x+.7152f*v.y+.0722f*v.z;}
inline bool stage(int m){return m==8||m==9;}
inline float r2(unsigned seed,int j){
 // Interleaved gradient noise, temporally locked across independent chunks.
 float x=seed%1024,y=seed/1024;
 // Rotate coordinates between dimensions. Keep the per-pixel pattern fixed in time.
 constexpr float c[][2]={{.06711056f,.00583715f},{.00583715f,-.06711056f},
   {-.0337399f,.0584123f},{.0545689f,.0397388f},{.062314f,-.025477f},
   {.01417f,.06585f},{-.04316f,-.05197f}};
 return frac(52.982f*frac(c[j][0]*x+c[j][1]*y+.07933f*j)+.08f*random01(seed+717*j));
}
V bounceLight(V start,V n,V u,V v,float a,float b,float &ao){
 float radius=sqrtf(a),phi=2*pi*b;
 V d=n*sqrtf(1-a)+(u*cosf(phi)+v*sinf(phi))*radius;
 Hit h=cast(start,d);
 if(h.m<0){ao=1;return world;}
 Mat m=mat[h.m];V p=start+d*h.t;
 if(m.em>0){ao=1;return m.base*(.96f*m.em);}
 float f=1/(1+sq(h.t*2.15f));
 ao=1-.91f*f;
 // A one-bounce, distance-damped estimate. Clamp very bright diffuse returns.
 V reflected=m.base*directLighting(p,normalAt(h,d))*(.52f*(1-.87f*m.metal));
 return mix(world,reflected*(1/(1+.43f*luma(reflected))),1/(1+.73f*h.t));
}
V areaDiffuse(V p,V n,unsigned seed,int sub,int count,bool bg,float &visibility){
 float cdf[6],sum=0;
 V color{};
 for(int i=0;i<6;i++){
    auto&l=lights[i];V q=l.p-p;float d=q.dot(q);
    float weight=max(0.f,n.dot(q))*max(0.f,l.n.dot(q))*4*l.w*l.h/(d*(pi*d+4*l.w*l.h)+.00001f);
    V flux=l.radiance*weight;color=color+flux;sum+=luma(flux);cdf[i]=sum;
 }
 int probes=(bg&&count==1&&p.z<.005f)?2:1;
 float blocked=0;
 for(int j=0;j<probes&&sum>0;j++){
    float target=(j+(sub+r2(seed,0))/count)*sum/probes;
    int s=0;while(s<5&&target>cdf[s])s++;
    auto& l=lights[s];
    float a=frac(r2(seed,1)+(j+sub)*.7548777f);
    float b=frac(r2(seed,2)+(j+sub)*.5698403f);
    V q=l.p+l.u*((2*a-1)*l.w)+l.v*((2*b-1)*l.h)-p;
    if(q.dot(n)>.0001f){
       float d=q.dot(q);
       if(cast(p,q*(1/sqrtf(d)),true,sqrtf(d),(bg&&p.z<.005f&&p.y<1.60f)?1:0).m>=0)blocked+=1.f;
    }
 }
 visibility=1-.934f*blocked/probes;
 return color*visibility;
}
Sample surface(V o,V d,Hit h,unsigned seed,int sub,int spp){
 if(h.m<0)return {world,{},60,-1};
 Mat m=mat[h.m];V p=o+d*h.t,n=normalAt(h,d);
 if(m.em>0)return {emit(m,p,d),n,h.t,h.m};
 V base=m.base;
 if(h.m==4)base=base*(.93f+.057f*sinf(190*p.x+8*sinf(7*p.y)+2*p.z));
 float ndv=sat(-n.dot(d));
 V r=d+n*(2*ndv),start=p+n*.0011f;
 V tangent=(abs(n.z)<.95f?V{0,0,1}:V{0,1,0}).cross(n).unit(),bitangent=n.cross(tangent);
 float rough=m.rough,alpha=sq(rough);
 bool bg=stage(h.m);
 // Smooth matte backdrops have a broad filter. Preserve the narrower
 // reflections on polished surfaces and the full silhouette sampling.
 int ns=spp>1?1:(bg?(rough>.4f?1:2):(m.metal>.5f?(rough<.075f?3:4):2));
 float a=r2(seed,5),b=r2(seed,6);
 V incoming{};float wsum=0,coverage=0;int valid=0;
 for(int i=0;i<ns;i++){
   int index=sub*ns+i;
   float u=(index+a)/(spp*ns);
   float phi=2*pi*frac(b+index*.618033989f);
   float slope=alpha*sqrtf(u/(1.005f-u));
   V halfv=(n+(tangent*cosf(phi)+bitangent*sinf(phi))*slope).unit();
   V wi=d-halfv*(2*d.dot(halfv));float ndl=wi.dot(n);if(ndl<=0)continue;
   Hit j=cast(start,wi);float weight=ndl/(ndl*(1-alpha*.5f)+alpha*.5f);
   incoming=incoming+indirect(start,wi,j,rough)*weight;wsum+=weight;valid++;
   coverage+=j.m<0?1.f:(stage(j.m)?smooth((j.t-1.55f)*.4f):0.f);
 }
 incoming=incoming*(1/max(wsum,.0001f));
 float lightWeight=valid?coverage/valid:1;
 V f=fresnel(m,ndv);
 float warm=smooth((m.base.x-m.base.z-.08f)/.48f)*smooth((m.metal-.52f)/.37f);
 // Broader box footprints and a gentle grazing-angle rolloff for rough metals.
 float spread=.004f+1.95f*alpha;
 V detail=softboxes(p,r,spread,60)*f*(1.21f/(1+.44f*alpha));
 // Keep the dark metal chromatic and let direct highlights roll off toward white.
    detail=detail*V{1+.18f*warm,1-.06f*warm,1+.11f*warm};
    V spec=incoming*f;
 V diffuse{};
 if(m.metal<.88f){
    float visibility,ao;
    V lit=areaDiffuse(start,n,seed,sub,spp,bg,visibility);
    float t=frac(r2(seed,3)+sub*.381966f);
    V bounced=bounceLight(start,n,tangent,bitangent,t,frac(r2(seed,4)+sub*.7548777f),ao);
    V energy=(lit*1.08f+panelIrradiance(p,n)*1.35f)*(ao*.74f+.26f)+bounced*(.87f*ao);
    diffuse=base*energy*((1-m.metal)*(1-.39f*luma(f)));
    spec=spec*(.33f+.67f*ao);
    if(bg){
       // A broad studio fill approximates diffuse return from off-camera walls.
       // Unlike direct lamps it remains visible in partial shade.
       float matte=smooth((rough-.30f)/.22f);
       float reflected=smooth((luma(base)-.018f)/.29f);
       float wall=smooth(p.z*.82f);
       float wide=smooth((luma(base)-.018f)/.095f);
       float bounce=.035f+.52f*wide;
       float spread=1/(1+.25f*p.x*p.x+.095f*sq(p.z-2.5f));
       float surround=(.43f+1.84f*spread)*(1-.55f*reflected);
       V fill=base*(.15f+.28f*matte+.26f*wall)+W*(.005f+.011f*matte+.020f*reflected);
       diffuse=diffuse+fill*((.72f+.28f*ao)*(bounce+(surround-bounce)*wall));
       spec=spec+detail*(lightWeight*ao*(.33f+.67f*visibility));detail={};lightWeight=1;
    }else{
       // Let opaque dielectric colors pick up a soft neutral bounce.
       diffuse=diffuse+(base*.26f+W*(.049f*luma(base)))*((1-m.metal)*ao*smooth(luma(base)*12.f));
    }
 }else{
    detail=detail+base*directLighting(p,n)*(1-m.metal);
 }
 return {diffuse+spec,n,h.t,h.m,detail,lightWeight};
}
// Filmic roll-off and highlight desaturation are applied after linear-light integration.
float film(float x){
 // Filmic toe for low luminances. Avoid lifting occluded dark metal to gray.
 x=max(0.f,x*1.055f);
 x*=.61f+.39f*x/(x+.045f);
 float v=(x*(1.67f*x+.044f))/(x*(1.62f*x+.80f)+.155f);
 return 255*powf(sat(v),.454545f);
}
array<unsigned char,65536> filmCodes{};
void bakeFilm(){
 for(int i=0;i<65536;i++){
    float a=i/65536.f;
    filmCodes[i]=(unsigned char)(film(a*a*16)+.5f);
 }
}
inline unsigned char curve(float x){
 return filmCodes[min(65535,int(sqrtf(max(x,0.f))*16384+.5f))];
}
// Depth/normal-guided reconstruction. The smooth sweep uses one lighting
// evaluation per 2x2 tile. Full-resolution primary visibility is never subsampled.
struct Blurred{V color;float visibility;};
template<bool horizontal>
Blurred transport(const vector<Sample>&buf,const vector<Blurred>&tmp,int n,int x,int y){
 int id=y*n+x;
 const auto& h=buf[id];
 if(h.m<0||h.m==7)return {h.c,h.lightWeight};
 bool bg=stage(h.m);
 if(horizontal&&bg&&y%2)return {{},-1};
 float rough=mat[h.m].rough;
 float sigma=bg?11.f:(rough<.18f?1.78f+4*rough:3.67f+6.1f*rough);
 float fall=.5f/(sigma*sigma);
 int radius=bg?24:(rough<.18f?5:9);
 int c=horizontal?x:y,inc=horizontal?1:n;
 float total=0,visibility=0;V sum{};
 int lo=max(-radius,-c),hi=min(radius,n-1-c);
 if(bg && ((c+lo)&1))++lo;
 for(int i=lo;i<=hi;i+=bg?2:1){
   int at=id+inc*i;
   const auto&q=buf[at];if(q.m!=h.m)continue;
   float nv=sat(q.n.dot(h.n));
   float v=fall*i*i+(bg?.74f:(rough<.18f?920.f:180.f))*sq(h.depth-q.depth)+63*(1-nv);
   if(!bg && rough<.18f){
      v+=9.f*sq(h.rawVis-q.rawVis);
      V delta=q.c-h.c;v+=.15f*delta.dot(delta);
   }
   if(!horizontal&&tmp[at].visibility<0)continue;
   float a=1+.25f*v;
   float weight=1/(a*a*a*a);
   sum=sum+(horizontal?q.c:tmp[at].color)*weight;
   visibility+=weight*(horizontal?q.lightWeight:tmp[at].visibility);total+=weight;
 }
 if(total<.00001f)return {h.c,horizontal?-1.f:h.lightWeight};
 return {sum*(1.f/total),visibility/total};
}
// Nearby surfaces in the full-resolution visibility buffer darken short contact
// seams. Reject far silhouettes and coplanar points using 3-D separations.
float contact(const vector<Primary>&vis,int i,int j,int n,V x,V y,V z,float pitch){
 const auto& h=vis[j*n+i];
 if(h.m<0||h.m==7)return 1;
 float occ=0;
 constexpr int offsets[][2]={{2,1},{-1,2},{-2,-1},{1,-2},{5,0},{0,5},{-5,0},{0,-5},
    {8,7},{-7,8},{-8,-7},{7,-8},{17,4},{-4,17},{-17,-4},{4,-17}};
 for(auto& offset:offsets){
   int u=i+offset[0],v=j+offset[1];if((unsigned)u>=unsigned(n)||(unsigned)v>=unsigned(n))continue;
   const auto&q=vis[v*n+u];float dd=q.t-h.t;
   if(abs(dd)>.26f)continue;
   V d=x*(offset[0]*pitch)-y*(offset[1]*pitch)+z*dd;
   float s=d.dot(d)+1e-7f;
   float facing=h.n.dot(d);
   if(facing<=.0005f)continue;
   occ+=sat((facing-.0005f)/sqrtf(s)-.062f)/(1+58.f*s);
 }
 return max(.40f,1-occ*.108f);
}
// The fixed-camera studio sweep has a flat z=0 portion. Bake a visibility
// estimate there from the static triangle tree only. Dynamic objects continue
// to participate in per-frame transport and primary visibility.
vector<float> ground(int n,V eye,V x,V y,V z,float span){
 float groundReturn=0;
 for(const auto &t:trees[0].tris)if(stage(t.m)){
   groundReturn=smooth((luma(mat[t.m].base)-.035f)/.40f);
   break;
 }
 const int m=n/2;
 vector<float> raw(m*m),horiz(m*m),soft(m*m),result(n*n,1);
 if(z.z>-.01f)return result;
 #pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<m;j++)for(int i=0;i<m;i++){
   V o=eye+x*(((2*i+.5f)/n-.5f)*span)+y*((.5f-(2*j+.5f)/n)*span);
   V p=o+z*(-o.z/z.z);p.z=.0012f;
   if(p.y>1.90f || p.y< -12.f)continue;
   const unsigned seed=2*(j*1024+i);
   float u0=r2(seed,0),v0=r2(seed,1);
   float shade=0,weight=0,proximity=0;
   // Stratified rectangular probes. Keep individual lamp visibility and
   // receiver-to-blocker distance to distinguish penumbra from contact.
   for(int s=0;s<5;s++){
     auto&L=lights[s];V dir=L.p-p;
     float w=L.w*L.h*luma(L.radiance)*max(.01f,dir.z)*max(0.f,L.n.dot(dir))/sq(dir.dot(dir)+.42f*L.w*L.h);
     float u=frac(u0+s*.75487767f),v=frac(v0+s*.5698403f);
     float blocked=0;
     for(int sample=0;sample<2;sample++){
       V d=dir+L.u*((sample?1-2*u:2*u-1)*L.w)+L.v*((sample?1-2*v:2*v-1)*L.h);
       float dist=sqrtf(d.dot(d));Hit h=cast(p,d*(1/dist),false,dist,0,1);
       if(h.m>=0){
         blocked+=.5f;
         proximity+=.1f/(1+sq(h.t*7.2f));
       }
     }
     weight+=w;shade+=w*blocked;
   }
   float f=shade/max(weight,.001f);
   // Diffuse return from high-albedo floors softens the broad penumbra.
   // Keep the near-field component more directional for narrow contacts.
   const float fill=groundReturn;
   raw[j*m+i]=smooth((1.90f-p.y)/.70f)*min(.89f-.029f*fill,
             (.76f-.025f*fill)*f+(.99f-.043f*fill)*proximity);
 }
 // Separate smoothing for the broad cast shadow and the short contact term.
 constexpr float ker[]={1,.94596f,.80074f,.60653f,.41111f,.24935f,.13534f,.06573f,.02856f};
 for(int pass=0;pass<2;pass++){
  #pragma omp parallel for
  for(int j=0;j<m;j++)for(int i=0;i<m;i++){
   int center=pass?j:i,step=pass?m:1,id=j*m+i;
   float acc=0,ws=0;
   for(int t=max(-8,-center);t<=min(8,m-1-center);t++){
    float value=pass?horiz[id+t*step]:raw[id+t*step],w=ker[abs(t)];
    acc+=value*w;ws+=w;
   }
   (pass?soft:horiz)[id]=acc/ws;
  }
 }
 #pragma omp parallel for
 for(int j=0;j<n;j++)for(int i=0;i<n;i++){
   int a=(j/2)*m+i/2,b=a+int((i&1)&&i<n-1),step=((j&1)&&j<n-1)?m:0;
   float v=.25f*(soft[a]+soft[b]+soft[a+step]+soft[b+step]);
   result[j*n+i]=max(.18f,1-1.01f*v);
 }
 return result;
}
// Reconstruct the already sparse stage on its own grid. At a silhouette,
// reject neighbors from other surfaces and fall back to the original filter.
inline Blurred upsample(const vector<Sample>&buf,const vector<Blurred>&tmp,
 const vector<Blurred>&low,int n,int x,int y){
 int id=y*n+x,m=n/2,a=(y/2)*m+x/2;
 int b=a+int((x&1)&&x<n-1),step=((y&1)&&y<n-1)?m:0;
 V sum{};float weight=0;
 for(int t:{a,b,a+step,b+step}){
   if(low[t].visibility>0){sum=sum+low[t].color;weight+=1;}
 }
 if(weight==0){
    if(x&1)return {buf[id].c,1.f};
    return transport<false>(buf,tmp,n,x,y);
 }
 return {sum*(1/weight),1.f};
}

bool jump(const Primary&a,const Primary&b){
 return a.m!=b.m || abs(a.t-b.t)>.027f || a.n.dot(b.n)<.9945f;
}
template<class A>void rd(ifstream&f,A&x){f.read((char*)&x,sizeof(x));}
int main(int argc,char**argv){
 k=atoi(argv[1]);ifstream f("scene"+to_string(k)+".bin",ios::binary);
 V eye,aim;float span;rd(f,eye);rd(f,aim);rd(f,span);rd(f,mat);
 while(1){float m,g,count;rd(f,m);if(m<0)break;rd(f,g);rd(f,count);
 for(int j=0;j<(int)count;j++){V v[6];rd(f,v);
 trees[(int)g].tris.push_back({v[0],v[1]-v[0],v[2]-v[0],v[3],v[4],v[5],(v[0]+v[1]+v[2])*(1.f/3),int(m)});}}
 // V8 rigid motion stream. Store world-space bind geometry once. The
 // agent contract supports proper rigid transforms, so normals only rotate.
 struct Rigid {int start,count; array<T,120> track;};
 vector<Rigid> rigid;vector<Tri> bind;
 int parts;rd(f,parts);if(!f.good()||parts<1)return 4;
 for(int obj=0;obj<parts;obj++){
   int m,count;rd(f,m);rd(f,count);
   if(!f.good()||m<0||m>=32||count<1)return 5;
   Rigid part{int(bind.size()),count,{}};
   rd(f,part.track);
   for(int j=0;j<count;j++){
     V v[6];rd(f,v);if(!f.good())return 6;
     bind.push_back({v[0],v[1]-v[0],v[2]-v[0],v[3],v[4],v[5],(v[0]+v[1]+v[2])*(1.f/3),m});
   }
   rigid.push_back(part);
 }
 auto& dynamic=trees[1];
 dynamic.tris.resize(bind.size());dynamic.nodes.reserve(bind.size());
 if(!trees[0].tris.empty())trees[0].build(0,trees[0].tris.size());
 V z=(aim-eye).unit(),x=z.cross({0,0,1}).unit(),y=x.cross(z);
 setupPanel();bakeFilm();
 // Limit yellow clipping for warm conductors. Compensate in linear reflectance,
 // before lamp integration, without retinting white metals or dielectric paint.
 for(Mat &m:mat){
    float warm=smooth((m.base.x-m.base.z-.08f)/.48f)*smooth((m.metal-.52f)/.37f);
    warm*=smooth((m.base.y/max(m.base.x,.0001f)-.08f)/.32f);
    m.base=m.base*V{1-.075f*warm,1-(.014f+.156f*smooth((m.metal-.90f)/.04f))*warm,1-.245f*warm};
 }
 int n=getenv("SIDE")?atoi(getenv("SIDE")):1024;
 if(n!=512&&n!=1024)return 3;
 vector<unsigned char> pixels(n*n*3),clean;vector<Sample> buf(n*n);
 vector<float> floorLight=ground(n,eye,x,y,z,span);
 vector<Blurred> low(n*n/4);
 vector<Hit> fixed(n*n);vector<Primary> vis(n*n);vector<Blurred> tmp(n*n);
 for(int arg=2;arg<argc;arg++){
  frame=atoi(argv[arg]);
  if(frame<0||frame>=120)return 7;
  dynamic.nodes.clear();
  // Restore canonical triangle order before the per-frame spatial split.
  #pragma omp parallel for schedule(dynamic,1) if(rigid.size()>8)
  for(int m=0;m<int(rigid.size());m++){
    const auto& part=rigid[m];const T& pose=part.track[frame];
    for(int t=part.start;t<part.start+part.count;t++){
       const Tri& q=bind[t];
       dynamic.tris[t]={pose.rot(q.a)+pose.p,pose.rot(q.e),pose.rot(q.f),
                        pose.rot(q.A),pose.rot(q.B),pose.rot(q.C),
                        pose.rot(q.center)+pose.p,q.m};
    }
  }
  dynamic.build(0,dynamic.tris.size());
  auto origin=[&](float i,float j){return eye+x*((i/n-.5f)*span)+y*((.5f-j/n)*span);};
  #pragma omp parallel for schedule(dynamic,5)
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){
   V o=origin(i+.5f,j+.5f);
   Hit& background=fixed[j*n+i];
   if(arg==2)background=cast(o,z,false,60,0,1);
   Hit h=cast(o,z,false,background.t,1);
   if(h.m<0)h=background;
   vis[j*n+i]={normalAt(h,z),h.t,h.m};
  }
  #pragma omp parallel for schedule(dynamic,3)
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){
   const int ix=j*n+i;
   const Primary &p=vis[ix];
   // Always shade contours at full resolution. Skip only interior backdrop lighting.
   if(stage(p.m)&&((i|j)&1)){
     bool safe=true;
     for(int v=max(0,j-1);v<=min(n-1,j+1);++v)
      for(int u=max(0,i-1);u<=min(n-1,i+1);++u)
       if(vis[v*n+u].m!=p.m)safe=false;
     if(safe){buf[ix]={{},p.n,p.t,p.m,{}};continue;}
   }
   bool boundary=(i&&jump(p,vis[ix-1]))||(i<n-1&&jump(p,vis[ix+1]))
                ||(j&&jump(p,vis[ix-n]))||(j<n-1&&jump(p,vis[ix+n]));
   // Reserve eight samples for polished outlines. Four taps handle
   // high-curvature interior normals without cutting the pixel grid.
   int spp=1;
   if(boundary){
     bool edge=(i&&p.m!=vis[ix-1].m)||(i<n-1&&p.m!=vis[ix+1].m)
             ||(j&&p.m!=vis[ix-n].m)||(j<n-1&&p.m!=vis[ix+n].m);
     spp=(p.m>=0&&mat[p.m].metal>.68f&&(edge||mat[p.m].rough<.16f))?8:4;
   }
   Sample out{{},p.n,p.t,p.m,{}};
   for(int a=0;a<spp;a++){
    static const float ox[]={.5625f,.4375f,.8125f,.3125f,.1875f,.0625f,.6875f,.9375f},oy[]={.3125f,.6875f,.5625f,.1875f,.8125f,.4375f,.9375f,.0625f};
    // Rotated grid for four samples, low-discrepancy pattern for eight.
    constexpr float fx[]={.375f,.875f,.125f,.625f},fy[]={.125f,.375f,.625f,.875f};
    int tap=a;
    V o=origin(i+(spp==4?fx[a]:(boundary?ox[tap]:.5f)),j+(spp==4?fy[a]:(boundary?oy[tap]:.5f)));
    Hit h=boundary?cast(o,z):Hit{p.t,p.m,p.n};
    Sample s=surface(o,z,h,ix,a,spp);
    if(s.m!=p.m||abs(s.depth-p.t)>.035f)out.m=-1;
    out.c=out.c+s.c*(1.f/spp);
    out.detail=out.detail+s.detail*((boundary?s.lightWeight:1.f)/spp);
    if(!boundary)out.lightWeight=s.lightWeight;
    out.rawVis-=(1.f-s.lightWeight)/spp;
   }
   buf[ix]=out;
  }
  #pragma omp parallel for
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){
    int ix=j*n+i;
    if(stage(buf[ix].m)&&((i|j)&1)){tmp[ix].visibility=-1;continue;}
    tmp[ix]=transport<true>(buf,tmp,n,i,j);
  }
  #pragma omp parallel for
  for(int j=0;j<n;j+=2)for(int i=0;i<n;i+=2){
    int ix=j*n+i,at=j/2*(n/2)+i/2;
    low[at]=stage(buf[ix].m)?transport<false>(buf,tmp,n,i,j):Blurred{{},-1};
  }
  #pragma omp parallel for
  for(int j=0;j<n;j++)for(int i=0;i<n;i++){
    int ix=j*n+i;
    bool bg=stage(buf[ix].m);
    auto t=bg?upsample(buf,tmp,low,n,i,j):transport<false>(buf,tmp,n,i,j);
    float visibility=t.visibility;
    if(buf[ix].m>=0 && mat[buf[ix].m].rough<.18f)
      visibility=min(visibility,buf[ix].lightWeight*1.4f);
    float occlusion;
    if(stage(vis[ix].m)){
       float height=origin(i+.5f,j+.5f).z+z.z*vis[ix].t;
       occlusion=height<.005f?floorLight[ix]:1.f;
    }else occlusion=contact(vis,i,j,n,x,y,z,span/n);
    V c=t.color*occlusion+buf[ix].detail*(visibility*(.66f+.34f*occlusion));
    // Neutral capture, no artificial lens vignette in the orthographic camera.
    if(bg){
       float matte=smooth((mat[buf[ix].m].rough-.29f)/.25f);
       c=mix(c,W*luma(c),.115f*matte);
    }
    if(!bg && vis[ix].m>=0 && mat[vis[ix].m].metal>.33f)
       c=c*.946f;
    float l=.2126f*c.x+.7152f*c.y+.0722f*c.z;
    float shoulder=.32f*smooth((l-.59f)/3.8f);
    float saturation=.059f*smooth(l/.37f);
    if(vis[ix].m>=0){
       const Mat &surf=mat[vis[ix].m];
       if(surf.metal>.72f)saturation*=.12f;
       else if(!bg&&surf.em==0) saturation+=.10f*smooth(l/.5f)*(1-surf.metal);
    }
    c=mix(c,W*l,saturation+shoulder);
    pixels[3*ix]=curve(c.z);pixels[3*ix+1]=curve(c.y);pixels[3*ix+2]=curve(c.x);
  }
  clean=pixels;
  // Bound isolated specular spikes. Use the original neighbours only,
  // never cross material IDs, occlusion edges or steep normal changes.
  #pragma omp parallel for
  for(int j=1;j<n-1;j++){
    for(int i=1;i<n-1;i++){
      int p=j*n+i;
      if(vis[p].m<0||buf[p].m<0||stage(buf[p].m))continue;
      const auto& center=vis[p];
      if(mat[center.m].metal<.35f && mat[center.m].rough>.24f)continue;
      const auto luminance=[&](int a){auto*q=pixels.data()+a*3;return (q[0]+2*q[1]+q[2])>>2;};
      int y0=luminance(p);
      if(y0<120)continue;
      int high=0;
      for(int q:{p-1,p+1,p-n,p+n,p-n-1,p-n+1,p+n-1,p+n+1}){
        if(jump(center,vis[q])||buf[q].m!=buf[p].m){high=255;break;}
        high=max(high,luminance(q));
      }
      if(y0>high+38){
        float a=(high+38+.20f*(y0-high-38))/y0;
        for(int c=0;c<3;c++)clean[3*p+c]=static_cast<unsigned char>(pixels[3*p+c]*a+.5f);
      }
    }
  }
  fwrite(clean.data(),1,clean.size(),stdout);fflush(stdout);
 }
}
