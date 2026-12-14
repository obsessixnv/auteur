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
        Self::at(mode, world, &std::env::current_dir().unwrap())
    }

    fn at(mode: &str, world: &Path, dir: &Path) -> Self {
        Self::with_options(mode, world, dir, &[])
    }

    fn with_options(mode: &str, world: &Path, dir: &Path, options: &[&str]) -> Self {
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(dir)
            .arg(mode)
            .arg(world)
            .args(options)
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
    initialize(Process::start("mcp", world))
}

fn initialize(mut p: Process) -> Process {
    let hello = rpc(
        &mut p,
        1,
        "initialize",
        r#"{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"m4-test","version":"0"}}"#,
    );
    assert!(hello.contains(r#""name":"eng""#), "{hello}");
    assert!(hello.contains("`film` advance time"), "{hello}");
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
            "body", "film", "fork", "judge", "note", "notes", "queue", "review", "snapshot",
            "status", "step", "sync"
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

/// A test project inside Cargo's scratch directory. Test decisions must
/// never be confused with a director's real records.
fn project(name: &str) -> PathBuf {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR"))
        .join(format!("review-{name}-{}", std::process::id()));
    std::fs::create_dir_all(path.join(".git")).unwrap();
    let world = path.join("test.world");
    std::fs::copy(WORLD, &world).unwrap();
    std::fs::copy(
        Path::new(WORLD).with_extension("director"),
        world.with_extension("director"),
    )
    .unwrap();
    path
}

fn browser(url: &str, action: &str, review: &str) -> String {
    use std::{io::Read, net::TcpStream, time::Duration};
    let (host, path) = url
        .strip_prefix("http://")
        .unwrap()
        .split_once('/')
        .unwrap();
    assert!(host.starts_with("127.0.0.1:"), "{url}");
    let mut stream = TcpStream::connect(host).unwrap();
    stream
        .set_read_timeout(Some(Duration::from_secs(8)))
        .unwrap();
    let method = if action.is_empty() { "GET" } else { "POST" };
    write!(stream, "{method} /{path}{action} HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\nX-Eng-Review: {review}\r\nContent-Length: 0\r\n\r\n").unwrap();
    let mut response = String::new();
    stream.read_to_string(&mut response).unwrap();
    response
}

#[test]
fn live_and_mcp_review_the_opening_world_and_save_only_explicit_choices() {
    use std::fs;
    let mut ids = Vec::new();
    for (mode, choice, other, expected) in [
        ("live", "approve", "reject", "approved"),
        ("mcp", "reject", "approve", "rejected"),
    ] {
        let project = project(mode);
        let world = project.join("test.world");
        let mut p = Process::at(mode, Path::new("test.world"), &project);
        if mode == "mcp" {
            p = initialize(p);
        }
        let mut call = |id, name: &str, ticks: Option<u64>| {
            if mode == "mcp" {
                let arguments =
                    ticks.map_or_else(|| "{}".to_owned(), |t| format!(r#"{{"ticks":{t}}}"#));
                let (answer, is_error) = tool(&mut p, id, name, &arguments);
                assert_eq!(is_error, answer.starts_with("error"), "{answer}");
                answer
            } else {
                live(
                    &mut p,
                    &ticks.map_or_else(|| name.into(), |t| format!("{name} {t}")),
                )
            }
        };
        let mut before = call(2, "step", Some(3));
        assert!(before.starts_with("ok tick 3 hash"));
        fix(&world);
        // The baseline survives a sync. A pending edit can also be reviewed
        // while it has yet to reach the running world.
        if mode == "live" {
            before = call(3, "sync", None);
        }
        for (id, ticks) in [(4, 0), (5, 601)] {
            assert!(call(id, "review", Some(ticks)).starts_with("error"));
        }
        let reply = call(6, "review", Some(12));
        if reply.contains("this machine cannot draw") {
            println!("SKIPPED: this machine has no graphics adapter for review");
            return;
        }
        assert_eq!(before.lines().last(), reply.lines().last(), "{reply}");
        let field = |key| reply.lines().find_map(|s| s.strip_prefix(key)).unwrap();
        let id = field("review ");
        ids.push(id.to_owned());
        let url = field("director ");
        let page = fs::read_to_string(field("page ")).unwrap();
        assert_eq!(page.matches("data:image/png;base64,").count(), 26);
        assert!(page.contains("~ 22.anchor2 0 0.3 0 -> 0 0.03 0"));
        assert!(page.contains("FAIL contact_distance 30:"));
        assert!(!page.contains("https://"));
        assert!(browser(url, "", id).ends_with(&page));
        let record = project.join(format!("review/records/{id}.json"));
        assert!(!record.exists());
        assert!(browser(url, choice, "wrong-id").starts_with("HTTP/1.1 404"));
        assert!(!record.exists());

        // The page still refers to the same evidence after a later edit.
        fs::copy(WORLD, &world).unwrap();
        let saved = browser(url, choice, id);
        assert!(saved.starts_with("HTTP/1.1 201"), "{saved}");
        let original = fs::read_to_string(&record).unwrap();
        assert!(original.contains(&format!(r#""decision": "{expected}""#)));
        assert!(original.contains(id) && original.contains(FIX));
        assert!(original.contains(FAULT));
        assert!(original.contains("filmHash") && original.contains("FAIL contact_distance 30"));
        assert!(!original.contains("base64"));
        assert!(browser(url, other, id).starts_with("HTTP/1.1 409"));
        assert_eq!(original, fs::read_to_string(&record).unwrap());
        println!("{mode} {choice} {id} — 26 frames, unchanged tick and hash, decision saved once");

        let director = world.with_extension("director");
        fs::write(
            &director,
            fs::read_to_string(&director)
                .unwrap()
                .replace("0.02", "0.5"),
        )
        .unwrap();
        assert!(call(7, "review", Some(12)).contains("refused review: director"));
        drop(p.stdin);
        assert!(p.child.wait().unwrap().success());
        assert!(record.is_file());
    }
    assert_eq!(
        ids[0], ids[1],
        "the same films and evidence give the same ID"
    );
}

#[test]
fn the_director_can_decide_after_the_film_process_exits() {
    use std::fs;
    let project = project("offline");
    let fixed = project.join("fixed.world");
    fs::copy(project.join("test.world"), &fixed).unwrap();
    fs::copy(
        project.join("test.director"),
        fixed.with_extension("director"),
    )
    .unwrap();
    fix(&fixed);
    let eng = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&project)
            .args(args)
            .output()
            .unwrap()
    };
    let film = eng(&[
        "review",
        "test.world",
        "fixed.world",
        "--ticks",
        "6",
        "--out",
        "film.html",
    ]);
    let err = String::from_utf8_lossy(&film.stderr);
    if err.contains("this machine cannot draw") {
        println!("SKIPPED: this machine has no graphics adapter for review");
        return;
    }
    assert!(film.status.success(), "{err}");
    let out = String::from_utf8(film.stdout).unwrap();
    let id = out.trim().strip_prefix("review ").unwrap();
    let metadata = project.join(format!("target/reviews/{id}.json"));
    let record = project.join(format!("review/records/{id}.json"));
    let original = fs::read_to_string(&metadata).unwrap();
    fs::write(&metadata, original.replace(FIX, FAULT)).unwrap();
    let refused = eng(&["decide", id, "approve"]);
    assert!(!refused.status.success());
    assert!(String::from_utf8_lossy(&refused.stderr).contains("has changed"));
    fs::write(&metadata, original).unwrap();
    assert!(!eng(&["decide", "../test", "approve"]).status.success());
    assert!(!record.exists());
    assert!(eng(&["decide", id, "reject"]).status.success());
    assert!(
        fs::read_to_string(&record)
            .unwrap()
            .contains("\"decision\": \"rejected\"")
    );
    assert!(!eng(&["decide", id, "approve"]).status.success());
}

#[test]
fn sounds_are_listed_by_input_tick_over_cli_live_and_mcp() {
    let dir = Path::new("../../scenes/sound");
    let world = Path::new("game.world");
    let args = ["--rules", "rules"];
    let mut shell = Process::with_options("live", world, dir, &args);
    let mut server = initialize(Process::with_options("mcp", world, dir, &args));
    let mut listed = Vec::new();
    for (i, (command, ticks)) in [
        ("step", 15),
        ("step", 1),
        ("judge", 30),
        ("step", 44),
        ("step", 30),
    ]
    .iter()
    .enumerate()
    {
        let text = live(&mut shell, &format!("{command} {ticks}"));
        let (response, err) = tool(
            &mut server,
            i as u32 + 2,
            command,
            &format!(r#"{{"ticks":{ticks}}}"#),
        );
        assert!(!err, "{response}");
        assert_eq!(text, response);
        listed.extend(
            text.lines()
                .filter(|l| l.starts_with("sound "))
                .map(str::to_string),
        );
    }
    assert_eq!(
        listed,
        [
            "sound 15 low",
            "sound 45 high",
            "sound 75 low",
            "sound 75 high"
        ]
    );
    let status = live(&mut shell, "status");
    assert!(status.contains("value plays 4"), "{status}");
    let out = Path::new(env!("CARGO_TARGET_TMPDIR")).join("sound.hash");
    let result = Command::new(env!("CARGO_BIN_EXE_eng"))
        .current_dir(dir)
        .args([
            "run",
            "game.world",
            "--rules",
            "rules",
            "--ticks",
            "120",
            "--hashes",
        ])
        .arg(&out)
        .output()
        .unwrap();
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    assert_eq!(
        String::from_utf8(result.stdout)
            .unwrap()
            .lines()
            .collect::<Vec<_>>(),
        listed
    );
    let hashes = std::fs::read_to_string(out).unwrap();
    assert!(
        status.ends_with(
            hashes
                .lines()
                .last()
                .unwrap()
                .split(' ')
                .next_back()
                .unwrap()
        )
    );
    println!("CLI, live, MCP: {listed:?}, {status}");
    drop(shell.stdin);
    drop(server.stdin);
    assert!(shell.child.wait().unwrap().success());
    assert!(server.child.wait().unwrap().success());
}

const REACH_OPTIONS: &str = include_str!("../../../review/reach-options.json");

fn reach_project(name: &str) -> PathBuf {
    let dir = project(name);
    for ext in ["world", "director"] {
        std::fs::copy(
            format!("../../scenes/m4_reach.{ext}"),
            dir.join(format!("test.{ext}")),
        )
        .unwrap();
    }
    dir
}

#[test]
fn the_agent_files_both_reach_fixes_and_does_neither() {
    use std::fs;
    let project = reach_project("queue");
    let world = project.join("test.world");
    let files = || {
        (
            fs::read(&world).unwrap(),
            fs::read(world.with_extension("director")).unwrap(),
        )
    };
    let saved = files();
    let mut mcp = initialize(Process::at("mcp", Path::new("test.world"), &project));
    let before = tool(&mut mcp, 2, "judge", r#"{"ticks":300}"#).0;
    assert!(before.contains("FAIL joint_limits 20:"));
    let proposal = REACH_OPTIONS.replace('\n', " ");
    let args = format!(r#"{{"proposal":{proposal}}}"#);
    let (result, error) = tool(&mut mcp, 3, "queue", &args);
    assert!(!error, "{result}");
    assert!(result.contains("2 passing options, no edits applied"));
    let field = |key| result.lines().find_map(|s| s.strip_prefix(key)).unwrap();
    let id = field("queue ");
    let file = project.join(format!("review/queue/{id}.json"));
    assert_eq!(
        fs::canonicalize(field("file ")).unwrap(),
        fs::canonicalize(&file).unwrap()
    );
    let json = fs::read_to_string(&file).unwrap();
    assert!(json.contains("~ 5.position 0.3 1.5 0.6 -> 0.3 1.72 0.6"));
    assert!(json.contains("~ 20.limits -2 0.1 -> -2 0.5"));
    assert_eq!(json.matches(r#""worstTick":"#).count(), 18);
    // The JSON powers the review page. A well-formed file with a
    // sample count in place of the worst tick silently sends a director
    // to the wrong picture. Compare every entry with the corresponding
    // Watch verdict printed over MCP, in baseline and option order.
    let reported: Vec<u64> = result
        .lines()
        .filter(|line| line.starts_with("pass ") || line.starts_with("FAIL "))
        .map(|line| {
            let (_, rest) = line.split_once(" at tick ").expect("measured verdict");
            rest.split_once(',').unwrap().0.parse().unwrap()
        })
        .collect();
    let recorded: Vec<u64> = json
        .lines()
        .filter_map(|line| line.trim().strip_prefix(r#""worstTick":"#))
        .map(|value| value.trim().trim_end_matches(',').parse().unwrap())
        .collect();
    assert_eq!(reported.len(), 18);
    assert!(reported.iter().all(|n| (301..=600).contains(n)));
    assert!(reported.iter().any(|n| *n > 301));
    assert_eq!(
        recorded, reported,
        "the queue and the printed verdicts disagree"
    );
    for option in result.split("\noption ").skip(1) {
        assert_eq!(option.lines().filter(|l| l.starts_with("pass ")).count(), 6);
        assert!(!option.contains("FAIL"));
    }
    assert_eq!(before.lines().last(), result.lines().last());
    let status = tool(&mut mcp, 4, "status", "{}").0;
    assert_eq!(status.lines().last(), before.lines().last());
    assert_eq!(files(), saved);
    // Compare the undo-free path across separate processes.
    drop(mcp.stdin);
    assert!(mcp.child.wait().unwrap().success());
    let mut p = Process::at("live", Path::new("test.world"), &project);
    assert_eq!(live(&mut p, "judge 300"), before);
    assert_eq!(live(&mut p, &format!("queue {proposal}")), result);
    assert_eq!(
        fs::read_dir(project.join("review/queue")).unwrap().count(),
        1
    );
    let choice = project.join(format!("review/choices/{id}.json"));
    assert!(!choice.exists());
    let reply = live(&mut p, "review 4");
    if reply.contains("this machine cannot draw") {
        // The queue and the offline director path work without a GPU.
        let output = Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&project)
            .args(["choose", id, "2"])
            .output()
            .unwrap();
        assert!(output.status.success());
        println!("No adapter for review. Verified the offline queue record.");
    } else {
        let field = |key| reply.lines().find_map(|s| s.strip_prefix(key)).unwrap();
        let review = field("review ");
        let url = field("director ");
        let page = browser(url, "", review);
        assert!(page.contains(id) && page.contains("Raise the handle 22 cm"));
        assert!(page.contains("Let the shoulder bend to 0.5 rad") && page.contains("0.0052 m"));
        let decide = |n| browser(url, &format!("choose/{id}/{n}"), review);
        assert!(decide(0).starts_with("HTTP/1.1 409"));
        assert!(decide(3).starts_with("HTTP/1.1 409"));
        assert!(browser(url, "choose/../../../1", review).starts_with("HTTP/1.1 409"));
        assert!(browser(url, &format!("choose/{id}/1"), "wrong").starts_with("HTTP/1.1 404"));
        assert!(!choice.exists());
        fs::write(&file, json.replace("22 cm", "99 cm")).unwrap();
        assert!(decide(2).starts_with("HTTP/1.1 409"));
        assert!(!choice.exists());
        fs::write(&file, &json).unwrap();
        assert!(decide(2).starts_with("HTTP/1.1 201"));
        assert!(decide(1).starts_with("HTTP/1.1 409"));
        let another = live(&mut p, "review 4");
        let page = another
            .lines()
            .find_map(|s| s.strip_prefix("page "))
            .unwrap();
        assert!(fs::read_to_string(page).unwrap().contains(r#""choice":2"#));
    }
    let record = fs::read_to_string(&choice).unwrap();
    assert!(record.contains(r#""option": 2"#) && record.contains("~ 20.limits"));
    assert!(record.contains(id) && !record.contains("~ 5.position"));
    assert!(!project.join("review/records").exists());
    assert_eq!(fs::read_to_string(&file).unwrap(), json);
    assert_eq!(files(), saved);
    assert!(live(&mut p, "judge 300").contains("FAIL joint_limits 20:"));
    println!(
        "MCP and live filed the same {id}, 6/6 twice, original world unchanged, test choice recorded once"
    );
}

#[test]
fn an_invalid_set_of_options_cannot_leave_a_partial_queue() {
    use std::fs;
    let dir = reach_project("bad-queue");
    let mut p = Process::at("live", Path::new("test.world"), &dir);
    let before = live(&mut p, "judge 300");
    let proposal = REACH_OPTIONS.replace('\n', " ");
    let unfiled = || assert!(!dir.join("review/queue").exists());
    for (bad, reason) in [
        (proposal.replace("300", "10"), "failed or removed"),
        (proposal.replace("-2 0.5", "-2 0.11"), "failed or removed"),
        (proposal.replace("20.limits", "30.tolerance"), "director"),
        (proposal.replace("20.limits", "30.drive"), "director"),
        (
            proposal.replace("-2 0.5", "-2 0.5\\n30.tolerance 1"),
            "one line",
        ),
        (
            proposal
                .replace("20.limits", "5.position")
                .replace("-2 0.5", "0.3 1.72 0.6"),
            "different change",
        ),
        (proposal.replace("20.limits", "invalid.key"), "stable ID"),
        (
            proposal.replace("20.limits", "world.complete"),
            "invalid world key",
        ),
        (proposal.replace("300", "0"), "1 to 600"),
        (proposal.replace("300", "601"), "1 to 600"),
    ] {
        let result = live(&mut p, &format!("queue {bad}"));
        let last = result.lines().last().unwrap();
        assert!(
            last.starts_with("error") && last.contains(reason),
            "{reason} {last}"
        );
        assert_eq!(live(&mut p, "status").lines().last(), before.lines().last());
        unfiled();
    }
    let director = dir.join("test.director");
    fs::write(
        &director,
        format!("{}\n40.fixed 5\n", fs::read_to_string(&director).unwrap()),
    )
    .unwrap();
    assert!(live(&mut p, &format!("queue {proposal}")).contains("refused queue: director"));
    let mut fresh = Process::at("live", Path::new("test.world"), &dir);
    assert!(live(&mut fresh, &format!("queue {proposal}")).contains("fixed by 40"));
    unfiled();
}

#[test]
fn status_follows_runtime_adds_and_removals_in_live_and_mcp() {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join("live-counts");
    std::fs::create_dir_all(dir.join("rules")).unwrap();
    std::fs::write(dir.join("game.world"),
        "1.body static\n1.shape box 1 1 1\n1.position 0 0 0\n2.body static\n2.shape ball 0.1\n2.position 0 4 0\nworld.complete\n").unwrap();
    std::fs::write(
        dir.join("rules").join("swap.ts"),
        r#"
rule("swap", w => {
  if (w.tick === 0) {
    w.remove(2);
    w.body(1)!.place(1,2,3);
    w.body(1)!.turn(0,0,1,0);
    w.report("lost",2);
  } else if (w.tick === 1) {
    for (const id of [3,4]) {
      w.add({id, moves:false,shape:{kind:"ball",radius:0.1},position:{x:id,y:0,z:0}});
    }
    w.report("playing");
  } else {
    w.report("lost",0);
    w.report("won",4);
  }
  w.button("hint","ONE TOO LONG",{x:8,y:4,width:140,height:26});
  w.button("fits","ONE TOO LONG",{x:8,y:40,width:152,height:26});
});"#,
    )
    .unwrap();
    let start =
        |mode| Process::with_options(mode, Path::new("game.world"), &dir, &["--rules", "rules"]);
    let mut pipe = start("live");
    let mut mcp = initialize(start("mcp"));
    for (i, (cmd, args, expected)) in [
        ("status", "{}", "bodies 2 joints 0 intents 0"),
        ("step 1", r#"{"ticks":1}"#, "outcome lost 2"),
        (
            "body 1",
            r#"{"id":1}"#,
            "position [1.0, 2.0, 3.0]\nrotation [0.0, 0.0, 1.0, 0.0]",
        ),
        ("status", "{}", "bodies 1 joints 0 intents 0"),
        ("step 1", r#"{"ticks":1}"#, "outcome playing 0"),
        ("status", "{}", "bodies 3 joints 0 intents 0"),
        ("step 1", r#"{"ticks":1}"#, "outcome won 4"),
        ("status", "{}", "outcome won 4"),
    ]
    .into_iter()
    .enumerate()
    {
        let reply = live(&mut pipe, cmd);
        let (tool_reply, error) = tool(
            &mut mcp,
            i as u32 + 2,
            cmd.split_whitespace().next().unwrap(),
            args,
        );
        assert!(!error, "{tool_reply}");
        assert_eq!(reply, tool_reply);
        assert!(
            reply.contains(expected),
            "{cmd} needs {expected}, got {reply}"
        );
        if cmd == "status" {
            let count = reply
                .lines()
                .filter(|s| s.starts_with("bodies "))
                .collect::<Vec<_>>();
            let live_bodies = match i {
                0 => 2,
                3 => 1,
                _ => 3,
            };
            assert_eq!(count, [format!("bodies {live_bodies} joints 0 intents 0")]);
            let loaded = reply
                .lines()
                .filter(|s| s.starts_with("loaded bodies "))
                .collect::<Vec<_>>();
            if i == 0 {
                assert!(loaded.is_empty());
            } else {
                assert_eq!(loaded, ["loaded bodies 2 joints 0"]);
            }
        }
        if cmd == "status" && i > 0 {
            assert!(reply.contains("clipped hint length 12 fits 11"), "{reply}");
            assert_eq!(reply.matches("clipped ").count(), 1, "{reply}");
        }
    }
    drop(pipe.stdin);
    drop(mcp.stdin);
    assert!(pipe.child.wait().unwrap().success());
    assert!(mcp.child.wait().unwrap().success());
}

#[test]
fn the_contact_mode_stays_fixed_even_when_its_line_is_removed() {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join("m4_contacts.world");
    let text = "world.contacts fresh\n1.body dynamic\n1.shape box 1 1 1\nworld.complete\n";
    std::fs::write(&path, text).unwrap();
    std::fs::write(path.with_extension("director"), "7.fixed world.contacts\n").unwrap();
    let mut p = mcp_start(&path);
    let (before, error) = tool(&mut p, 2, "step", r#"{"ticks":2}"#);
    assert!(!error, "{before}");
    for (n, replacement) in [(3, ""), (4, "world.contacts cached\n")] {
        std::fs::write(&path, text.replace("world.contacts fresh\n", replacement)).unwrap();
        let (response, error) = tool(&mut p, n, "step", r#"{"ticks":60}"#);
        assert!(
            error && response.contains("world.contacts") && response.contains("(fixed by 7)"),
            "{response}"
        );
    }
    std::fs::write(&path, text).unwrap();
    let (after, error) = tool(&mut p, 5, "step", r#"{"ticks":0}"#);
    assert!(
        !error && after.lines().last() == before.lines().last(),
        "{before} -> {after}"
    );
}
