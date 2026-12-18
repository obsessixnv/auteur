#pragma once
#include "abbey.hpp"
namespace actors {
const Paint coal(0x282436,ActorCloth), hides(0x58372d,ActorSkin),ox(0x772428,ActorCloth),lacquer(0x253743,ActorMetal);
const Paint gilt(0xe4ac52,ActorMetal),edge(0xeed999,ActorMetal),steel(0xa6c0c6,ActorMetal);
const Paint ink(0x10212e,ActorCloth),petrol(0x106579,ActorCloth),azure(0x30a6aa,ActorCloth),bone(0xe5cfad,ActorSkin);
inline V joint(V a,V b,float upper,float lower,V bend){
    V n=(b-a).unit();
    float d=clamp((b-a).len(),.05f,upper+lower-.001f);
    float along=.5f*(d+(upper*upper-lower*lower)/d);
    return a+n*along+(bend-n*dot(n,bend)).unit()*sqrtf(max(0.f,upper*upper-along*along));
}
inline void cuff(Mesh& m,V a,V b,float f,float len,float r,Paint c){
    V v=(b-a).unit();
    m.rod(mix(a,b,f)-v*len*.5f,mix(a,b,f)+v*len*.5f,r,9,c);
}
} // namespace actors
