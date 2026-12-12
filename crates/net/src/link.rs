//! Two ends of one connection, made with Lightyear, inside one process.
//!
//! Each end is a small Bevy app of its own with Lightyear's link, connection
//! and message layers, joined by Lightyear's in-memory channel. A message is
//! one byte vector, containing either control text or a binary state. Nothing of the simulation is in these apps.

use bevy::{prelude::*, time::TimeUpdateStrategy};
use core::time::Duration;
use lightyear::crossbeam::CrossbeamIo;
use lightyear::prelude::client::{ClientPlugins, RawClient};
use lightyear::prelude::server::{RawServer, ServerPlugins};
use lightyear::prelude::*;
use lightyear::transport::plugin::TransportSystems;

/// Actual bytes and packet count, after Lightyear protocol framing and
/// fragmentation, immediately before the crossbeam transport drains them.
#[derive(Resource, Default)]
struct Written {
    bytes: u64,
    packets: u64,
}

fn measure(mut links: Query<&mut Link>, mut total: ResMut<Written>) {
    for mut link in &mut links {
        // LinkSender::iter is test_utils-only. A full rotation preserves
        // FIFO order and moves byte handles without copying payloads.
        for _ in 0..link.send.len() {
            let payload = link.send.pop().expect("length sampled before rotation");
            total.bytes += payload.len() as u64;
            total.packets += 1;
            link.send.push(payload);
        }
    }
}

/// The channel of sure messages: each arrives once, in order.
struct Lines;

/// The channel of fast messages: one may be lost or pass another.
struct Fast;

/// What arrived in this frame. Lightyear empties its own buffers at the end
/// of every frame, so they are read inside it.
#[derive(Resource, Default)]
struct Arrived(Vec<Vec<u8>>);

fn take_in(mut receivers: Query<&mut MessageReceiver<Vec<u8>>>, mut arrived: ResMut<Arrived>) {
    for mut receiver in &mut receivers {
        arrived.0.extend(receiver.receive());
    }
}

/// One end of the connection.
pub struct End {
    app: App,
    /// The entity that sends and receives at this end.
    entity: Entity,
}

fn tick() -> Duration {
    Duration::from_nanos(1_000_000_000 / kernel::TICKS_PER_SECOND as u64)
}

fn app(host: bool) -> App {
    let mut app = App::new();
    app.add_plugins(MinimalPlugins);
    // The apps' clocks go one tick per frame; the machine's clock is not read
    // by anything used here.
    app.insert_resource(TimeUpdateStrategy::ManualDuration(tick()));
    app.init_resource::<Arrived>();
    app.init_resource::<Written>();
    app.add_systems(
        PostUpdate,
        measure
            .after(TransportSystems::Send)
            .before(LinkSystems::Send),
    );
    app.add_systems(Update, take_in);
    if host {
        app.add_plugins(ServerPlugins {
            tick_duration: tick(),
        });
    } else {
        app.add_plugins(ClientPlugins {
            tick_duration: tick(),
        });
    }
    // The same registrations in the same order at both ends.
    app.add_channel::<Lines>(ChannelSettings {
        mode: ChannelMode::OrderedReliable(ReliableSettings::default()),
        ..default()
    })
    .add_direction(NetworkDirection::Bidirectional);
    app.add_channel::<Fast>(ChannelSettings {
        mode: ChannelMode::UnorderedUnreliable,
        ..default()
    })
    .add_direction(NetworkDirection::Bidirectional);
    app.register_message::<Vec<u8>>()
        .add_direction(NetworkDirection::Bidirectional);
    app.finish();
    app.cleanup();
    app
}

/// A connected pair: the host's end and the client's end.
pub fn pair() -> (End, End) {
    let (host_io, client_io) = CrossbeamIo::new_pair();

    let mut host = app(true);
    let server = host.world_mut().spawn(RawServer).id();
    let link = (host.world_mut())
        .spawn((LinkOf { endpoint: server }, Link::default(), host_io))
        .id();
    host.world_mut().trigger(LinkStart { entity: link });

    let mut client = app(false);
    let me = client
        .world_mut()
        .spawn((RawClient, Link::default(), client_io))
        .id();
    client.world_mut().trigger(Connect { entity: me });

    let (mut host, mut client) = (
        End {
            app: host,
            entity: link,
        },
        End {
            app: client,
            entity: me,
        },
    );
    // Two frames each connect the ends.
    for _ in 0..2 {
        host.frame();
        client.frame();
    }
    for end in [&mut host, &mut client] {
        *end.app.world_mut().resource_mut::<Written>() = Written::default();
    }
    (host, client)
}

impl End {
    pub(crate) fn written(&self) -> (u64, u64) {
        let total = self.app.world().resource::<Written>();
        (total.bytes, total.packets)
    }
    /// Queues a line for the other end. It leaves in the next [`End::frame`].
    pub fn send(&mut self, line: String) {
        self.packet(line.into_bytes(), true);
    }

    /// Queues a line that need not arrive, and need not arrive in order.
    pub fn send_fast(&mut self, line: String) {
        self.packet(line.into_bytes(), false);
    }

    pub(crate) fn packet(&mut self, bytes: Vec<u8>, reliable: bool) {
        let mut sender = (self.app.world_mut())
            .get_mut::<MessageSender<Vec<u8>>>(self.entity)
            .expect("the end can send");
        if reliable {
            sender.send::<Lines>(bytes);
        } else {
            sender.send::<Fast>(bytes);
        }
    }

    /// Runs one frame of this end: sends what is queued and gives what
    /// arrived, in the order it was sent.
    pub fn frame(&mut self) -> Vec<String> {
        self.packets()
            .into_iter()
            .map(|p| String::from_utf8(p).unwrap_or_default())
            .collect()
    }

    pub(crate) fn packets(&mut self) -> Vec<Vec<u8>> {
        self.app.update();
        std::mem::take(&mut self.app.world_mut().resource_mut::<Arrived>().0)
    }
}
