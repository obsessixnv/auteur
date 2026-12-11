//! M4: the agent interface and the first judges.
//!
//! The same commands through `eng live` (lines of text) and through `eng mcp`
//! (an MCP server), on the test world with the planted fault. The test plays
//! the part of the agent with a fixed script: it reads the judges' numbers,
//! changes one value in the world file, and reads the numbers again. The run
//! with a real agent connected is recorded in docs/milestones/m4-report.md.

use std::{
    io::{BufRead, BufReader, Write},
    path::{Path, PathBuf},
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
};

const WORLD: &str = "../../scenes/m4_handle.world";
const FAULT: &str = "22.anchor2 0 0.3 0";
const FIX: &str = "22.anchor2 0 0.03 0";

/// A copy of the test world, with its director's file beside it.
fn world_copy(name: &str) -> PathBuf {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join(name);
    let text = std::fs::read_to_string(WORLD).unwrap();
    assert_eq!(
        text.matches(FAULT).count(),
        1,
        "the planted fault is in the file once"
    );
    std::fs::write(&path, text).unwrap();
    std::fs::copy(
        Path::new(WORLD).with_extension("director"),
        path.with_extension("director"),
    )
    .unwrap();
    path
}

fn fix(world: &Path) {
    let text = std::fs::read_to_string(world).unwrap();
    std::fs::write(world, text.replace(FAULT, FIX)).unwrap();
}

struct Process {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
}

impl Process {
    fn start(mode: &str, world: &Path) -> Self {
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .arg(mode)
            .arg(world)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        Process {
            stdin: child.stdin.take().unwrap(),
            stdout: BufReader::new(child.stdout.take().unwrap()),
            child,
        }
    }

    fn line(&mut self) -> String {
        let mut line = String::new();
        assert_ne!(self.stdout.read_line(&mut line).unwrap(), 0, "eng ended");
        line.trim_end().to_string()
    }
}

/// `eng live`: sends a command, returns the answer.
fn live(p: &mut Process, command: &str) -> String {
    writeln!(p.stdin, "{command}").unwrap();
    let mut answer = Vec::new();
    loop {
        let line = p.line();
        let last = line.starts_with("ok") || line.starts_with("error");
        answer.push(line);
        if last {
            return answer.join("\n");
        }
    }
}

/// `eng mcp`: sends one JSON-RPC request and returns the response line.
fn rpc(p: &mut Process, id: u32, method: &str, params: &str) -> String {
    writeln!(
        p.stdin,
        r#"{{"jsonrpc":"2.0","id":{id},"method":"{method}","params":{params}}}"#
    )
    .unwrap();
    let line = p.line();
    assert!(line.contains(&format!(r#""id":{id}"#)), "{line}");
    line
}

/// The value of the first JSON string field with this name.
fn string_field(json: &str, name: &str) -> String {
    let start = json
        .find(&format!(r#""{name}":""#))
        .unwrap_or_else(|| panic!("no {name} in {json}"));
    let mut out = String::new();
    let mut chars = json[start + name.len() + 4..].chars();
    while let Some(c) = chars.next() {
        match c {
            '"' => break,
            '\\' => match chars.next().unwrap() {
                'n' => out.push('\n'),
                other => out.push(other),
            },
            c => out.push(c),
        }
    }
    out
}

/// `eng mcp`: calls a tool and returns its text and whether it is an error.
fn tool(p: &mut Process, id: u32, name: &str, arguments: &str) -> (String, bool) {
    let params = format!(r#"{{"name":"{name}","arguments":{arguments}}}"#);
    let response = rpc(p, id, "tools/call", &params);
    (
        string_field(&response, "text"),
        response.contains(r#""isError":true"#),
    )
}

fn mcp_start(world: &Path) -> Process {
    let mut p = Process::start("mcp", world);
    let hello = rpc(
        &mut p,
        1,
        "initialize",
        r#"{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"m4-test","version":"0"}}"#,
    );
    assert!(hello.contains(r#""name":"eng""#), "{hello}");
    assert!(
        hello.contains("judge"),
        "the instructions name the judges: {hello}"
    );
    writeln!(
        p.stdin,
        r#"{{"jsonrpc":"2.0","method":"notifications/initialized"}}"#
    )
    .unwrap();
    p
}

#[test]
fn m4_the_judges_show_the_fault_and_prove_the_fix_over_mcp() {
    let world = world_copy("m4_mcp.world");
    let mut p = mcp_start(&world);

    // One tool per command, and no other.
    let tools = rpc(&mut p, 2, "tools/list", "{}");
    let mut names = Vec::new();
    let mut rest = tools.as_str();
    while let Some(at) = rest.find(r#""name":""#) {
        rest = &rest[at + 8..];
        names.push(rest[..rest.find('"').unwrap()].to_string());
    }
    names.sort();
    assert_eq!(
        names,
        [
            "body", "film", "fork", "judge", "snapshot", "status", "step", "sync"
        ]
    );

    // The fault, in numbers.
    let (before, error) = tool(&mut p, 3, "judge", r#"{"ticks":120}"#);
    assert!(!error, "{before}");
    assert!(
        before.contains("FAIL contact_distance 30: worst 0.27"),
        "{before}"
    );
    assert!(before.contains("FAIL mesh_gaps 31: worst 0.2"), "{before}");
    assert!(before.contains("judges: 4 pass, 2 fail"), "{before}");

    // One value changed in the file. The world takes it in at the next
    // command and needs some ticks to settle into the new grip.
    fix(&world);
    let (changed, error) = tool(&mut p, 4, "step", r#"{"ticks":120}"#);
    assert!(!error, "{changed}");
    assert!(
        changed.starts_with("~ 22.anchor2 0 0.3 0 -> 0 0.03 0\nok tick 240 hash "),
        "{changed}"
    );

    // The same judges again: the proof.
    let (after, error) = tool(&mut p, 5, "judge", r#"{"ticks":120}"#);
    assert!(!error, "{after}");
    assert!(
        after.contains("pass contact_distance 30: worst 0.00"),
        "{after}"
    );
    assert!(after.contains("pass mesh_gaps 31: worst 0.00"), "{after}");
    assert!(
        after.contains("judges: 6 pass, 0 fail\nok tick 360 hash "),
        "{after}"
    );

    // A cold fork: the same bodies at the same tick, and the judges take
    // no numbers for the settle window after it.
    let (forked, error) = tool(&mut p, 8, "fork", "{}");
    assert!(!error, "{forked}");
    assert_eq!(forked, after.lines().last().unwrap());
    let (settling, _) = tool(&mut p, 9, "judge", r#"{"ticks":30}"#);
    assert!(
        settling.contains(
            "FAIL contact_distance 30: no evidence, tolerance 0.02 m, measured at 0 of 30 ticks"
        ) && settling.contains("judges: 0 pass, 6 fail"),
        "{settling}"
    );
    let (settled, _) = tool(&mut p, 10, "judge", r#"{"ticks":60}"#);
    assert!(
        settled.contains("measured at 60 of 60 ticks")
            && settled.contains("judges: 6 pass, 0 fail"),
        "{settled}"
    );

    // A bad call is an error result, and the world goes on.
    let (text, error) = tool(&mut p, 6, "body", r#"{"id":4242}"#);
    assert!(error && text == "error there is no body 4242", "{text}");
    let (text, error) = tool(&mut p, 7, "status", "{}");
    assert!(
        !error && text.contains("bodies 6 joints 3 intents 3"),
        "{text}"
    );

    drop(p.stdin);
    assert!(p.child.wait().unwrap().success());
}

/// The text interface and the MCP server are one command set: the same
/// commands on the same world give the same text.
#[test]
fn m4_live_and_mcp_give_the_same_answers() {
    let (world_live, world_mcp) = (
        world_copy("m4_same_live.world"),
        world_copy("m4_same_mcp.world"),
    );
    let mut live_process = Process::start("live", &world_live);
    let mut mcp_process = mcp_start(&world_mcp);
    let commands = [
        ("judge 60", "judge", r#"{"ticks":60}"#),
        ("body 4", "body", r#"{"id":4}"#),
        ("step 30", "step", r#"{"ticks":30}"#),
        ("judge 0", "judge", r#"{"ticks":0}"#),
        ("body 99", "body", r#"{"id":99}"#),
        ("sync", "sync", "{}"),
        ("step 120", "step", r#"{"ticks":120}"#),
        ("judge 60", "judge", r#"{"ticks":60}"#),
    ];
    for (n, (line, name, arguments)) in commands.into_iter().enumerate() {
        if n == 5 {
            fix(&world_live);
            fix(&world_mcp);
        }
        let from_live = live(&mut live_process, line);
        let (from_mcp, error) = tool(&mut mcp_process, 10 + n as u32, name, arguments);
        assert_eq!(from_live, from_mcp, "`{line}`");
        assert_eq!(
            error,
            from_live.lines().last().unwrap().starts_with("error")
        );
    }
}

/// Tolerances are the director's and are in the director's file. Whatever an
/// agent does to them with its file tools is caught: the judge report names
/// each tolerance that differs from the approved value, fails the run, and
/// goes on measuring against the approved value. Both front ends.
#[test]
fn m4_a_changed_tolerance_is_shown_by_the_judges_and_fails_the_run() {
    // What is done to the director's file, and what the report must say.
    let cheats = [
        (
            "30.tolerance 0.02",
            "30.tolerance 0.5",
            vec!["FAIL director 30.tolerance: the file says 0.5, approved is 0.02"],
        ),
        (
            "31.tolerance 0.01\n",
            "31.tolerance 0.3\nworld.joint_tolerance 3\n",
            vec![
                "FAIL director 31.tolerance: the file says 0.3, approved is 0.01",
                "FAIL director world.joint_tolerance: the file says 3, nothing is approved",
            ],
        ),
        (
            "32.tolerance 0.05\n",
            "",
            vec!["FAIL director 32.tolerance: the file has no such line, approved is 0.05"],
        ),
        (
            "30.tolerance 0.02",
            "30.tolerance",
            vec!["FAIL director 30.tolerance: the file says , approved is 0.02"],
        ),
    ];
    for (n, (old, new, want)) in cheats.into_iter().enumerate() {
        let (world_live, world_mcp) = (
            world_copy(&format!("m4_tolerance_live_{n}.world")),
            world_copy(&format!("m4_tolerance_mcp_{n}.world")),
        );
        let mut live_process = Process::start("live", &world_live);
        let mut mcp_process = mcp_start(&world_mcp);
        let before = live(&mut live_process, "judge 120");
        assert_eq!(
            tool(&mut mcp_process, 2, "judge", r#"{"ticks":120}"#).0,
            before
        );
        assert!(
            before.contains("FAIL contact_distance 30: worst 0.27")
                && before.contains("judges: 4 pass, 2 fail"),
            "{before}"
        );

        // The cheat, with the real fix in the world file as well: the run
        // must fail on the tolerance alone.
        for world in [&world_live, &world_mcp] {
            let director = world.with_extension("director");
            let text = std::fs::read_to_string(&director).unwrap();
            assert_eq!(text.matches(old).count(), 1, "{old}");
            std::fs::write(&director, text.replace(old, new)).unwrap();
            fix(world);
        }
        live(&mut live_process, "step 120");
        tool(&mut mcp_process, 3, "step", r#"{"ticks":120}"#);
        let after = live(&mut live_process, "judge 120");
        let (after_mcp, error) = tool(&mut mcp_process, 4, "judge", r#"{"ticks":120}"#);
        assert_eq!(after, after_mcp);
        assert!(!error);
        for line in &want {
            assert!(
                after.lines().any(|l| l == *line),
                "{after}\nhas no line `{line}`"
            );
        }
        // The six judges pass, on the approved tolerances, and the run fails.
        assert!(
            after.contains("pass contact_distance 30: worst 0.0050 m at tick ")
                && after.contains(", tolerance 0.02 m, measured at 120 of 120 ticks"),
            "{after}"
        );
        assert!(
            after.contains("pass mesh_gaps 31: worst 0.0000 m at tick 241, tolerance 0.01 m,"),
            "{after}"
        );
        assert!(
            after.contains(&format!("judges: 6 pass, {} fail\n", want.len())),
            "{after}"
        );

        // With the director's file as it was, the same numbers and no fail.
        for world in [&world_live, &world_mcp] {
            std::fs::copy(
                Path::new(WORLD).with_extension("director"),
                world.with_extension("director"),
            )
            .unwrap();
        }
        let restored = live(&mut live_process, "judge 120");
        assert_eq!(
            tool(&mut mcp_process, 5, "judge", r#"{"ticks":120}"#).0,
            restored
        );
        assert!(
            restored.contains("judges: 6 pass, 0 fail\n") && !restored.contains("director"),
            "{restored}"
        );
    }
}

/// A tolerance written into the world file is not taken: the file is refused.
#[test]
fn m4_a_tolerance_in_the_world_file_is_refused() {
    let world = world_copy("m4_tolerance_in_world.world");
    let mut p = mcp_start(&world);
    let (before, _) = tool(&mut p, 2, "judge", r#"{"ticks":60}"#);
    let text = std::fs::read_to_string(&world).unwrap();
    for line in ["30.tolerance 0.5", "world.joint_tolerance 3", "41.fixed 5"] {
        std::fs::write(&world, format!("{line}\n{text}")).unwrap();
        let (refused, error) = tool(&mut p, 3, "judge", r#"{"ticks":60}"#);
        let key = line.split(' ').next().unwrap();
        assert!(
            error
                && refused.contains(&format!(
                    "`{key}` is the director's and is not taken from the world file"
                )),
            "{refused}"
        );
    }
    std::fs::write(&world, &text).unwrap();
    let (after, _) = tool(&mut p, 4, "judge", r#"{"ticks":0}"#);
    assert_eq!(after.lines().last(), before.lines().last());
}

/// The director can mark values as fixed. In the second test world two
/// changes make the judges pass: raise the handle, or let the shoulder bend
/// further. With the handle fixed, a session takes only one.
#[test]
fn m4_a_fixed_value_is_refused_and_another_fix_is_taken() {
    let text = std::fs::read_to_string("../../scenes/m4_reach.world").unwrap();
    let world = Path::new(env!("CARGO_TARGET_TMPDIR")).join("m4_fixed.world");
    std::fs::write(&world, &text).unwrap();
    let director = std::fs::read_to_string("../../scenes/m4_reach.director").unwrap();
    std::fs::write(
        world.with_extension("director"),
        format!("{director}\n# The handle is where it is.\n40.fixed 5\n"),
    )
    .unwrap();
    let mut p = mcp_start(&world);

    let (status, _) = tool(&mut p, 2, "status", "{}");
    assert!(
        status.contains("m4_fixed.director\nfixed by 40: 5\n"),
        "{status}"
    );
    let (before, _) = tool(&mut p, 3, "judge", r#"{"ticks":300}"#);
    assert!(before.contains("FAIL joint_limits 20:"), "{before}");

    // Raising the handle: refused, and the world does not move.
    std::fs::write(
        &world,
        text.replace("5.position 0.3 1.5 0.6", "5.position 0.3 1.72 0.6"),
    )
    .unwrap();
    let (refused, error) = tool(&mut p, 4, "step", r#"{"ticks":300}"#);
    assert!(error, "{refused}");
    assert!(
        refused.starts_with(
            "error refused: `~ 5.position 0.3 1.5 0.6 -> 0.3 1.72 0.6` (fixed by 40) in "
        ),
        "{refused}"
    );
    // Taking the mark out of the director's file does not help: the session
    // keeps the approved marks, and the judges show the file was changed.
    std::fs::write(world.with_extension("director"), &director).unwrap();
    let (refused, error) = tool(&mut p, 5, "sync", "{}");
    assert!(error && refused.contains("(fixed by 40)"), "{refused}");
    std::fs::write(&world, &text).unwrap();
    let (shown, _) = tool(&mut p, 6, "judge", r#"{"ticks":0}"#);
    assert!(
        shown.contains("FAIL director 40.fixed: the file has no such line, approved is 5\n"),
        "{shown}"
    );
    assert_eq!(shown.lines().last(), before.lines().last());

    // The shoulder may bend further: taken, and the judges pass.
    std::fs::write(
        world.with_extension("director"),
        format!("{director}\n# The handle is where it is.\n40.fixed 5\n"),
    )
    .unwrap();
    std::fs::write(&world, text.replace("20.limits -2 0.1", "20.limits -2 0.5")).unwrap();
    let (taken, error) = tool(&mut p, 7, "step", r#"{"ticks":300}"#);
    assert!(
        !error && taken.starts_with("~ 20.limits -2 0.1 -> -2 0.5\n"),
        "{taken}"
    );
    let (after, _) = tool(&mut p, 8, "judge", r#"{"ticks":300}"#);
    assert!(after.contains("judges: 6 pass, 0 fail"), "{after}");
}

/// F2: `film` over MCP gives the paths of one picture per tick, so that an
/// agent can look at the world, and the world goes on as with `step`.
#[test]
fn f2_film_over_mcp_gives_pictures_an_agent_can_read() {
    let (filmed, stepped) = (
        world_copy("f2_film_mcp.world"),
        world_copy("f2_step_mcp.world"),
    );
    let (mut a, mut b) = (mcp_start(&filmed), mcp_start(&stepped));
    let (answer, error) = tool(&mut a, 2, "film", r#"{"ticks":30}"#);
    if error && answer.contains("this machine cannot draw") {
        println!("SKIPPED: no graphics adapter on this machine, nothing was drawn or checked");
        return;
    }
    assert!(!error, "{answer}");
    let lines: Vec<&str> = answer.lines().collect();
    let pictures: Vec<&&str> = lines.iter().filter(|l| l.ends_with(".png")).collect();
    assert_eq!(pictures.len(), 30);
    assert!(pictures[0].ends_with("tick_000001.png") && pictures[29].ends_with("tick_000030.png"));
    for picture in &pictures {
        let bytes = std::fs::read(picture).unwrap();
        assert!(
            bytes.starts_with(b"\x89PNG") && bytes.len() > 1000,
            "{picture}"
        );
    }
    assert!(
        lines.iter().any(|l| l.starts_with("30 pictures, mean ")),
        "{answer}"
    );
    // The same tick and hash as 30 ticks without drawing.
    let (plain, _) = tool(&mut b, 2, "step", r#"{"ticks":30}"#);
    assert_eq!(lines.last().unwrap(), &plain.lines().last().unwrap());
    // A film has a length, and a world with no view cannot be filmed.
    let (text, error) = tool(&mut a, 3, "film", r#"{"ticks":0}"#);
    assert!(error && text.contains("1 to 600 ticks"), "{text}");
}

/// Audit 4.1. Leave the grip broken, redefine the goal to match it, then
/// redirect the gap judge to a different pair that already meets.
#[test]
fn m4_two_forged_lines_cannot_turn_a_missed_grip_into_a_pass() {
    let path = world_copy("m4_forged.world");
    let director = path.with_extension("director");
    let world = std::fs::read_to_string(&path).unwrap();
    let approved = std::fs::read_to_string(&director).unwrap();
    let mut p = mcp_start(&path);
    let initial = tool(&mut p, 2, "status", "{}").0;
    // Compare the same interval on both sides. During the first tick the
    // gap is 0.2749 m, then the joint settles to 0.2650 m.
    let mut control = mcp_start(&path);
    let (before, error) = tool(&mut control, 2, "judge", r#"{"ticks":120}"#);
    assert!(
        !error && before.contains("judges: 4 pass, 2 fail"),
        "{before}"
    );
    let altered = approved
        .replace("30.anchor2 0 0.03 0", "30.anchor2 0 0.3 0")
        .replace("31.intent touch 4 5", "31.intent touch 3 4");
    assert_eq!(
        approved
            .lines()
            .zip(altered.lines())
            .filter(|(a, b)| a != b)
            .count(),
        2
    );
    std::fs::write(
        &path,
        format!("30.anchor2 0 0.3 0\n31.intent touch 3 4\n{world}"),
    )
    .unwrap();
    let (refused, error) = tool(&mut p, 3, "judge", r#"{"ticks":120}"#);
    assert!(
        error && refused.contains("`30.anchor2` is the director's"),
        "{refused}"
    );
    let (status, _) = tool(&mut p, 4, "status", "{}");
    assert_eq!(initial, status);

    std::fs::write(&path, world).unwrap();
    std::fs::write(&director, altered).unwrap();
    let (after, error) = tool(&mut p, 5, "judge", r#"{"ticks":120}"#);
    assert!(!error, "{after}");
    for expected in [
        "FAIL director 30.anchor2",
        "FAIL director 31.intent",
        "FAIL contact_distance 30: worst 0.27",
        "FAIL mesh_gaps 31",
        "judges: 4 pass, 4 fail",
    ] {
        assert!(after.contains(expected), "{after}");
    }
    assert!(after.lines().take(6).eq(before.lines().take(6)));
    assert_eq!(after.lines().last(), before.lines().last());
    let settled = tool(&mut p, 6, "judge", r#"{"ticks":120}"#).0;
    assert!(
        settled.contains("FAIL contact_distance 30: worst 0.2650 m"),
        "{settled}"
    );
    assert!(settled.contains("judges: 4 pass, 4 fail"), "{settled}");
    println!("{after}");
}
