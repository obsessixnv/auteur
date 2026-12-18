/**
 * The leech of a torn sail moves before its hem. Each narrow strip hangs from
 * successive sewn folds. A wave reaches these folds in sequence and increases
 * in amplitude toward the free edge. Rest coordinates and axes are generated
 * by the cloth cutter in rigging.py, with a separate chain for each tear.
 */
function saltwind(w:World) {
  const t=w.tick/60
  const breeze=(.79+.18*Math.sin(t*.92)+.14*Math.sin(t*1.643+.9))*Math.min(1,t*1.75)
  const swell=t*2.14+.43*Math.sin(t*.683)
  let qx=0,qy=0,qz=0,qw=1,angle=0
  let x=0,y=0,z=0,rx=0,ry=0,rz=0
  for(const a of SALT_FOLDS) {
    const body=w.body(a[0])
    if(!body) continue
    const row=a[1],phase=a[9],delay=a[10]
    if(row===0) {
      // The top strip is pinned to the yardarm along its whole upper edge.
      x=a[2]; y=a[3]; z=a[4]
      qx=0; qy=0; qz=0; qw=1; angle=0
    } else {
      // Carry the next seam about the previous seam, preserving the distance
      // between them. The narrow panels never turn to face the camera.
      const ax=a[2]-rx,ay=a[3]-ry,az=a[4]-rz
      const u=2*(qy*az-qz*ay),v=2*(qz*ax-qx*az),k=2*(qx*ay-qy*ax)
      x+=ax+qw*u+qy*k-qz*v
      y+=ay+qw*v+qz*u-qx*k
      z+=az+qw*k+qx*v-qy*u
      body.place(x,y,z)
    }
    const deflection=a[8]*breeze*(
        .57*Math.sin(swell+phase-delay)
       +.37*Math.sin(1.81*swell+.55*phase-1.6*delay)
       +.22*Math.sin(3.21*swell+.93*phase-2.53*delay)
       +.14*Math.sin(4.12*swell+1.93*phase-3.18*delay))
    const half=.5*(deflection-angle)
    const s=Math.sin(half),c=Math.cos(half)
    const u=a[5]*s,v=a[6]*s,k=a[7]*s
    const nx=qw*u+qx*c+qy*k-qz*v
    const ny=qw*v+qy*c+qz*u-qx*k
    const nz=qw*k+qz*c+qx*v-qy*u
    qw=qw*c-qx*u-qy*v-qz*k
    qx=nx; qy=ny; qz=nz
    body.turn(qx,qy,qz,qw)
    rx=a[2]; ry=a[3]; rz=a[4]; angle=deflection
  }
}
