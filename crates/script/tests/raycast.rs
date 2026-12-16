use kernel::{Input, Kernel, Scene};
use script::Rules;

#[test]
fn typed_suspension_supports_a_falling_body_and_repeats_on_restart() {
    let root = std::path::Path::new(env!("CARGO_TARGET_TMPDIR")).join("raycast");
    let dir = root.join("rules");
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(
        dir.join("suspension.ts"),
        r#"
        rule("springs", w => {
            const car = w.body(2)!;
            const { x, y, z } = car.position;
            // Dampen the actual change in ride height. Gravity acts over
            // six substeps after the single push, even at equilibrium.
            const travel = (y-w.value("height"))*60;
            let contacts = 0;
            let lift = 0;
            for (const dx of [-0.8, 0.8]) for (const dz of [-1.6, 1.6]) {
                const hub = {x:x+dx, y, z:z+dz};
                const road: RayHit | undefined = w.raycast(hub, {...hub, y:y-1.3}, [car.id]);
                if (!road) continue;
                if (road.id !== 1 || road.normal.y !== 1) throw Error("wrong ground");
                ++contacts;
                lift += Math.max(0, 100*(1.3-road.distance)-16*travel) / 4;
            }
            car.push(0, lift/60, 0);
            w.set("height", y);
            w.set("contacts", contacts);
        });"#,
    )
    .unwrap();
    let files = script::compile(&dir, &root.join("compiled")).unwrap();
    let drive = || {
        let mut rules = Rules::load(&files).unwrap();
        let mut kernel = Kernel::new(
            &Scene::parse(
                "gravity 0 -9.81 0
             body 1 static box 20 1 20 at 0 -0.5 0
             body 2 dynamic box 2 1 4 at 0 1.6 0
             value height 1.6
             value contacts 0",
            )
            .unwrap(),
        );
        let mut trace = vec![kernel.state_hash()];
        let mut low = 1.6_f32;
        for i in 0..180 {
            rules.run(&mut kernel, &Input::default()).unwrap();
            if i == 0 || i > 120 {
                assert_eq!(
                    kernel.structure().values["contacts"],
                    if i == 0 { 0. } else { 4. }
                );
            }
            kernel.step(Input::default());
            low = low.min(kernel.bodies()[1].position[1]);
            trace.push(kernel.state_hash());
        }
        let y = kernel.bodies()[1].position[1];
        assert!(low > 0.8 && low < 1.2, "lowest centre height {low}");
        assert!((y - 1.2019).abs() < 0.005, "settled height {y}");
        trace
    };
    assert_eq!(drive(), drive());
}

fn rules(js: &str) -> Rules {
    Rules::load(&[("probe.js".into(), js.into())]).unwrap()
}

fn stage(id: u64) -> Kernel {
    Kernel::new(
        &Scene::parse(&format!(
            "gravity 0 0 0
        body 1 static box 16 1 4 at 0 -0.5 0
        body 3 static ball 1 at 0 7 0 collision off
        body {id} dynamic ball 1 at 0 3 0
        value surface 0"
        ))
        .unwrap(),
    )
}

#[test]
fn every_rule_reads_the_same_surface_before_the_tick() {
    let mut r = rules(
        r#"
        rule("move", w=>{w.body(4).place(7,3,0);});
        rule("probe", w=>{
            const start={x:0,y:10,z:0};
            const end={x:0,y:0,z:0};
            const h=w.raycast(start,end);
            if (!Object.isFrozen(h) || !Object.isFrozen(h.point) || !Object.isFrozen(h.normal)) throw Error("mutable");
            if (h.id===4 && (h.distance!==6 || h.point.y!==4 || h.normal.y!==1)) throw Error("wrong hit");
            if (w.raycast(start,end,[4]).id!==1) throw Error("ignore");
            if (w.raycast(start,end,[1,4])!==undefined) throw Error("miss");
            w.set("surface",h.id);
        });"#,
    );
    let mut k = stage(4);
    for expected in [4., 1.] {
        r.run(&mut k, &Input::default()).unwrap();
        assert_eq!(k.structure().values["surface"], expected);
        k.step(Input::default());
    }
}

#[test]
fn rejected_queries_exit_atomically_and_leave_the_next_context_clean() {
    let mut k = stage(4);
    let before = k.state_hash();
    let mut other = stage(8);
    let mut scan =
        rules("rule('scan', w=> w.set('surface',w.raycast({x:0,y:8,z:0},{x:0,y:1,z:0}).id));");
    for (call, expected) in [
        ("w.raycast(p,p)", "distinct"),
        ("w.raycast(p,{x:1e90,y:1,z:1})", "physics precision"),
        ("w.raycast(p,{x:0,y:NaN,z:1})", "finite"),
        ("w.raycast(p,q,[4,-1])", "stable body IDs"),
        ("w.raycast(p,q,4)", "list of body IDs"),
    ] {
        let mut bad = rules(&format!(
            "rule('bad', w=>{{w.set('surface',99); const p={{x:0,y:4,z:0}}, q={{x:0,y:0,z:0}}; {call};}});"
        ));
        let err = bad.run(&mut k, &Input::default()).unwrap_err().to_string();
        assert!(err.contains(expected), "{err}");
        assert_eq!(k.state_hash(), before);
        scan.run(&mut other, &Input::default()).unwrap();
        assert_eq!(other.structure().values["surface"], 8.);
        other.step(Input::default());
    }
}
