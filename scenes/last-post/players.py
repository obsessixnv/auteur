"""Sample a pair of helpers. Do not prescribe a pose or a body position."""
from random import Random
from walk import sequence as approach

SIGNAL=(1,2,3,2,1,3)
HZ=60
GRIP=930


def keys(seed, alone=0):
    rng=Random(60100+seed)
    start=GRIP+rng.randint(-14,38)
    events=[]
    def add(t,p,n):
        if p!=alone:
            events.append((t,p,n))
    first=rng.choice([1,2])
    for p in (1,2):
        add(start-(rng.randint(6,47) if p==first else 0),p,'+grab +fire')
        add(start+rng.randint(35,272),p,'+forward')
    # One porter may brake to check the address. Both must wait, then
    # keep the remainder of the route in step. Each step takes 44 ticks.
    pause=seed%4
    if pause:
        step=rng.randint(4,14)
        at=start+288+44*step-rng.randint(6,36)
        add(at,first,'-forward')
        add(at+44*pause,first,'+forward')
    for p in (1,2):
        add(start+44*pause+rng.randint(1131,1162),p,'-forward')
        add(start+44*pause+rng.randint(1174,1192),p,'-grab -fire')
    return ''.join(f'{t} {p} {n}\n' for t,p,n in sorted(events))


def peal(seed, start):
    rng=Random(7519+seed)
    events=[]
    for i,mask in enumerate(SIGNAL):
        for p in (1,2):
            if mask & p:
                when=start+i*90+60+rng.randint(-8,8)
                for t,sign in ((when,'+'),(when+rng.randint(5,14),'-')):
                    events.append((t,p,sign+'fire '+sign+'grab'))
    return ''.join(f'{t} {p} {n}\n' for t,p,n in sorted(events))


def sequence(seed):
    return approach(seed)+keys(seed)


def signal_time(seed):
    # The conductor counts the workers' agreed steps. This is only
    # a prediction for the player, never a request to change scenes.
    start=max(int(row.split()[0]) for row in keys(seed).splitlines() if '+grab' in row)
    return start+1468+44*(seed%4)


def complete(seed):
    return sequence(seed)+peal(seed,signal_time(seed))


if __name__=='__main__':
    import sys
    print(complete(int(sys.argv[1]) if len(sys.argv)>1 else 0),end='')
