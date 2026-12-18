in vec2 uv;
out vec4 outColor;
uniform sampler2D source,bloom,depthMap;
uniform float damage,flash,fade,time,focus,ss;
float grain(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.005837))));}
vec3 curve(vec3 x){
    x=max(x,vec3(0));
    return clamp((x*(2.18*x+.044))/(x*(2.12*x+.65)+.16),0.,1.);
}
float L(vec3 a){return dot(a,vec3(.25,.55,.2));}
void main(){
    vec2 dp=vec2(1./1280.,1./720.),q=uv-.5;
    float r=dot(q,q);
    vec3 c=texture(source,uv).rgb;
    // Directional subpixel smoothing, preserving small bright details.
    vec3 u=texture(source,uv+dp*vec2(0,1)).rgb;
    vec3 d=texture(source,uv-dp*vec2(0,1)).rgb;
    vec3 l=texture(source,uv-dp*vec2(1,0)).rgb;
    vec3 b=texture(source,uv+dp*vec2(1,0)).rgb;
    vec2 diff=vec2(L(b-l),L(u-d));
    vec2 o=normalize(vec2(diff.y,-diff.x)+vec2(.0001))*dp;
    vec3 s=texture(source,uv+.72*o).rgb+texture(source,uv-.72*o).rgb;
    c=mix(c,s*.5,.511*smoothstep(.024,.20,length(diff)));
    if(ss>1.){
        vec2 tx=dp*.278;
        vec3 aa=(texture(source,uv+tx).rgb+texture(source,uv-tx).rgb+
                 texture(source,uv+vec2(tx.x,-tx.y)).rgb+texture(source,uv+vec2(-tx.x,tx.y)).rgb)*.25;
        c=mix(c,aa,.80);
    }
    float z=1.-texture(depthMap,uv).x;
    float front=0.;
    front=max(front,1.-texture(depthMap,uv+dp*vec2(1,0)).x);
    front=max(front,1.-texture(depthMap,uv+dp*vec2(0,1)).x);
    front=max(front,1.-texture(depthMap,uv+dp*vec2(-1,0)).x);
    front=max(front,1.-texture(depthMap,uv+dp*vec2(0,-1)).x);
    float edge=smoothstep(.0008,.003,front-z);
    c*=1.-edge*.14;
    c+=.28*texture(bloom,uv).rgb;
    c*=1.-.954*r;
    c+=vec3(1.,.51,.21)*flash;
    c=mix(c,vec3(.75,.018,.012),damage*min(1.,.06+2.7*r));
    c=sqrt(curve(c*1.07));
    c=mix(vec3(L(c)),c,1.076);
    c=vec3(.014,.019,.036)+c*vec3(1.0,.978,.942);
    c+=.018*(grain(gl_FragCoord.xy+floor(time*13.))-.5);
    outColor=vec4(c*(1.-fade),1.);
}
