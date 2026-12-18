flat in int kind;
in vec3 world;
uniform float dissolve;
void main(){
    if(kind>=32&&kind<64&&dissolve>.02&&dissolve>world.y*.14+.18)discard;
}
