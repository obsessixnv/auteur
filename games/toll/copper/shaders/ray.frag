in vec3 luminance;
out vec4 color;
uniform sampler2D depthMap;
void main(){
    float z=texelFetch(depthMap,ivec2(gl_FragCoord.xy),0).r;
    if(gl_FragCoord.z>z+.00000025)discard;
    color=vec4(luminance,0);
}
