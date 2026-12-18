in vec3 world,norm,col;
in float glow;
flat in int kind;
layout(location=0) out vec4 paint;
layout(location=1) out vec4 normal;
uniform vec3 eye,hero,keeper;
uniform sampler2D noiseMap;
uniform float time,veil,dissolve,dawn,night,change;
float passage(vec3 target,float radius){
    vec3 axis=target-eye;
    vec3 offset=world-eye;
    float t=dot(axis,offset)/max(.001,dot(axis,axis));
    float l=length(axis);
    if(t<0. || t>1.-.08/l)return 0.;
    float d=distance(axis*t,offset);
    float w=radius*(.54+.46*t);
    return 1.-smoothstep(w*.72,w,d);
}

void main(){
    vec3 view=normalize(eye-world);
    vec3 n=normalize(norm);
    if(dot(n,view)<0.)n=-n;
    float dist=length(eye-world);
    int material=kind&31;
    bool dying=kind>=32&&kind<64;
    bool actor=material>=11&&material<=14;
    float burn=0.;
    if(dying&&dissolve>0.){
        float h=texture(noiseMap,world.xy*.43+world.z*.36).x*.66+texture(noiseMap,world.xz*1.35).y*.37;
        float test=(world.y-keeper.y)*.17+h*.46;
        burn=smoothstep(test-.093,test,dissolve*1.32);
        if(dissolve*1.32>test)discard;
    }
    if(actor&&dist<.64){
        float r=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
        if(r>smoothstep(.15,.64,dist))discard;
    }
    // When walking after the fall, cut the glowing cracks away with the bell.
    if(!actor&&!dying&&(material!=15||night>.5)&&veil>.5){
        float clip=passage(hero+vec3(0.,1.16,0.),1.54);
        if(veil>1.5){
            // Preserve masonry that offers shelter *ahead* of the player.
            // Behind the player the camera still opens a full cutaway.
            float space=dist-distance(hero+vec3(0.,1.16,0.),eye);
            float gap=1.-smoothstep(-.16,.52,space);
            clip=max(clip,passage(keeper+vec3(0.,1.82,0.),1.86)*gap);
        }
        float r=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
        if((clip>r||dist<.5)&&world.y>hero.y+.095)discard;
    }
    vec3 a=col;
    int m=actor?(material==14?5:material-11):material;
    float rough=.82;
    float emit=glow;
    if(m==0||m==6||m==1||m==2||m==3||m==9){
        float scale=(m==1?.74:m==2?1.3:m==3?.39:.18);
        vec3 p=world*scale;
        if(m==3)p.y*=.19;
        vec3 w=n*n;w*=w;w/=dot(w,vec3(1));
        vec4 u=texture(noiseMap,p.zy);
        vec4 v=texture(noiseMap,p.xz);
        vec4 t=texture(noiseMap,p.xy);
        vec4 stain=u*w.x+v*w.y+t*w.z;
        vec3 grit=vec3(0.,u.b-.5,u.g-.5)*w.x+vec3(v.g-.5,0.,v.b-.5)*w.y+
                  vec3(t.g-.5,t.b-.5,0.)*w.z;
        float g=stain.r-.5;
        if(m==0||m==9||m==6){
            float wash=texture(noiseMap,p.xz*.43+p.yy*vec2(.51,.23)).r;
            float lich=smoothstep(.70,.89,wash*.55+stain.r*.72+.10*n.y);
            float grain=texture(noiseMap,vec2(world.x+.93*world.y,world.z+.17*world.y)*1.23).x;
            a*=.945+g*.593+.31*(wash-.5)-stain.a*.58+(grain-.5)*.117;
            a=mix(a,vec3(.174,.236,.127)*(.6+.54*wash),lich*(m==6?.2:.8));
            n=normalize(n+grit*.74);rough=m==6?.49:.71+.12*g;
            if(m==9){a*=vec3(.68,.82,.62);rough=.94;}
        }else if(m==1){
            a*=1.+g*.32-stain.a*.29;rough=.31+.23*g;
            n=normalize(n+.17*grit);
        }else if(m==2){
            a*=1.+g*.17;rough=.91;n=normalize(n+grit*.09);
        }else{
            a*=1.+.62*g-.33*stain.a;rough=.74;n=normalize(n+grit*.36);
        }
    }
    if(burn>.001){a=mix(a,vec3(1.,.51,.218),burn);emit+=9.*burn;}
    if(m==10&&emit>.01){
        float front=length(world.xz-vec2(0,14.61));
        emit*=1.-.94*night;
        float wake=smoothstep(front-16.,front,dawn*138.);
        a=mix(a,vec3(1.,.782,.317),wake);emit*=1.+wake*4.6;
    }
    if(m==7)emit=emit*(1.-.71*night)+dawn*.774;
    if(m==4&&dawn>.01){
        float front=length(world.xz-vec2(0,14.61));
        a=mix(a,vec3(.923,.604,.164),smoothstep(front-1.,front+3.,dawn*46.)*.55);
    }
    if(actor&&!dying&&change>.01&&material==13){
        float f=smoothstep(0.,.3,a.b-a.r);
        a=mix(a,vec3(.95,.49,.109),change*f*.82);
    }
    // Negative roughness identifies metal to the deferred pass.
    paint=vec4(a*a,(m==1?-rough:rough));
    normal=vec4(n,emit);
}
