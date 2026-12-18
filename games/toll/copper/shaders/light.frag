in vec2 uv;
out vec4 outColor;
uniform sampler2D baseMap,normalMap,depthMap,noiseMap;
uniform sampler2DShadow innerMap,outerMap;
uniform mat4 inner,outer;
uniform vec3 eye,camX,camY,camZ,planes,sun,hero,enemy;
uniform float time,dusk,blood,strike,ring,cut,enemyRadius;
uniform vec4 lampPos[22],lampColor[22];
uniform int lampCount;
float sat(float x){return clamp(x,0.,1.);}
float grain(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.005837))));}
float noise(vec2 p){return textureLod(noiseMap,p,0.).x;}
float distanceZ(vec2 at){
    float d=texture(depthMap,at).x;
    return planes.x*planes.y/(planes.y*(1.-d)+planes.x*d);
}
vec3 ray(vec2 at){vec2 s=2.*at-1.;return camZ+camX*s.x+camY*s.y;}
float nearShadow(vec3 p,float seed){
    vec3 q=(inner*vec4(p,1.)).xyz*.5+.5;
    float f=max(abs(q.x-.5),abs(q.y-.5));
    float s=1.;
    if(f<.498){
        vec2 d=vec2(cos(seed*6.28),sin(seed*6.28))*.00066;
        vec2 t=vec2(d.y,-d.x);
        s=.23*texture(innerMap,q);
        s+=.1925*(texture(innerMap,q+vec3(d,0))+texture(innerMap,q-vec3(d,0))+
                   texture(innerMap,q+vec3(t,0))+texture(innerMap,q-vec3(t,0)));
    }
    if(f>.45){
        vec3 b=(outer*vec4(p,1.)).xyz*.5+.5;
        float g=max(abs(b.x-.5),abs(b.y-.5));
        float a=1.;
        b.z-=.00016;
        if(g<.5){
            vec3 o=vec3(.000406,-.000406,0.);
            a=.25*(texture(outerMap,b+o)+texture(outerMap,b-o)+texture(outerMap,b+o.yyz)+texture(outerMap,b+o.xxz));
            a=mix(a,1.,smoothstep(.43,.5,g));
        }
        s=mix(s,a,smoothstep(.45,.498,f));
    }
    return s;
}
float aoAt(vec3 p,vec3 n,float z,float seed){
    float s=0.;
    float r=min(100.,300./z);
    vec2 d=vec2(cos(seed*6.28),sin(seed*6.28));
    for(int i=0;i<12;i++){
        float f=(float(i)+.7)/12.;
        vec2 q=uv+d*vec2(1./1280.,1./720.)*(1.7+r*f*f);
        vec3 delta=eye+ray(q)*distanceZ(q)-p;
        float len=length(delta);
        s+=max(0.,dot(n,delta)/(len+.0001)-.113)*max(0.,1.-len*.89);
        d=mat2(-.737,.675,-.675,-.737)*d;
    }
    return clamp(1.-s*.19,.28,1.);
}
float cloudField(vec3 d){
    vec2 p=d.xz/(max(d.y,.02)+.08);
    vec2 a=p*vec2(.066,.133)+vec2(-time*.0035,.18);
    float v=.58*noise(a)+.32*noise(a*2.7+.51)+.17*noise(a*5.7+time*.0016)+.06*noise(a*16.);
    return v*smoothstep(-.018,.14,d.y);
}
vec3 sky(vec3 d,vec3 haze,float night,float solar,float noon){
    vec3 high=mix(vec3(.027,.119,.265),vec3(.003,.012,.048),night);
    high+=ring*vec3(.08,.27,.39);
    vec3 air=mix(haze,high,1.-exp(-4.3*max(0.,d.y)));
    float a=length(d-sun);
    float b=cloudField(d);
    float b2=cloudField(normalize(d+vec3(0.,-.015,.004)));
    float cloudy=smoothstep(.476,.66,b);
    vec3 cloud=mix(vec3(.142,.146,.214),vec3(.038,.063,.129),night);
    vec3 hot=vec3(1.,.452,.194);
    cloud+=hot*solar*(.15+.93*exp(-a*3.1))*(1.25-b)*(.53+max(0.,b-b2)*3.);
    air=mix(air,cloud,cloudy*.88);
    air+=solar*hot*(.68*exp(-a*4.)+.58*exp(-a*9.))*(1.-cloudy*.71);
    float disk=1.-smoothstep(.066,.068,a);
    float circles=exp(-abs(a-.078)*1100.)+.21*exp(-abs(a-.14)*1200.);
    air+=solar*(disk*vec3(7.7,4.6,1.9)+hot*(.83*circles+.8*exp(-13.*abs(a-.055))))*(1.-.84*cloudy);
    vec3 hash=fract(floor(d*622.)*vec3(.1031,.11369,.13787));
    hash+=dot(hash,hash.yzx+19.19);
    float stars=pow(fract((hash.x+hash.y)*hash.z),226.);
    air+=vec3(.68,.85,1.)*stars*night*smoothstep(.04,.31,d.y)*(1.-cloudy);
    vec3 moonDir=normalize(vec3(-.25,.36,.91));
    float m=length(d-moonDir);
    air+=vec3(.48,.74,1.)*night*(.23*exp(-m*8.)+2.6*(1.-smoothstep(.046,.048,m)));
    return air;
}
void main(){
    float x=texture(depthMap,uv).r,z=distanceZ(uv);
    vec3 rd=ray(uv);
    vec3 dir=normalize(rd);
    vec3 p=eye+rd*z;
    float dist=length(p-eye);
    float seed=grain(gl_FragCoord.xy);
    float night=sat(smoothstep(.53,1.,dusk)+cut-ring);
    float solar=1.-night;
    float noon=1.-smoothstep(.08,.93,dusk);
    float toward=pow(max(0.,dot(dir,sun)),6.);
    vec3 side=mix(vec3(.218,.319,.432),vec3(.021,.048,.095),night);
    vec3 horizon=mix(vec3(1.26,.473,.155),vec3(.098,.098,.172),night);
    vec3 haze=mix(side,horizon,.054+.86*toward);
    haze+=ring*vec3(.17,.48,.53);
    haze+=vec3(.27,.064,.03)*blood;
    vec3 c=vec3(0.);
    if(x>=.99999997){
        c=sky(dir,haze,night,solar,noon);
    }else{
        vec4 b=texture(baseMap,uv),ng=texture(normalMap,uv);
        vec3 n=normalize(ng.xyz);
        bool metal=b.a<0.;
        float rough=abs(b.a),spec=metal?1.:.09;
        float ao=z<36.?aoAt(p,n,z,seed):1.;
        vec3 v=-dir;
        vec3 s=normalize(vec3(sun.x,max(sun.y,.19),sun.z));
        float occ=nearShadow(p+n*.012+s*.006,seed);
        float diffuse=max(0.,dot(s,n));
        float nv=sat(dot(n,v));
        vec3 lightColor=mix(vec3(4.41,1.48,.46),vec3(4.8,2.74,1.33),noon);
        lightColor=mix(lightColor,vec3(.27,.55,1.15),night);
        lightColor=mix(lightColor,vec3(3.9,3.55,2.72),ring);
        vec3 ambient=mix(vec3(.251,.392,.573),vec3(.118,.235,.43),night);
        ambient*=.74+.37*n.y;
        vec3 bounce=vec3(.29,.13,.087)*solar*max(0.,n.z*.56-n.y*.62);
        vec3 local=vec3(0.),mirror=vec3(0.);
        float gloss=3.6/(rough*rough+.015);
        vec3 fres=mix(metal?b.rgb:vec3(.05),vec3(.91),pow(1.-nv,4.));
        for(int i=0;i<lampCount;i++){
            vec3 l=lampPos[i].xyz-p;
            float m2=dot(l,l),att=1.-m2*lampPos[i].w;
            if(att>0.){
                l*=inversesqrt(max(m2,.00001));
                vec3 power=lampColor[i].rgb*att*att/(m2+.32);
                local+=power*max(.033,dot(n,l));
                float a=max(0.,dot(n,normalize(l+v)));
                mirror+=power*pow(a,gloss)*fres*(.038*gloss+.07);
            }
        }
        vec3 r=reflect(-v,n);
        vec3 env=mix(vec3(.1,.078,.09),ambient*1.35+.07,smoothstep(-.5,.4,r.y));
        env+=solar*vec3(1.,.51,.19)*.64*max(0.,1.-abs(r.y*6.));
        vec3 skySpec=env*fres*(metal?1.06:.20);
        float nl=pow(max(0.,dot(normalize(v+s),n)),gloss*1.4);
        vec3 direct=lightColor*occ;
        vec3 lit=(ambient+bounce+local)*ao+direct*diffuse;
        lit+=strike*vec3(.52,.61,.94)*(.61+.38*n.y);
        vec3 diffuseMat=b.rgb*(metal?.54:1.);
        c=diffuseMat*lit;
        c+=ao*(skySpec+mirror)+fres*direct*nl*(.054*gloss+.044);
        c+=pow(1.-nv,3.4)*(metal?.16:.04)*ambient;
        c+=b.rgb*ng.w;
        // Darken the footprint, including under flaring hems.
        vec3 h=p-hero,e=p-enemy;
        float shade=exp(-dot(h.xz,h.xz)*3.9-h.y*h.y*22.);
        float boss=exp(-dot(e.xz,e.xz)*.95-e.y*e.y*16.)*enemyRadius;
        c*=1.-.7*max(shade,boss)*max(0.,n.y);
        float mist=1.-exp(-max(0.,dist-3.)*(.0074+.0018*toward));
        mist=max(mist,(1.-smoothstep(-25.,-3.,p.y))*smoothstep(8.,45.,dist));
        vec3 fog=mix(haze,vec3(.247,.268,.34)*(1.-.77*night),smoothstep(70.,210.,dist)*.54);
        float above=1.-smoothstep(0.,43.,p.y)*.36;
        c=mix(c,fog,mist*above*.9);
    }
    // Integrate light through airborne dust using the same occluders as the walls.
    float lit=0.;
    float path=min(dist,43.);
    vec3 sp=(outer*vec4(eye,1.)).xyz*.5+.5;
    vec3 stepRay=(outer*vec4(dir*(path/14.),0.)).xyz*.5;
    for(int i=0;i<14;i++){
        vec3 sampleAt=sp+stepRay*(float(i)+seed);
        lit+=texture(outerMap,sampleAt);
    }
    c+=mix(vec3(1.,.55,.21),vec3(.24,.44,.78),night)*(path*.000167)*lit*(.21+1.12*toward);
    c+=strike*vec3(.16,.18,.25);
    outColor=vec4(c,1);
}
