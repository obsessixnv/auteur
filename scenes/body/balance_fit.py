"""Calibrate the approach and turns with the trail example. The example
stops before target five. FLOORS=0,0.001,-0.001 checks all three grounds.
"""
import os
import sys
import fit

fit.ranges=dict(
    leg=(.768,.009,.73,.789),
    follow=(.71,.14,.15,1.05), track=(.78,.11,.38,1.22),
    rate=(.25,.13,-.04,.78), balance=(.68,.37,-.3,1.9),
    arm=(.13,.1,-.1,.38), lean=(.035,.035,-.09,.14), support=(.152,.02,.08,.23),
    omega=(3.25,.25,2.4,4.2), lead=(1.,.51,-.5,2.4),
    bank=(.21,.19,-.25,.7), rollrate=(.035,.023,-.01,.1),
    pitch=(.2,.19,-.25,.7), pitchrate=(.035,.023,-.01,.1),
    knee_bias=(.98,.14,.4,1.32), hip_bias=(.96,.14,.35,1.44), ankle_bias=(1.,.08,.43,1.33),
    lift=(.083,.01,.055,.12),velocity=(.04,.08,-.2,.39),place=(.12,.15,-.4,.85),
    slope=(.14,.2,-.25,.81)
)

if __name__=="__main__":
    os.environ.setdefault("CALIBRATOR","target/debug/examples/trail")
    stages=[(int(l),float(t)) for l,k,a,b in
            (entry.split(":") for entry in sys.argv[2].split(",")) for t in
            [float(a)+(float(b)-float(a))*i/max(1,int(k)-1) for i in range(int(k))]]
    fit.train(sys.argv[1],stages,int(os.getenv("SEED","311")),warm=os.getenv("WARM",""))
