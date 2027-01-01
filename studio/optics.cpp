// Analytic glass interface over the visible radiance buffer.
// Same camera basis and six rectangular lights as the opaque pass.
#include "v13.cpp"
static constexpr int side=1024;
inline V sample(const unsigned char* img, float x,float y){
 x=max(0.f,min(1022.999f,x));y=max(0.f,min(1022.999f,y));
 int i=int(x),j=int(y);
 auto read=[&](int p){auto q=img+p*3; return V{float(q[0]),float(q[1]),float(q[2])}*(1.f/255);};
 int k=j*side+i;
 V a=mix(mix(read(k),read(k+1),x-i),mix(read(k+side),read(k+side+1),x-i),y-j);
 return a*a;
}
extern "C" void glass(const unsigned char* src,unsigned char* dst,const float* depth,const float* settings){
 const auto v=[&](int i){return V{settings[i],settings[i+1],settings[i+2]};};
 V eye=v(0),z=(v(3)-eye).unit(),x=z.cross({0,0,1}).unit(),y=x.cross(z),c=v(6);
 anchor(v(13),settings[16]); float radius=settings[9],pitch=settings[10]/side,eta=settings[11];
 bool solid=settings[12]>0;
 float cx=511.5f+(c-eye).dot(x)/pitch,cy=511.5f-(c-eye).dot(y)/pitch;
 float cd=(c-eye).dot(z),r=radius/pitch;
 #pragma omp parallel for schedule(static)
 for(int j=0;j<side;j++)for(int i=0;i<side;i++){
  int k=j*side+i;
  float u=(i-cx)/r,w=(cy-j)/r,rho=sqrtf(u*u+w*w);
  float edge=sat((1-rho)*r+.5f);
  if(!edge&&!solid)continue;
  V radial=(x*u+y*w)*(1.f/max(.000001f,rho));
  float sine=min(rho,.99999f),cosine=sqrtf(1-sine*sine);
  if(depth[k]<cd-radius*cosine-.002f)continue;
  V n=radial*sine-z*cosine,p=c+n*radius,d=z+n*(2*cosine);
  V original=sample(src,i,j),out=original;
  if(solid && depth[k]<58){
   V point=eye+x*((i-511.5f)*pitch)+y*((511.5f-j)*pitch)+z*depth[k];
   V h=point-c;
   float a=h.x/radius,b=h.y/radius;
   float contact=expf(-5.f*(a*a+b*b));
   float shadow=expf(-1.6f*sq(a-.49f)-2.4f*sq(b-.57f));
   float caustic=expf(-11.f*sq(a-.61f)-12.f*sq(b-.68f));
   out=out*(1-.67f*contact-.33f*shadow+.67f*caustic);
  }
  if(edge>0){
   float cost=sqrtf(1-sq(sine/eta));
   float F=.5f*(sq((cosine-eta*cost)/(cosine+eta*cost))+sq((eta*cosine-cost)/(eta*cosine+cost)));
   V transmission;
   float theta=asinf(sine),beta=asinf(sine/eta);
   if(solid){
    float exitAngle=2*beta-theta,delta=2*(theta-beta);
    V exit=c+(radial*sinf(exitAngle)+z*cosf(exitAngle))*radius;
    V dir=z*cosf(delta)-radial*sinf(delta);
    float len=dir.z<-.001f ? -exit.z/dir.z : -1;
    V hit=exit+dir*len-eye;
    transmission=len>=0?sample(src,511.5f+hit.dot(x)/pitch,511.5f-hit.dot(y)/pitch):V{.125f,.167f,.195f}+softboxes(exit,dir,.07f,60)*.08f;
    transmission=transmission*V{.94f,.98f,.99f};
   }else{
    // Thin-wall lateral offset, capped near tangency. One visible layer.
    float shift=min(.045f,.013f*sinf(theta-beta)/cost/max(.2f,cosine));
    transmission=sample(src,i-u*r*shift,j+w*r*shift)*V{.957f,.978f,.992f};
   }
   V strip=softboxes(p,d,.020f,60);
   V bounce=V{.027f,.039f,.052f}*(1+.55f*d.z);
   V reflected=(bounce+strip*(solid?.53f:.81f))*F;
   auto compress=[](float q){return q/(1+q*.76f);};
   V glare={compress(reflected.x),compress(reflected.y),compress(reflected.z)};
   V color=transmission*((1-F)*(solid?.94f:1.f));
   color=color+(W-color)*glare;
   out=mix(out,color,edge);
  }
  auto cv=[](float v){return (unsigned char)(255*sqrtf(sat(v))+.5f);};
  dst[3*k]=cv(out.x);dst[3*k+1]=cv(out.y);dst[3*k+2]=cv(out.z);
 }
}
