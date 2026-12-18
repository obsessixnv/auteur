layout(location=0) in vec2 point;
layout(location=1) in vec2 shape;
layout(location=2) in vec4 pigment;
out vec2 local;
out vec4 color;
void main(){
    gl_Position=vec4(point.x/640.-1.,1.-point.y/360.,0.,1.);
    local=shape;color=pigment;
}
