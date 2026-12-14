//! Exercise the author interface in fresh processes. A world with no bodies
//! lets us predict the exact hash of the chosen values independently of eng.
use std::{
    fmt::Write,
    fs,
    path::PathBuf,
    process::{Command, ExitStatus, Stdio},
    time::{Duration, Instant},
};

const WORLD: &str = "\
20.view 40
20.position 0 0 6
20.target 0 0 0
value.route 0
value.fare -4.5
world.complete
";

const EN: &str = "\
agent Station agent
clerk Ticket clerk
ask Where are you going?
port Harbour
lake Lake
hill Hill
offer Shall I book it?
buy Book one ticket
back Change destination
";

const CS: &str = "\
agent Průvodčí
clerk Pokladní
ask Kam jedete?
port Přístav
lake Jezero
hill Kopec
offer Mám udělat rezervaci?
buy Jednu jízdenku prosím
back Změnit cíl
";

struct Game(PathBuf);

impl Game {
    fn new(name: &str) -> Self {
        let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(format!("dialogue-{name}"));
        fs::create_dir_all(&path).unwrap();
        let game = Self(path);
        game.write("game.world", WORLD);
        game.write("station.strings", EN);
        game.write("cz.strings", CS);
        game.write("keys.log", "");
        game
    }

    fn write(&self, name: &str, data: &str) {
        fs::write(self.0.join(name), data).unwrap();
    }

    fn read(&self, name: &str) -> String {
        fs::read_to_string(self.0.join(name)).unwrap()
    }

    fn launch(&self, from: usize, steps: usize, trace: bool, extra: &[&str]) -> ExitStatus {
        // Old output cannot count as evidence for a new run.
        self.write("run.hashes", "");
        self.write("run.tsv", "");
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_eng"));
        cmd.current_dir(&self.0).args([
            "run",
            "game.world",
            "--dialogue",
            "station.dialogue",
            "--inputs",
            "keys.log",
            "--ticks",
            &steps.to_string(),
            "--hashes",
            "run.hashes",
        ]);
        if trace {
            cmd.args(["--trace", "run.tsv"]);
        }
        if from > 0 {
            cmd.args(["--from", &from.to_string()]);
        }
        let mut child = cmd
            .args(extra)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(fs::File::create(self.0.join("stderr.txt")).unwrap())
            .spawn()
            .unwrap();
        let start = Instant::now();
        loop {
            if let Some(status) = child.try_wait().unwrap() {
                return status;
            }
            if start.elapsed() >= Duration::from_secs(30) {
                let _ = child.kill();
                let _ = child.wait();
                panic!("eng run exceeded 30 seconds in {:?}", self.0);
            }
            std::thread::sleep(Duration::from_millis(2));
        }
    }

    fn run(&self, from: usize, end: usize, extra: &[&str]) -> Vec<String> {
        let out = self.launch(from, end - from, true, extra);
        assert!(
            out.success(),
            "{:?} {from}..={end} {extra:?} {}",
            self.0,
            self.read("stderr.txt")
        );
        let trace = self.read("run.tsv");
        let mut lines = trace.lines();
        assert_eq!(
            lines.next(),
            Some("tick\thash\tview\tsubtitle\tsounds\tinput\tbodies\tdialogue\tselected\tvalues")
        );
        let rows: Vec<_> = lines.map(str::to_owned).collect();
        assert_eq!(rows.len(), end - from + 1);
        let hashes = self.read("run.hashes");
        assert_eq!(hashes.lines().count(), rows.len());
        for (tick, (row, hash)) in (from..).zip(rows.iter().zip(hashes.lines())) {
            let fields: Vec<_> = row.split('\t').collect();
            assert_eq!(fields.len(), 10, "{row}");
            assert_eq!(fields[0], tick.to_string());
            assert_eq!(hash, format!("{tick} {}", fields[1]));
        }
        rows
    }

    fn reject(&self, reason: &str, extra: &[&str]) {
        let out = self.launch(0, 2, true, extra);
        let error = self.read("stderr.txt");
        assert_eq!(out.code(), Some(1), "{reason} {error}");
        assert!(error.contains("eng: "), "{reason} {error}");
        assert!(self.read("run.hashes").is_empty(), "{reason}");
    }
}

// FNV-1a over the expected names in sorted order and little-endian f64s.
// No camera, input, labels, or tick number contribute to this hash.
fn check(row: &str, name: &str, node: i32, focus: usize, route: i32, fare: f64) {
    let fields: Vec<_> = row.split('\t').collect();
    assert_eq!(fields[7], name, "{row}");
    assert_eq!(fields[8], focus.to_string(), "{row}");
    let mut hash = 0xcbf2_9ce4_8422_2325u64;
    let mut values = Vec::new();
    for (key, value) in [
        ("dialogue_focus", focus as f64),
        ("dialogue_node", f64::from(node)),
        ("fare", fare),
        ("route", f64::from(route)),
    ] {
        values.push(format!("{key}={value}"));
        for b in key.bytes().chain(value.to_le_bytes()) {
            hash = (hash ^ u64::from(b)).wrapping_mul(0x100_0000_01b3);
        }
    }
    assert_eq!(fields[9], values.join(" "), "{row}");
    assert_eq!(fields[1], format!("{hash:016x}"), "{row}");
}

#[test]
fn two_routes_per_seed_keep_every_choice_and_consequence_across_translation_and_seek() {
    let mut checked = 0;
    let mut recovered = 0;
    for seed in 73101u32..=73120 {
        let game = Game::new(&seed.to_string());
        let mut n = seed;
        let mut draw = |bound: usize| {
            n = n.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            (n >> 8) as usize % bound
        };
        let start = if seed.is_multiple_of(4) {
            0
        } else {
            1 + draw(7)
        };
        let player = 1 + draw(4);
        let count = 2 + draw(2);
        let mut stops = ["port", "lake", "hill"];
        stops.rotate_left(draw(3));
        if draw(2) == 1 {
            stops.swap(0, 1);
        }
        let stops = &stops[..count];
        let mut hall = String::from("node hall agent ask\n");
        let mut nodes = Vec::new();
        let mut replies = Vec::new();
        let price = 1.25 + draw(100) as f64 / 4.;
        for (i, stop) in stops.iter().enumerate() {
            let fare = price + i as f64;
            let number = i + 1;
            writeln!(hall, "choice {stop} {stop} route {number} fare {fare}").unwrap();
            let speaker = if i == 0 { "clerk" } else { "agent" };
            let mut node = format!("node {stop} {speaker} offer\nchoice buy end fare -{fare}\n");
            if i == 0 || draw(2) == 1 {
                node.push_str("choice back hall route 0 fare -4.5\n");
            }
            replies.push(node.lines().count() - 1);
            nodes.push(node);
        }
        // The entry can be declared anywhere. Include both forward
        // references and backwards jumps, using declaration order for IDs.
        let entry = draw(count + 1);
        nodes.insert(entry, hall);
        game.write(
            "station.dialogue",
            &format!(
                "dialogue 1\nstart {start} {player} hall\n{}dialogue.complete\n",
                nodes.concat()
            ),
        );
        let up = draw(2) == 1;
        let arrow = if up { "up" } else { "down" };
        let move_at = start + draw(5);
        let release = move_at + 2 + draw(4);
        let enter = release + 1 + draw(3);
        let let_go = enter + 2 + draw(5);
        let buy = let_go + 1 + draw(3);
        let end = buy + 4;
        let mut keys = format!(
            "{enter} {player} +ok\n{let_go} {player} -ok\n\
             {buy} {player} +ok\n{} {player} -ok\n",
            buy + 2
        );
        print!("seed {seed} player {player} start {start} ");
        game.write("keys.log", &keys);
        let direct = game.run(0, end, &[]);
        keys.insert_str(
            0,
            &format!("{move_at} {player} +{arrow}\n{release} {player} -{arrow}\n"),
        );
        game.write("keys.log", &keys);
        let moved = game.run(0, end, &[]);
        let selected = if up { count } else { 2 };
        assert_eq!(direct[..=move_at], moved[..=move_at], "seed {seed}");
        for (rows, choice) in [(&direct, 1), (&moved, selected)] {
            let fare = price + (choice - 1) as f64;
            let route = choice as i32;
            let stop_node = route + i32::from(choice > entry);
            for (tick, row) in rows.iter().enumerate() {
                if tick < start {
                    check(row, "-", -1, 0, 0, -4.5);
                } else if tick <= enter {
                    let focus = if tick > move_at { choice } else { 1 };
                    check(row, "hall", entry as i32 + 1, focus, 0, -4.5);
                } else if tick <= buy {
                    check(row, stops[choice - 1], stop_node, 1, route, fare);
                } else {
                    check(row, "-", 0, 0, route, -fare);
                }
                checked += 1;
            }
        }
        // The game still has to make the same choices without tracing.
        let hashes = game.read("run.hashes");
        assert!(
            game.launch(0, end, false, &[]).success(),
            "seed {seed} {}",
            game.read("stderr.txt")
        );
        assert_eq!(game.read("run.hashes"), hashes, "seed {seed}");

        // Only the first stop uses this speaker. The recorded player
        // chose another stop, but loading must still fail immediately.
        game.write("partial.strings", &CS.replace("clerk Pokladní\n", ""));
        game.reject(
            &format!("seed {seed} missing clerk"),
            &["--strings", "partial.strings"],
        );
        assert!(game.read("run.tsv").is_empty(), "seed {seed}");
        let translated = game.run(0, end, &["--strings", "cz.strings"]);
        assert_eq!(moved, translated, "seed {seed}");
        let from = match seed % 5 {
            0 => start,
            1 => move_at + 1,
            2 => enter,
            3 => enter + 1,
            _ => buy + 1,
        };
        let sought = game.run(from, end, &[]);
        assert_eq!(sought, moved[from..], "seed {seed}");
        recovered += sought.len();

        // Visit the first stop, take the back edge, then buy the same
        // ticket as the keyboard run using only pointer clicks.
        let mut clicks = String::new();
        for (i, (rows, choice)) in [
            (count, 1),
            (2, 2),
            (count, selected),
            (replies[selected - 1], 1),
        ]
        .into_iter()
        .enumerate()
        {
            let at = start + i * 2;
            let x = 66 + draw(508);
            let y = 308 - 28 * (rows - choice) + draw(25);
            writeln!(
                clicks,
                "{at} {player} +pointer_inside +pointer_x={x} +pointer_y={y} +pointer_click"
            )
            .unwrap();
            writeln!(clicks, "{} {player} -pointer_click", at + 1).unwrap();
        }
        game.write("keys.log", &clicks);
        let looped = game.run(0, start + 8, &[]);
        for (tick, row) in looped.iter().enumerate() {
            let reference = if tick <= start {
                &direct[tick]
            } else {
                match tick - start {
                    1 | 2 => &direct[enter + 1],
                    3 | 4 => &direct[start],
                    5 | 6 => &moved[enter + 1],
                    _ => &moved[end],
                }
            };
            assert_eq!(
                row.split('\t').nth(1),
                reference.split('\t').nth(1),
                "seed {seed} {row}"
            );
            assert!(
                row.split('\t').skip(7).eq(reference.split('\t').skip(7)),
                "seed {seed} {row}"
            );
        }
        let ticket = |row: &str| {
            let fields: Vec<_> = row.split('\t').collect();
            let fare = fields[9]
                .split_whitespace()
                .find(|field| field.starts_with("fare="))
                .unwrap();
            format!("{fare} hash={}", fields[1])
        };
        println!(
            "{} {} or {} {} seek {from}",
            stops[0],
            ticket(&direct[end]),
            stops[selected - 1],
            ticket(&moved[end])
        );
    }
    println!(
        "20/20 alternate routes and pointer loops, {checked} exact value hashes, 20/20 matches without tracing, 20/20 translations, 20/20 incomplete translations rejected, {recovered} matching seek frames"
    );
}

const STATION: &str = "\
dialogue 1
start 0 1 hall
node hall agent ask
choice port end route 1
choice lake end route 2
choice hill end route 3
dialogue.complete
";

#[test]
fn the_owner_must_release_keys_and_the_rest_of_the_world_keeps_going() {
    let game = Game::new("held");
    game.write(
        "station.dialogue",
        &STATION.replace("start 0 1", "start 3 2"),
    );
    game.write(
        "game.world",
        &WORLD.replace(
            "world.complete",
            "21.view 50\n21.position 0 0 4\n21.target 0 0 0\nworld.complete",
        ),
    );
    game.write(
        "ride.timeline",
        "timeline 1\nsubtitle 1 21 sign\ncut 7 21\ntimeline.complete\n",
    );
    game.write("ride.strings", "sign Final call\n");
    game.write(
        "keys.log",
        "\
0 1 +fire
0 2 +x=7 +ok
3 1 +ok
4 1 -ok +pointer_inside +pointer_x=320 +pointer_y=290 +pointer_click
5 1 -pointer_click
5 2 -ok
6 2 +down +ok
7 2 -down -ok
8 2 +pointer_inside +pointer_x=66 +pointer_y=332
9 2 +down
11 2 -down
12 2 +down
13 2 -down
14 2 +ok
17 2 -x -ok
18 2 +x=7 +ok
",
    );
    let rows = game.run(0, 22, &["--timeline", "ride.timeline"]);
    for (tick, row) in rows.iter().enumerate() {
        let fields: Vec<_> = row.split('\t').collect();
        let held = |action| fields[5].split_whitespace().any(|a| a == action);
        assert_eq!(held("1:fire"), tick > 0, "{row}");
        assert_eq!(held("1:pointer_click"), tick == 5, "{row}");
        for key in ["2:x=7", "2:ok"] {
            assert_eq!(held(key), (1..=3).contains(&tick) || tick >= 19, "{row}");
        }
        let title = matches!(tick, 1..=2 | 15..=20);
        assert_eq!(fields[3], if title { "Final call" } else { "" }, "{row}");
        let view = if tick < 7 {
            "20 0 0 6 0 0 0 40"
        } else {
            "21 0 0 4 0 0 0 50"
        };
        assert_eq!(fields[2], view, "{row}");
        match tick {
            0..=2 => check(row, "-", -1, 0, 0, -4.5),
            3..=8 => check(row, "hall", 1, 1, 0, -4.5),
            9 => check(row, "hall", 1, 3, 0, -4.5),
            10..=12 => check(row, "hall", 1, 1, 0, -4.5),
            13..=14 => check(row, "hall", 1, 2, 0, -4.5),
            _ => check(row, "-", 0, 0, 2, -4.5),
        }
    }
}

#[test]
fn a_click_needs_presence_and_a_point_in_the_exact_half_open_row() {
    let game = Game::new("edges");
    game.write("station.dialogue", STATION);
    // Stale coordinates after leaving the window, all inter-row gaps,
    // horizontal boundaries and the very first pixel below the last row.
    let mut keys =
        String::from("0 1 +pointer_x=66 +pointer_y=252 +pointer_click\n1 1 -pointer_click\n");
    let mut t = 2;
    for (x, y) in [
        (65, 252),
        (574, 332),
        (66, 251),
        (320, 277),
        (320, 278),
        (320, 279),
        (320, 305),
        (320, 306),
        (320, 307),
        (573, 333),
    ] {
        writeln!(
            keys,
            "{t} 1 +pointer_inside +pointer_x={x} +pointer_y={y} +pointer_click"
        )
        .unwrap();
        writeln!(keys, "{} 1 -pointer_click", t + 1).unwrap();
        t += 2;
    }
    game.write("keys.log", &keys);
    for row in game.run(0, t, &[]) {
        check(&row, "hall", 1, 1, 0, -4.5);
    }
    // A hit on any of the twelve corners must choose the right row.
    for (route, top) in [(1, 252), (2, 280), (3, 308)] {
        for x in [66, 573] {
            for y in [top, top + 24] {
                game.write("keys.log", &format!("0 1 +pointer_inside +pointer_x={x} +pointer_y={y} +pointer_click\n1 1 -pointer_click\n"));
                let rows = game.run(0, 2, &[]);
                check(&rows[0], "hall", 1, 1, 0, -4.5);
                for row in &rows[1..] {
                    check(row, "-", 0, 0, route, -4.5);
                }
            }
        }
    }
}

#[test]
fn refuse_an_unplayable_graph_before_the_first_choice() {
    let game = Game::new("validation");
    game.write("station.dialogue", STATION);
    check(&game.run(0, 0, &[])[0], "hall", 1, 1, 0, -4.5);
    for (old, bad) in [
        ("dialogue 1", "dialogue 2"),
        ("dialogue.complete", ""),
        ("dialogue.complete", "dialogue.complete\nchoice port end"),
        ("start 0 1", "start 0 0"),
        ("start 0 1", "start -1 1"),
        ("start 0 1 hall", "start 0 1 missing"),
        ("node hall", "choice lake end\nnode hall"),
        (
            "node hall",
            "node hall agent ask\nchoice buy end\nnode hall",
        ),
        ("node hall", "node hall agent offer\nnode port"),
        ("hall", "3bad"),
        ("hall", "end"),
        ("port end", "port missing"),
        ("route 1", "route"),
        ("route 1", "route 1 route 2"),
        ("route 1", "route 1 missing 0"),
        ("route 1", "route NaN"),
        ("route 1", "route 1e500"),
        ("route 1", "dialogue_node 2"),
        ("dialogue.complete", "choice buy end\ndialogue.complete"),
        (
            "dialogue.complete",
            "node hidden agent ask\nchoice buy end\ndialogue.complete",
        ),
        (
            "hill end route 3",
            "hill a\nnode a agent ask\nchoice buy b\nnode b agent ask\nchoice back a",
        ),
    ] {
        game.write("station.dialogue", &STATION.replace(old, bad));
        game.reject(&format!("{old:?} -> {bad:?}"), &[]);
    }
    game.write("station.dialogue", STATION);
    for name in ["dialogue_node", "dialogue_focus"] {
        game.write(
            "game.world",
            &WORLD.replace("world.complete", &format!("value.{name} 4\nworld.complete")),
        );
        game.reject(name, &[]);
    }
    game.write("game.world", WORLD);
    game.write("keys.log", "0 1 +_dialogue_ok\n");
    game.reject("reserved input prefix", &[]);
}

#[test]
fn validate_an_override_in_full_and_count_letters_instead_of_bytes() {
    let game = Game::new("translation");
    game.write("station.dialogue", STATION);
    game.write("keys.log", "0 1 +ok\n");
    let strings = ["--strings", "cz.strings"];
    game.reject("missing override", &["--strings", "missing.strings"]);
    for (old, bad) in [
        ("agent Průvodčí", ""),
        ("ask Kam jedete?", ""),
        ("hill Kopec", ""),
        ("hill Kopec", "hill Kopec\nhill Znovu"),
        ("hill Kopec", "hill Jezero"),
        ("hill Kopec", "hill"),
        ("hill Kopec", "hill Přejezd ✈"),
        ("hill Kopec", "hill Ko\tpec"),
        ("hill Kopec", "hill r\u{030c}eka"),
    ] {
        game.write("cz.strings", &CS.replace(old, bad));
        game.reject(&format!("{old:?} -> {bad:?}"), &strings);
    }
    for (original, c, max) in [
        ("Průvodčí", 'ů', 22),
        ("Kam jedete?", 'Č', 80),
        ("Kopec", 'ř', 38),
    ] {
        let value = c.to_string();
        game.write("cz.strings", &CS.replace(original, &value.repeat(max)));
        check(&game.run(0, 1, &strings)[1], "-", 0, 0, 1, -4.5);
        game.write("cz.strings", &CS.replace(original, &value.repeat(max + 1)));
        game.reject(original, &strings);
    }
}
