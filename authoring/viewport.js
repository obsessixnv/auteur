// Display exactly the rigid mesh buffers accepted by the native importer.
// Scene positions and edit history belong to the shared inspector.
async function openViewport(){
  const screen=$("preview"), mode=$("mode"), tips=$("tips");
  function fallback(){
    tips.hidden=false;
    tips.classList.add("failure");
    tips.textContent="3D unavailable · Use the top view or enable WebGL 2 and reload.";
    $("legend").hidden=true;
    screen.hidden=mode.hidden=$("camera").hidden=$("focus").hidden=true;
    $("artwork").hidden=$("panels").hidden=true;
    canvas.hidden=$("flat").hidden=false;
    mode.value="top";
    return null;
  }
  const gl=screen.getContext("webgl2",{alpha:false,antialias:true});
  if(!gl||!window.DecompressionStream)return fallback();
  tips.hidden=false;tips.textContent="Loading 3D models…";
  try{
  const program=gl.createProgram();
  function shader(type,code){
    const s=gl.createShader(type);
    gl.shaderSource(s,"#version 300 es\n"+code);
    gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);
  }
  shader(gl.VERTEX_SHADER,`
    layout(location=0) in vec3 point;
    layout(location=1) in vec3 normal;
    layout(location=2) in vec2 uv;
    layout(location=3) in vec3 pigment;
    uniform vec3 eye, right, up, forward, center;
    uniform float stretch;
    uniform vec4 rotation, projection;
    out vec3 n, view, wash;
    out vec2 tex;
    vec3 rotate(vec3 v){
      return v+2.*cross(rotation.xyz,cross(rotation.xyz,v)+rotation.w*v);
    }
    void main(){
      vec3 d=center+rotate(vec3(point.xy,point.z*stretch))-eye;
      float z=dot(d,forward);
      gl_Position=vec4(dot(d,right)*projection.x,dot(d,up)*projection.y,
                       projection.z*z-projection.w,z);
      n=rotate(vec3(normal.xy,normal.z/stretch));
      view=-d;
      tex=uv;
      wash=pigment;
    }
  `);
  shader(gl.FRAGMENT_SHADER,`
    precision highp float;
    uniform sampler2D paint;
    uniform vec3 base, tint;
    uniform bool picking, selected;
    in vec3 n, view, wash;
    in vec2 tex;
    out vec4 pixel;
    void main(){
      if(picking){pixel=vec4(base,1.);return;}
      vec3 N=normalize(n);
      vec3 colour=texture(paint,tex).rgb*base*pow(max(tint*wash,vec3(0.)),vec3(.4545));
      colour*=.64+.42*max(0.,dot(N,normalize(vec3(-.4,.85,.55))))+.07*N.y;
      if(selected){
        float rim=pow(1.-clamp(abs(dot(N,normalize(view))),0.,1.),2.);
        colour=mix(colour,vec3(1.,.73,.26),.17+.8*rim);
      }
      pixel=vec4(colour,1.);
    }
  `);
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))return fallback();
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  gl.disable(gl.DITHER);
  const u={};
  for(const key of "eye right up forward center rotation projection base tint picking selected stretch".split(" "))
    u[key]=gl.getUniformLocation(program,key);
  const white=[1,1,1],cache=new Map();
  function upload(vertices,indices,rgba,w,h,texture,painted=false){
    const stride=painted?11:8;
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    const attributes=[[0,3,0],[1,3,12],[2,2,24]];
    if(painted)attributes.push([3,3,32]);
    for(const [index,count,offset] of attributes){
      gl.enableVertexAttribArray(index);
      gl.vertexAttribPointer(index,count,gl.FLOAT,false,4*stride,offset);
    }
    if(indices.length){
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    }
    if(!texture){
      texture=gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D,texture);
      if(!w){rgba=new Uint8Array([255,255,255,255]);w=h=1}
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
      gl.generateMipmap(gl.TEXTURE_2D);
    }
    let radius=0;
    for(let i=0;i<vertices.length;i+=stride)
      radius=Math.max(radius,Math.hypot(vertices[i],vertices[i+1],vertices[i+2]));
    return {vao,texture,length:indices.length,count:vertices.length/stride,radius,painted};
  }
  if(scene.preview.colliders_only){
    mode.querySelector('[value="models"]').remove();
    mode.value="colliders";
    screen.setAttribute("aria-label","3D collision shapes");
  }
  const meshes=[];
  for(const m of scene.preview.meshes){
    const compressed=Uint8Array.fromBase64?Uint8Array.fromBase64(m.deflate):
      Uint8Array.from(atob(m.deflate),c=>c.charCodeAt(0));
    const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"));
    const bytes=new Uint8Array(await new Response(stream).arrayBuffer());
    const vertices=new Float32Array(bytes.buffer,0,m.vertices*(m.painted?11:8));
    const indices=new Uint32Array(bytes.buffer,vertices.byteLength,m.indices);
    const texture=m.texture?meshes[m.texture-1].texture:null;
    const rgba=bytes.subarray(vertices.byteLength+indices.byteLength);
    meshes.push(upload(vertices,indices,rgba,m.width,m.height,texture,m.painted));
  }
  function primitive(o){
    const key=[o.collider,...o.dims].join("/");
    if(cache.has(key))return cache.get(key);
    const v=[],idx=[];
    if(o.collider===0){
      for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
        const n=[0,0,0],i=v.length/8;
        n[axis]=sign;
        for(const [s,t] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
          const p=[...n];
          p[(axis+1)%3]=s;p[(axis+2)%3]=t;
          v.push(...p.map((x,j)=>x*o.dims[j]/2),...n,0,0);
        }
        idx.push(i,i+1,i+2,i,i+2,i+3);
      }
    }else{
      const [radius,length]=o.dims;
      for(let j=0;j<=17;j++)for(let k=0;k<=24;k++){
        const a=(j<9?j-8:j-9)*Math.PI/16,b=k*Math.PI/12;
        const x=Math.cos(a)*Math.cos(b),z=Math.cos(a)*Math.sin(b),y=Math.sin(a);
        v.push(x*radius,y*radius+(j<9?-1:1)*length/2,z*radius,x,y,z,0,0);
        if(k&&j){const i=v.length/8-1;idx.push(i-26,i-25,i,i-26,i,i-1)}
      }
    }
    const result=upload(new Float32Array(v),new Uint32Array(idx));
    cache.set(key,result);
    return result;
  }
  const all=[...objects,...scene.preview.implicit].filter(o=>o.collider!==undefined);
  const bodies=new Map(all.map(o=>[o.id,o]));
  const mounts=scene.preview.mounts||[];
  for(const o of mounts)all.push(o);
  const camera=playback?.camera||objects.find(o=>o.kind==="camera"&&o.target);
  const mesh=o=>mode.value==="models"&&o.geometry?meshes[o.geometry-1]:primitive(o);
  const active=()=>mode.value!=="top";
  const visible=o=>o.kind==="mount"?mode.value==="models"&&o.shown&&o.stretch!==0:
    mode.value!=="colliders"||o.collision!=="off";
  const add=(a,b,k=1)=>a.map((v,i)=>v+k*b[i]);
  function placeParts(){
    if(playback)return;
    const multiply=([x,y,z,w],[a,b,c,d])=>[
      w*a+x*d+y*c-z*b,w*b+y*d+z*a-x*c,w*c+z*d+x*b-y*a,w*d-x*a-y*b-z*c];
    const anchor=(parent,offset)=>{
      const q=parent.quaternion,[x,y,z,w]=q;
      return add(parent.position,multiply(multiply(q,[...offset,0]),[-x,-y,-z,w]));
    };
    for(const o of mounts){
      const parent=bodies.get(o.parent);
      if(!parent){o.shown=false;continue}
      o.position=anchor(parent,o.offset);
      o.quaternion=multiply(parent.quaternion,o.rotation);
      if(o.target){
        const target=bodies.get(o.target);
        if(!target){o.shown=false;continue}
        const delta=add(anchor(target,o.end),o.position,-1);
        const [a,b]=o.section.map(t=>add(add(o.position,delta,t),[0,-4*t*(1-t)*o.sag,0]));
        const [x,y,z]=add(b,a,-1),run=Math.hypot(x,z);
        const yaw=run?Math.atan2(-x,-z)/2:0,pitch=Math.atan2(y,run)/2;
        o.position=a;
        o.quaternion=multiply([0,Math.sin(yaw),0,Math.cos(yaw)],[Math.sin(pitch),0,0,Math.cos(pitch)]);
        const distance=Math.hypot(x,y,z);
        o.stretch=Math.hypot(...delta)<1e-5||distance<1e-5?0:distance;
      }
    }
  }
  const dot=(a,b)=>a.reduce((sum,v,i)=>sum+v*b[i],0);
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const overlay=$("artwork"),hud=$("panels");
  let sheet,show=true;
  if(scene.replay?.atlas){
    sheet=new Image();
    sheet.src="data:image/png;base64,"+scene.replay.atlas;
    await sheet.decode();
    hud.onclick=()=>{
      show=!show;
      hud.setAttribute("aria-pressed",String(show));
      hud.textContent=show?"HUD":"HUD off";
      draw();
    };
  }
  function panels(w,h,vw,vh,follow){
    hud.hidden=!sheet||!follow||mode.value!=="models";
    overlay.hidden=hud.hidden||!show;
    if(overlay.hidden)return;
    if(overlay.width!==w||overlay.height!==h){overlay.width=w;overlay.height=h}
    const pen=overlay.getContext("2d");
    pen.resetTransform();
    pen.clearRect(0,0,w,h);
    pen.translate(Math.floor((w-vw)/2),Math.ceil((h-vh)/2));
    pen.scale(vw/640,vh/360);
    for(const [,x,y,width,height,u,v,a,b,alpha] of playback.panels()){
      pen.globalAlpha=alpha;
      pen.drawImage(sheet,u,v,a,b,x,y,width,height);
    }
  }
  let yaw,pitch,center,distance,lens,eye,forward,right,up;
  function paint(picking=false){
    placeParts();
    const ratio=Math.min(2,window.devicePixelRatio||1);
    const w=Math.round(width*ratio),h=Math.round(height*ratio);
    if(screen.width!==w||screen.height!==h){screen.width=w;screen.height=h}
    // Keep the 16:9 review frame intact in a narrow inspector.
    const follow=playback?.following();
    const vw=follow?Math.min(w,Math.round(h*16/9)):w;
    const vh=follow?Math.min(h,Math.round(w*9/16)):h;
    if(!picking)panels(w,h,vw,vh,follow);
    gl.viewport(Math.floor((w-vw)/2),Math.floor((h-vh)/2),vw,vh);
    gl.clearColor(...(picking?[0,0,0,1]:[.084,.13,.177,1]));
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const s=Math.sin(yaw),c=Math.cos(yaw),a=Math.sin(pitch),b=Math.cos(pitch);
    forward=[-s*b,-a,-c*b];right=[c,0,-s];up=[-s*a,b,-c*a];
    eye=add(center,forward,-distance);
    const near=Math.max(.002,distance*.001),far=Math.max(1000,distance*6);
    gl.uniform4f(u.projection,vh/(vw*lens),1/lens,(far+near)/(far-near),2*near*far/(far-near));
    gl.uniform3fv(u.eye,eye);
    gl.uniform3fv(u.forward,forward);
    gl.uniform3fv(u.right,right);
    gl.uniform3fv(u.up,up);
    gl.uniform1i(u.picking,picking);
    for(const [index,o] of all.entries()){
      if(!visible(o))continue;
      const m=mesh(o),id=index+1;
      const colour=mode.value==="models"?o.rgb:playback?.exceeded.has(o.id)?[1,.39,.25]:
        o.kind==="dynamic"?[.52,.98,.79]:[.48,.68,.85];
      gl.uniform3fv(u.base,picking?[(id&255)/255,((id>>8)&255)/255,(id>>16)/255]:colour);
      gl.uniform3fv(u.tint,mode.value==="models"?o.tint:white);
      gl.uniform3fv(u.center,o.position);
      gl.uniform4fv(u.rotation,o.quaternion);
      gl.uniform1f(u.stretch,o.stretch??1);
      gl.uniform1i(u.selected,o===current||o.kind==="mount"&&o.parent===current?.id);
      gl.bindTexture(gl.TEXTURE_2D,m.texture);
      gl.bindVertexArray(m.vao);
      if(!m.painted)gl.vertexAttrib3f(3,1,1,1);
      if(m.length)gl.drawElements(gl.TRIANGLES,m.length,gl.UNSIGNED_INT,0);
      else gl.drawArrays(gl.TRIANGLES,0,m.count);
    }
    $("scale").textContent=Number(distance.toPrecision(3))+" m to pivot";
  }
  function cameraView(o=camera){
    if(!o?.target)return;
    center=o.target.split(" ").map(Number);
    const [x,y,z]=add(o.position,center,-1);
    distance=Math.max(.01,Math.hypot(x,y,z));
    yaw=Math.atan2(x,z);pitch=Math.atan2(y,Math.hypot(x,z));
    lens=Math.tan(o.fov*Math.PI/360);
    paint();
  }
  function fit3(){
    placeParts();
    const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
    for(const o of all.filter(visible))o.position.forEach((v,i)=>{
      lo[i]=Math.min(lo[i],v);hi[i]=Math.max(hi[i],v);
    });
    if(!all.some(visible))lo.fill(0),hi.fill(0);
    center=lo.map((v,i)=>(v+hi[i])/2);
    const span=add(hi,lo,-1);
    yaw=-.16;pitch=.95;lens=.46;
    distance=Math.max(2,span[2]*.59,span[1],span[0]*height/width*.57)/lens;
    if(camera&&camera.position[1]===Number(camera.target.split(" ")[1])){
      cameraView();lens*=Math.max(1,16*height/(9*width));
    }
    paint();
  }
  function focus(o){
    if(o.kind==="camera")return cameraView(o);
    if(o.collider===undefined||!visible(o))return;
    center=[...o.position];lens=.46;
    distance=Math.max(.5,mesh(o).radius*4*Math.max(1,height/width));
  }
  function zoom3(factor){
    playback?.detach();
    distance=clamp(distance/factor,.04,1e6);paint();
  }
  function hit(x,y){
    paint(true);
    const pixel=new Uint8Array(4);
    gl.readPixels(Math.floor(x*screen.width/width),screen.height-1-Math.floor(y*screen.height/height),
                  1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
    const o=all[pixel[0]+256*pixel[1]+65536*pixel[2]-1];
    if(o?.kind==="mount")return bodies.get(o.parent)?.field?bodies.get(o.parent):null;
    return o?.field?o:null;
  }
  // Drag in the horizontal plane. Use the image plane for front-on stages.
  function point(x,y,at){
    const ray=add(add(forward,right,(2*x-width)*lens/height),up,(1-2*y/height)*lens);
    if(Math.abs(forward[1])<.15){
      const depth=dot(add(at,eye,-1),forward);
      return add(eye,ray,depth);
    }
    const t=(at[1]-eye[1])/ray[1];
    return t>0&&t<distance*100?add(eye,ray,t):null;
  }
  let gesture;
  screen.oncontextmenu=e=>e.preventDefault();
  screen.onpointerdown=e=>{
    if(gesture)return;
    const x=e.offsetX,y=e.offsetY;
    const o=e.button===0?hit(x,y):null;
    const move=!playback&&o&&o===current&&!o.lock;
    if(o)pick(o,false);else paint();
    gesture={x,y,yaw,pitch,center,pan:e.button!==0,raise:e.shiftKey,id:e.pointerId};
    if(move)Object.assign(gesture,{o,old:[...o.position],start:point(x,y,o.position)});
    screen.setPointerCapture(e.pointerId);screen.style.cursor=move?"move":"grabbing";
  };
  screen.onpointermove=e=>{
    const g=gesture;
    if(!g||g.id!==e.pointerId)return;
    const dx=e.offsetX-g.x,dy=e.offsetY-g.y,unit=distance*2*lens/height;
    if(Math.hypot(dx,dy)<2&&!g.moved)return;
    g.moved=true;
    if(g.o){
      const end=point(e.offsetX,e.offsetY,g.old);
      if(!g.raise&&(!end||!g.start))return;
      const delta=g.raise?[0,-dy*unit,0]:add(end,g.start,-1);
      const step=Number($("snap").value);
      g.o.position=g.old.map((v,i)=>{
        if(Math.abs(delta[i])<1e-8)return v;
        const value=v+delta[i];
        return Number((step?Math.round(value/step)*step:value).toFixed(4));
      });
      inputs.forEach((field,i)=>field.value=g.o.position[i]);
    }else if(g.pan){
      playback?.detach();
      center=add(add(g.center,right,-dx*unit),up,dy*unit);
    }else{
      playback?.detach();
      yaw=g.yaw-dx*.007;
      pitch=clamp(g.pitch+dy*.007,-1.569,1.569);
    }
    paint();
  };
  screen.onpointerup=screen.onpointercancel=screen.onlostpointercapture=e=>{
    if(gesture?.id!==e.pointerId)return;
    if(gesture.o)remember(gesture.o,gesture.old);
    gesture=null;screen.style.cursor="grab";
  };
  screen.onwheel=e=>{e.preventDefault();if(!gesture)zoom3(e.deltaY<0?1.17:1/1.17)};
  function controls(){
    if(!active())overlay.hidden=hud.hidden=true;
    screen.hidden=tips.hidden=$("focus").hidden=!active();
    $("camera").hidden=!active()||!camera;
    $("focus").disabled=!current;
    canvas.hidden=$("legend").hidden=active();
    document.querySelector("footer .desktop").hidden=active();
    tips.textContent="Drag to orbit · Right drag to pan · Drag selection to move · Shift to lift";
  }
  $("camera").onclick=()=>{if(playback)playback.follow();else cameraView(current?.kind==="camera"?current:camera)};
  $("fit").onclick=()=>{playback?.detach();fit()};
  $("focus").onclick=()=>{playback?.detach();focus(current);paint()};
  mode.hidden=false;$("flat").hidden=true;
  mode.onchange=()=>{controls();if(!active()||!center)fit();else draw()};
  controls();
  screen.addEventListener("webglcontextlost",()=>{viewport=fallback();fit()});
  return {active,draw:()=>playback?.following()?cameraView():paint(),fit:fit3,focus,zoom:zoom3};
  }catch(error){
    console.error(error);
    return fallback();
  }
}
openViewport().then(view=>{
  viewport=view;
  if(width&&height){fit();refresh()}
});
