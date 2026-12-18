in vec2 uv;
out vec4 outColor;
uniform sampler2D source;
uniform int pass;
void main(){
    if(pass==0){
        vec2 dp=.25/vec2(320,180);
        vec3 a=texture(source,uv+dp).rgb+texture(source,uv-dp).rgb+
               texture(source,uv+vec2(dp.x,-dp.y)).rgb+texture(source,uv+vec2(-dp.x,dp.y)).rgb;
        outColor=vec4(clamp(a*.25-vec3(.70),vec3(0),vec3(12)),1);
        return;
    }
    vec2 d=pass==1?vec2(1./320.,0):vec2(0,1./180.);
    vec3 a=texture(source,uv).rgb*.18;
    a+=.246*(texture(source,uv+1.43*d).rgb+texture(source,uv-1.43*d).rgb);
    a+=.128*(texture(source,uv+3.36*d).rgb+texture(source,uv-3.36*d).rgb);
    a+=.036*(texture(source,uv+5.23*d).rgb+texture(source,uv-5.23*d).rgb);
    outColor=vec4(a,1.);
}
