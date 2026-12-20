# 0141 · Stress the crane at contact

Provisional, chosen unattended. Human review is open.

[Rift Courier](0139-rift-courier.md) measures the authored flight envelope. [Breakwater](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md) instead drives a heavy trolley and lets the physics engine determine the path of a suspended ball, its cable and 56 loose modules. This is a short test in one yard with a proxy for a live relay. It uses no collapse animation.

## Failures found during development

A moving fixed anchor produced a 14.49 m ball height at tick 199 in an early diagonal trial. The drive now commands velocity on a 72,000 kg dynamic carriage. Its vertical correction keeps the carriage on the rail. The ball and modules receive no scripted motion. A direct distance constraint still allowed the drawn cable to pass through the tower. Three dynamic capsules put the cable in the contact solver.

With a radius of 84 mm and six substeps, four out of nine test runs produced impossible speeds. One game awarded a win despite a 302 m/s peak. A score alone cannot detect this. At a 145 mm radius and twelve substeps, alternating the drive every 135 ticks still exceeded the height bound. A drive brake alone made that trial worse. Spherical joints passed that reversal but failed the 80-tick reversal. Keep both trials.

## Local decision

Use four short distance constraints at the ends of the capsules. Each allows a 2 mm gap. Set 18 substeps on this world only. Brake the carriage above 9.8 m/s load speed or 7.1 m load height. This limits drive input without steering the ball. The [stress script](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/stress.py) varies brake timing, depth input and repeated reversals independently of the seven package cases. It checks speed, height, end-to-end overextension and carriage drift even after a shift ends.

This combination passed the bounded set. The instability in other configurations remains open in the solver. No global default or tolerances in another game changed. The end-to-end length check cannot see a local gap in a folded chain. A future general check should record individual anchor separation, angular velocity and energy around a contact. The earlier cases should then be reduced to a small solver fixture before changing the kernel.
