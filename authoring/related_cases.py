"""Suggest recordings with shared requirements and a different test condition."""
from collections import Counter


def related_cases(game, key):
    """Use only the current manifest. Never imply these alternatives have run."""
    anchor=game.cases[key]
    checks=anchor.get("checks",{})
    if not checks:
        return None

    def conditions(spec):
        # A retry often has exactly the same score and checks as a clean run.
        # Keep the transition, but ignore incidental differences in its time.
        exits=frozenset(" ".join(line.split()[:4]) for line in spec.get("require",[])
                        if isinstance(line,str) and line.startswith("exit "))
        return frozenset(spec.get("checks",{})),spec["expect"],exits

    routes={name:spec for name,spec in game.cases.items() if spec.get("stage")==anchor.get("stage")}
    distinct={conditions(spec) for spec in routes.values()}
    frequency=Counter(test for required,_,_ in distinct for test in required)
    original=conditions(anchor)
    choices={}
    for name,spec in routes.items():
        signature=conditions(spec)
        other,expect,exits=signature
        shared=checks.keys()&other
        if not shared or signature==original:
            continue
        extra=other-checks.keys()
        # Prefer specific shared requirements over ones all routes carry.
        # For equivalent conditions try the closest recording length.
        rank=(min(frequency[t] for t in shared),-len(shared),-len(extra),
              abs(spec["ticks"]-anchor["ticks"]),name)
        if signature not in choices or rank<choices[signature][0]:
            choices[signature]=(rank,dict(case=name,ticks=spec["ticks"],expect=expect,
                shared=sorted(shared),other_checks={t:spec["checks"][t][:160] for t in sorted(extra)},
                extra_exits=sorted(exits-original[2])[:3]))
    if not choices:
        return None
    ranked=sorted(choices.values())
    return dict(case=key,alternatives=[row for _,row in ranked[:3]],total_conditions=len(ranked),
                scope="Suggested from current case requirements only. Replay to verify coverage. "
                      "Use rehearse with history to follow one value through each selected case.")
