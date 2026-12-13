"""C5. A wave of cheering hikers in front of a 50 by 10 kinetic display."""
from rig import HERE, JACKET, figure

PALETTE = ("0.10 0.69 0.72", "0.37 0.94 0.76", "1.0 0.85 0.36",
           "1.0 0.49 0.20", "0.99 0.29 0.41", "0.86 0.29 0.68",
           "0.53 0.37 0.82", "0.25 0.49 0.84")
CREW = (3, 1, 4, 2)
# A jacket needs contrast against its own backboard throughout the wave.
PANELS = (7, 4, 1, 6)

def phase(t, col):
    # The net acceleration alternates between +/-0.981 m/s^2 for a second
    # each. Offset depth by a quarter period so no two pauses coincide.
    j = (t + col*5) % 120
    a = 1 if j < 60 else -1
    u = (j % 60) / 60
    return a, a*0.981*u*(u-1)/2, a*0.981*(u-0.5)

def scene():
    yield """# Jubilee. Each moving light has its own mass and collider.
world.gravity 0 -9.81 0
world.substeps 36
1.body static
1.shape box 18 0.12 5
1.position 0 -0.06 0
1.colour 0.18 0.43 0.49
2.body static
2.shape box 18 7 0.2
2.position 0 3.5 -2.35
2.colour 0.09 0.14 0.26
3.body static
3.shape box 18 0.08 0.06
3.position 0 1.92 -2.2
3.colour 0.39 0.82 0.81
90.view 32
90.position 0 3.2 11.6
90.target 0 2.8 -0.5"""
    for p, colour in enumerate(CREW, 1):
        x = (p-2.5)*2.8
        backdrop = (p-2.5)*3.35
        yield figure(p*1000,(x,0,0.10)).replace(JACKET, PALETTE[colour])
        yield f"""{10+p}.body static
{10+p}.shape box 2.08 1.58 0.12
{10+p}.position {backdrop:.2f} 0.79 -2.2
{10+p}.colour {PALETTE[PANELS[p-1]]}"""
    for row in range(10):
        for slot in range(50):
            col, side = divmod(slot, 2)
            i = 10000 + row*50+slot
            _, dy, vy = phase(0, col)
            _, dz, vz = phase(30, col)
            sphere = row in (1, 4, 7)
            shape = "ball 0.073" if sphere else "box 0.154 0.104 0.08"
            # Opposing balls meet at different times during the ten seconds.
            vx = (1-2*side)*0.048/(1+((col*17+row*27)%78)*0.1) if sphere else 0
            spin = 0 if sphere else (1-2*side)*(1.3+row*0.17)
            ink = PALETTE[(row+abs(slot*2-49)//6) % len(PALETTE)]
            yield f"""{i}.body dynamic
{i}.shape {shape}
{i}.position {(slot-24.5)*0.242:.6f} {2.28+0.37*row+dy:.7f} {-1.05+dz:.7f}
{i}.mass {10/9.81:.9f}
{i}.velocity {vx:.8f} {vy:.8f} {vz:.8f}
{i}.angular_velocity 0 0 {spin:.3f}
{i}.load {101+col}
{i}.colour {ink}
{i}.roughness {0.17 if sphere else 0.56}"""
    yield "world.complete"

def controls():
    yield "# Four seats cue the arms. Streams 101 to 125 supply the panel loads."
    for t in range(600):
        for p in range(1,5):
            n = t - (p-1)*11
            if n >= 0 and n%45 == 0:
                yield f"{t} {p} " + ("-right +left" if n%90==0 else "-left +right")
        for col in range(25):
            if t==0 or (t+5*col)%30==0:
                y = 10 + phase(t, col)[0]
                z = phase(t+30, col)[0]
                yield f"{t} {101+col} +force_y={y} +force_z={z}"

if __name__ == "__main__":
    for kind, lines in (("world",scene()), ("log",controls())):
        (HERE/("jubilee."+kind)).write_text("\n".join(lines)+"\n", encoding="utf-8")
