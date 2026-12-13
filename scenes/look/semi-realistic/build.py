"""Run python3 scenes/look/semi-realistic/build.py to regenerate all scenery."""
from forms import mix, add, vec, Frame, ROOT, bodies, turn_y, world
from terrain import landscape, swift
from refuge import house, quay, skiff
from paint import paint


def main():
    paint()
    w = Frame(rotation=turn_y(.654))
    landscape(w)
    inn = w.child((1.86, 0, 0), turn_y(-.615))
    house(inn)
    quay(inn)
    boat = inn.child((4.39, 0, 4.44), turn_y(1.63))
    world.append(f"value.skiff_first {len(bodies)+1}")
    skiff(boat)
    world.append(f"value.skiff_last {len(bodies)}")
    cleat = boat.at((0, .578, -1.964))
    post = inn.at((1.064, 1.47, 4.18))
    def rope(t):
        return add(mix(cleat, post, t), (0, -.52*t*(1-t), 0))
    for j in range(6):
        Frame().beam(rope(j/6), rope((j+1)/6), .027, "B29A70")
    world.append(f"value.sky_first {len(bodies)+1}")
    swift(w)
    world.append(f"value.sky_last {len(bodies)}")
    for axis, value in zip("xyz", w.at((20.5, -4.4, 19.7))):
        world.append(f"value.glide_{axis} {value:.8g}")
    for key, p in (("eye", (.84, 3.35, 16.76)), ("aim", (.32, 2.55, 0))):
        for axis, value in zip("xyz", w.at(p)):
            world.append(f"value.{key}_{axis} {value:.8g}")
    world.extend(["", "8000.view 35", "8000.position "+vec(w.at((-.75, 3.8, 17.5))),
                  "8000.target 0 2.58 0", "world.complete"])
    assert len(bodies) <= 1600
    print(len(bodies), "bodies")
    (ROOT/"show.world").write_text("\n".join(world)+"\n")

if __name__ == "__main__":
    main()
