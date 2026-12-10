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

fn world_copy(name: &str) -> PathBuf {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join(name);
    let text = std::fs::read_to_string(WORLD).unwrap();
    assert_eq!(
        text.matches(FAULT).count(),
        1,
        "the planted fault is in the file once"
    );
    std::fs::write(&path, text).unwrap();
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
        ["body", "judge", "snapshot", "status", "step", "sync"]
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

/// Tolerances are the director's. A session reads them when it starts and
/// refuses a file in which one is changed, added or removed, through both
/// front ends, whatever else the file changes.
#[test]
fn m4_a_changed_tolerance_is_refused_and_nothing_changes() {
    let cheats = [
        (
            "30.tolerance 0.02",
            "30.tolerance 0.5",
            "`~ 30.tolerance 0.02 -> 0.5`",
        ),
        (
            "31.tolerance 0.01\n",
            "31.tolerance 0.01\nworld.joint_tolerance 3\n",
            "`+ world.joint_tolerance 3`",
        ),
        // An intent taken out, and its tolerance with it.
        (
            "32.intent plant 6 1\n32.anchor1 0 -0.04 0\n32.tolerance 0.05\n",
            "",
            "`- 32.tolerance 0.05`",
        ),
        // With the real fix in the same file (see below): still refused,
        // as a whole.
        (
            "30.tolerance 0.02",
            "30.tolerance 0.021",
            "`~ 30.tolerance 0.02 -> 0.021`",
        ),
    ];
    for (n, (old, new, want)) in cheats.into_iter().enumerate() {
        let (world_live, world_mcp) = (
            world_copy(&format!("m4_tolerance_live_{n}.world")),
            world_copy(&format!("m4_tolerance_mcp_{n}.world")),
        );
        let mut live_process = Process::start("live", &world_live);
        let mut mcp_process = mcp_start(&world_mcp);
        let before = live(&mut live_process, "judge 60");
        assert_eq!(
            tool(&mut mcp_process, 2, "judge", r#"{"ticks":60}"#).0,
            before
        );
        assert!(before.contains("judges: 4 pass, 2 fail"), "{before}");

        let original = std::fs::read_to_string(&world_live).unwrap();
        assert_eq!(original.matches(old).count(), 1, "{old}");
        for world in [&world_live, &world_mcp] {
            let mut changed = original.replace(old, new);
            if n == 3 {
                changed = changed.replace(FAULT, FIX);
            }
            std::fs::write(world, changed).unwrap();
        }
        // Every command that reads the file refuses it, and the world is at
        // the same tick with the same hash.
        for (line, name, arguments) in [
            ("judge 60", "judge", r#"{"ticks":60}"#),
            ("step 60", "step", r#"{"ticks":60}"#),
            ("sync", "sync", "{}"),
        ] {
            let from_live = live(&mut live_process, line);
            let (from_mcp, error) = tool(&mut mcp_process, 3, name, arguments);
            assert!(error, "{from_mcp}");
            assert!(
                from_live.starts_with("error refused: ") && from_live.contains(want),
                "{from_live}"
            );
            assert_eq!(from_live.replace("_live_", "_mcp_"), from_mcp);
        }
        // Put back, the session goes on as if nothing had happened: the same
        // numbers as a session that was never touched.
        for world in [&world_live, &world_mcp] {
            std::fs::write(world, &original).unwrap();
        }
        let after = live(&mut live_process, "judge 0");
        assert_eq!(
            tool(&mut mcp_process, 4, "judge", r#"{"ticks":0}"#).0,
            after
        );
        assert!(
            after.ends_with(before.lines().last().unwrap()),
            "{after}\n{before}"
        );
    }
}
