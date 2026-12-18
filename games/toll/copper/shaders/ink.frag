in vec2 local;
in vec4 color;
out vec4 ink;
void main(){
    ink=vec4(color.rgb,color.a*clamp(local.y+.5-abs(local.x),0.,1.));
}
