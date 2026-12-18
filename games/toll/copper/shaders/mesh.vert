layout(location=0) in vec3 position;
layout(location=1) in vec4 normal;
layout(location=2) in vec4 pigment;
layout(location=3) in float radiance;
out vec3 world,norm,col;
out float glow;
flat out int kind;
uniform mat4 transform;
uniform float time;
void main(){
    vec3 p=position;
    kind=int(pigment.a*255.+.5);
    float sway=normal.w;
    if(abs(sway)>.005){
        float w=sin(time*2.7+dot(p,vec3(-1.3,1.8,.93)))+.44*sin(5.1*time+p.x+p.z*2.3);
        p+=vec3(.36+.20*w,.043*sin(3.*time+p.y*2.),.29*w)*sway;
    }
    world=p;norm=normal.xyz;col=pigment.rgb;glow=radiance;
    gl_Position=transform*vec4(p,1.);
}
