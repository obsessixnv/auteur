"""Measure the gap between each drawn length of cable and the slipway."""

def cable(row):
    """Use the native poses of each visible section to reconstruct both ends."""
    lengths={int(k):float(v) for k,v in (s.split("=") for s in row["stretch"].split())}
    poses=row["mounts"].split()
    for i in range(0,len(poses),8):
        ident=int(poses[i])
        if not 20<=ident<30:
            continue
        x,y,z,qx,qy,qz,qw=map(float,poses[i+1:i+8])
        length=lengths[ident]
        dx=-2*(qx*qz+qw*qy)*length
        dy=2*(qw*qx-qy*qz)*length
        dz=-(1-2*(qx*qx+qy*qy))*length
        yield ident,(x,y,z),(x+dx,y+dy,z+dz)


def clearance(a,b):
    # The only change of grade on this part of the road is at station 213.
    for t in (0,1,(-213-a[2])/(b[2]-a[2]) if b[2]!=a[2] else -1):
        if 0<=t<=1:
            y=a[1]+(b[1]-a[1])*t
            z=a[2]+(b[2]-a[2])*t
            yield y-.035-(2.6-.206*max(0,-z-213))
