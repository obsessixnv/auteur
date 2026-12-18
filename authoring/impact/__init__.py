"""Optional generated, positional material sounds for the portable impact rules."""
import json
from pathlib import Path

from . import synthesis


def sounds(out):
    """Add three variants of each cue and return rows to put before world.complete.

    Place the portable impact.ts beside the generated rules/impact_sounds.ts.
    This leaves existing rules, world files and sound names untouched.
    """
    folder = Path(out)
    art = folder / "impacts"
    rule = folder / "rules" / "impact_sounds.ts"
    if rule.exists() or art.exists():
        raise FileExistsError("Expected new impacts/ and rules/impact_sounds.ts destinations")
    art.mkdir(parents=True)
    rule.parent.mkdir(exist_ok=True)
    rows, cues = [], {}
    for material in synthesis.DURATION:
        names = []
        for variant in "abc":
            name = f"impact_{material}_{variant}"
            names.append(name)
            synthesis.write(art / f"{name}.wav", material, variant)
            rows.append(f"sound.{name} impacts/{name}.wav\n")
        cues[material] = names
    step, swing = cues.pop("step"), cues.pop("swing")
    rule.write_text(
        "// Generated with the matching WAV files by authoring.impact.sounds.\n"
        "function impactSounds(): ImpactOptions {\n"
        "  return { sounds: " + json.dumps(cues, indent=4) + ", gain: 0.94 };\n"
        "}\n"
        "\n"
        "// Supply the positions only on the first frame of each event.\n"
        "function impactSteps(w: World, left?: Vec3, right?: Vec3, strike?: Vec3): void {\n"
        "  const feet = " + json.dumps(step) + ";\n"
        "  const air = " + json.dumps(swing) + ";\n"
        "  const pick = (p: Vec3, offset: number, names: string[]) =>\n"
        "    names[Math.abs(w.tick * 47 + Math.round(79*p.x + 23*p.z) + offset) % names.length];\n"
        "  if (left) w.soundAt(pick(left, 1, feet), left, 0.40);\n"
        "  if (right) w.soundAt(pick(right, 2, feet), right, 0.40);\n"
        "  if (strike) w.soundAt(pick(strike, 0, air), strike, 0.48);\n"
        "}\n",
        encoding="utf-8",
    )
    return "".join(rows)
