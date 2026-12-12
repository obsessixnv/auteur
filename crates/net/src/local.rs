//! Loopback transport for one real peer. The network host and client still
//! own the protocol. Window setup and end-of-session acknowledgments travel
//! in order alongside the game messages on their own channel.
use crate::Line;
use kernel::Result;
use std::{
    cell::RefCell,
    collections::VecDeque,
    io::{ErrorKind, Read, Write},
    net::{Ipv4Addr, SocketAddrV4, TcpListener, TcpStream},
    rc::Rc,
    time::Duration,
};

const LIMIT: usize = 16 * 1024 * 1024;
const GAME: u8 = 0;
const WINDOW: u8 = 1;

pub struct Listener(TcpListener);
impl Listener {
    pub fn bind(port: u16) -> Result<Self> {
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, port))?;
        listener.set_nonblocking(true)?;
        Ok(Self(listener))
    }

    pub fn port(&self) -> Result<u16> {
        Ok(self.0.local_addr()?.port())
    }

    /// The joining window gets its view, appearance and bindings before
    /// either window starts the simulation clock.
    pub fn accept(&self, setup: &str) -> Result<Option<(Socket, Line)>> {
        let (mut stream, peer) = match self.0.accept() {
            Ok(pair) => pair,
            Err(e) if e.kind() == ErrorKind::WouldBlock => return Ok(None),
            Err(e) => return Err(e.into()),
        };
        if !peer.ip().is_loopback() {
            return Err("only loopback peers may join".into());
        }
        if setup.len() > LIMIT {
            return Err("world setup exceeds 16 MiB".into());
        }
        stream.set_nonblocking(false)?;
        stream.set_write_timeout(Some(Duration::from_secs(5)))?;
        stream.write_all(&(setup.len() as u32).to_be_bytes())?;
        stream.write_all(setup.as_bytes())?;
        Ok(Some(Socket::open(stream)?))
    }
}

#[derive(Default)]
struct Queues {
    outgoing: VecDeque<u8>,
    incoming: Vec<Vec<u8>>,
}

#[derive(Default, Clone)]
pub(crate) struct End(Rc<RefCell<Queues>>);

impl End {
    fn queue(&self, channel: u8, data: &[u8]) {
        let mut queues = self.0.borrow_mut();
        let bytes = &mut queues.outgoing;
        bytes.extend(((data.len() + 1) as u32).to_be_bytes());
        bytes.push_back(channel);
        bytes.extend(data);
    }

    pub(crate) fn send(&self, packet: &[u8]) {
        self.queue(GAME, packet);
    }

    pub(crate) fn receive(&self) -> Vec<Vec<u8>> {
        std::mem::take(&mut self.0.borrow_mut().incoming)
    }
}

pub struct Socket {
    stream: TcpStream,
    end: End,
    bytes: Vec<u8>,
    closed: bool,
}

impl Socket {
    pub fn join(port: u16) -> Result<(Self, Line, String)> {
        let address = SocketAddrV4::new(Ipv4Addr::LOCALHOST, port);
        let mut stream = TcpStream::connect_timeout(&address.into(), Duration::from_secs(5))?;
        stream.set_read_timeout(Some(Duration::from_secs(30)))?;
        let mut size = [0; 4];
        stream.read_exact(&mut size)?;
        let size = u32::from_be_bytes(size) as usize;
        if size > LIMIT {
            return Err("world setup exceeds 16 MiB".into());
        }
        let mut setup = vec![0; size];
        stream.read_exact(&mut setup)?;
        let (socket, line) = Self::open(stream)?;
        Ok((socket, line, String::from_utf8(setup)?))
    }

    fn open(stream: TcpStream) -> Result<(Self, Line)> {
        stream.set_nodelay(true)?;
        stream.set_nonblocking(true)?;
        let end = End::default();
        let line = Line::local(end.clone());
        Ok((
            Self {
                stream,
                end,
                bytes: Vec::new(),
                closed: false,
            },
            line,
        ))
    }

    pub fn control(&self, text: &str) {
        self.end.queue(WINDOW, text.as_bytes());
    }

    /// Nonblocking. A partial write stays queued for the next window frame.
    pub fn flush(&mut self) -> Result<bool> {
        let mut queues = self.end.0.borrow_mut();
        let bytes = &mut queues.outgoing;
        if bytes.len() > LIMIT {
            return Err("local peer stopped reading".into());
        }
        while !bytes.is_empty() {
            match self.stream.write(bytes.as_slices().0) {
                Ok(0) => return Err("local peer closed".into()),
                Ok(sent) => {
                    bytes.drain(..sent);
                }
                Err(e) if e.kind() == ErrorKind::WouldBlock => return Ok(false),
                Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                Err(e) => return Err(e.into()),
            }
        }
        Ok(true)
    }

    /// Delivers complete game messages to Line, returning window controls.
    pub fn poll(&mut self) -> Result<Vec<String>> {
        if self.closed {
            return Err("local peer disconnected".into());
        }
        let mut chunk = [0; 16384];
        while self.bytes.len() < LIMIT {
            match self.stream.read(&mut chunk) {
                Ok(0) => {
                    self.closed = true;
                    break;
                }
                Ok(n) => self.bytes.extend_from_slice(&chunk[..n]),
                Err(e) if e.kind() == ErrorKind::WouldBlock => break,
                Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                Err(e) => return Err(e.into()),
            }
        }
        let mut used = 0;
        let mut controls = Vec::new();
        let mut queues = self.end.0.borrow_mut();
        while self.bytes.len() - used >= 4 {
            let n = u32::from_be_bytes(self.bytes[used..used + 4].try_into().unwrap()) as usize;
            if n == 0 || n > LIMIT - 4 {
                return Err("invalid local message size".into());
            }
            let end = used + 4 + n;
            if end > self.bytes.len() {
                break;
            }
            let payload = &self.bytes[used + 5..end];
            match self.bytes[used + 4] {
                GAME => queues.incoming.push(payload.to_vec()),
                WINDOW => controls.push(std::str::from_utf8(payload)?.to_owned()),
                _ => return Err("unknown local channel".into()),
            }
            used = end;
        }
        self.bytes.drain(..used);
        if self.closed && !self.bytes.is_empty() {
            return Err("incomplete local message".into());
        }
        Ok(controls)
    }
}
