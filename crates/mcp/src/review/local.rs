//! One local page per live session. No file server, no user-supplied paths.
use kernel::Result;
use std::{
    hash::{BuildHasher, RandomState},
    io::{BufRead, BufReader, Read, Write},
    net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream},
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    thread,
    time::Duration,
};

pub(crate) struct Listener {
    pub url: String,
    addr: SocketAddr,
    running: Arc<AtomicBool>,
}

impl Drop for Listener {
    fn drop(&mut self) {
        self.running.store(false, Ordering::Release);
        // Wake a listener waiting in accept, even if nobody opened the page.
        let _ = TcpStream::connect_timeout(&self.addr, Duration::from_millis(100));
    }
}

impl Listener {
    pub fn new(page: String, id: String, choices: Vec<String>) -> Result<Self> {
        let socket = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
        let addr = socket.local_addr()?;
        let path = format!("/{id}/{:016x}/", RandomState::new().hash_one(&id));
        let url = format!("http://{addr}{path}");
        let running = Arc::new(AtomicBool::new(true));
        let active = running.clone();
        thread::Builder::new()
            .name("director".into())
            .spawn(move || {
                for incoming in socket.incoming() {
                    if !active.load(Ordering::Acquire) {
                        break;
                    }
                    let Ok(mut stream) = incoming else { break };
                    let _ = respond(&mut stream, &path, &page, &id, &choices);
                }
            })?;
        Ok(Self { url, addr, running })
    }
}

/// A browser may read the page and post an empty, same-origin decision.
/// A separate site cannot submit a form to this endpoint.
fn respond(
    stream: &mut TcpStream,
    path: &str,
    page: &str,
    id: &str,
    choices: &[String],
) -> Result<()> {
    let host = stream.local_addr()?.to_string();
    stream.set_read_timeout(Some(Duration::from_secs(2)))?;
    stream.set_write_timeout(Some(Duration::from_secs(5)))?;
    let mut input = BufReader::new((&mut *stream).take(8192));
    let mut line = String::new();
    input.read_line(&mut line)?;
    let mut request = line.split_whitespace();
    let (method, target) = (request.next(), request.next().unwrap_or(""));
    let (mut local, mut same_origin, mut matching) = (false, false, false);
    for header in input.lines() {
        let header = header?;
        if header.is_empty() {
            break;
        }
        if let Some((key, value)) = header.split_once(':') {
            match key.to_ascii_lowercase().as_str() {
                "host" => local = value.trim() == host,
                "origin" => same_origin = value.trim() == format!("http://{host}"),
                "x-eng-review" => matching = value.trim() == id,
                _ => {}
            }
        }
    }
    let mut message = String::new();
    let (status, kind, body) = match (method, target.strip_prefix(path)) {
        (Some("GET"), Some("")) if local => ("200 OK", "text/html", page),
        (Some("POST"), Some(action))
            if local
                && same_origin
                && matching
                && (matches!(action, "approve" | "reject") || action.starts_with("choose/")) =>
        {
            let result = if let Some(option) = action.strip_prefix("choose/") {
                let (key, number) = option.split_once('/').unwrap_or_default();
                if choices.iter().any(|k| k == key) {
                    super::choose(key, number.parse().unwrap_or(0))
                } else {
                    Err("no matching pending entry on this page".into())
                }
            } else {
                super::decide(id, action)
            };
            let status = match result {
                Ok(file) => {
                    message.push_str(&format!("Saved in {}", file.display()));
                    "201 Created"
                }
                Err(e) => {
                    message.push_str(&e.to_string());
                    "409 Conflict"
                }
            };
            (status, "text/plain", message.as_str())
        }
        _ => ("404 Not Found", "text/plain", "Unknown review request"),
    };
    write!(
        stream,
        "HTTP/1.1 {status}\r\nContent-Type: {kind}; charset=utf-8\r\nContent-Length: {}\r\nCache-Control: no-store\r\nX-Frame-Options: DENY\r\nReferrer-Policy: no-referrer\r\nConnection: close\r\n\r\n",
        body.len()
    )?;
    stream.write_all(body.as_bytes())?;
    Ok(())
}
