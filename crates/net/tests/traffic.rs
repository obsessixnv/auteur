//! The item 12 scene over three independent 40 ms M5 links. Ten seconds,
//! including the complete join, reliable events and prediction for each peer.
#[path = "../../../scenes/scale.rs"]
mod scale;
use kernel::{BodyState, Input, Kernel};
use net::{Client, Conditions, Host, Line, link};

fn far(a: [f32; 3], b: [f32; 3]) -> f32 {
    (0..3).map(|k| (a[k] - b[k]).powi(2)).sum::<f32>().sqrt()
}

#[test]
fn three_views_of_five_hundred_moving_bodies() {
    const TICKS: u64 = 600;
    let world = scale::moving(500);
    let mut host = Host::new(Kernel::new(&world));
    host.keep_record();
    let mut players = Vec::new();
    for seed in 1..=3 {
        let (a, b) = link::pair();
        let line = |end, s| Line::new(end, Conditions::poor(s)).with_lag_ms(40);
        let id = host.link(line(a, seed));
        players.push((id, Client::new(line(b, seed + 100))));
    }
    let mut history: Vec<Vec<BodyState>> = vec![host.world().bodies()];
    let mut others = [0.0_f32; 3];
    let mut samples = [0_usize; 3];
    let mut predicted = Vec::new();
    for frame in 0..TICKS {
        host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        history.push(host.world().bodies());
        for (index, (player, client)) in players.iter_mut().enumerate() {
            let z = match (frame + index as u64 * 10) % 120 {
                0..10 => 1,
                10..30 => -1,
                30..40 => 1,
                _ => 0,
            };
            client.frame(frame, &Input::xyz(0, 0, z)).unwrap();
            let Some(view) = client.shown() else { continue };
            let (own, number) = view.own.expect("client has a driven body");
            assert_eq!(view.bodies.len(), 500);
            let (a, b) = (view.tick.floor() as usize, view.tick.ceil() as usize);
            let part = (view.tick - a as f64) as f32;
            for (j, body) in view.bodies.iter().enumerate() {
                assert_eq!(body.id, history[a][j].id);
                if body.id == own {
                    predicted.push((index, *player, number, j, body.position));
                } else {
                    let (p, q) = (history[a][j].position, history[b][j].position);
                    let actual = [0, 1, 2].map(|i| p[i] + (q[i] - p[i]) * part);
                    others[index] = others[index].max(far(body.position, actual));
                    samples[index] += 1;
                }
            }
        }
    }
    let mut own = [0.0_f32; 3];
    let mut compared = [0_usize; 3];
    for (i, p, n, j, position) in predicted {
        if let Some(t) = host.used_at(p, n) {
            own[i] = own[i].max(far(position, history[t as usize + 1][j].position));
            compared[i] += 1;
        }
    }
    net::check(&world, host.record()).unwrap();
    let seconds = TICKS as f64 / kernel::TICKS_PER_SECOND as f64;
    for (i, (p, client)) in players.iter().enumerate() {
        let tx = host.line(*p).unwrap().count();
        let rx = client.line().count();
        println!(
            "500 bodies P{p} states {} payload {} link {} packets {} down {:.1} B/s up {:.1} B/s others {:.6} m own {:.6} m samples {} {} events {}",
            tx.fast_sent,
            tx.payload_bytes,
            tx.link_bytes,
            tx.packets,
            tx.link_bytes as f64 / seconds,
            rx.link_bytes as f64 / seconds,
            others[i],
            own[i],
            samples[i],
            compared[i],
            client.events().len()
        );
        assert_eq!(client.player(), Some(*p));
        assert_eq!(client.body(), Some(10 + 2 * i as u64));
        assert!(samples[i] > 499 * 500 && compared[i] > 500);
        assert!(others[i] <= 0.05 && own[i] <= 0.25);
        assert!(tx.link_bytes > 0 && rx.link_bytes > 0);
        assert!((tx.link_bytes as f64 / seconds) < 650_000.0, "{tx:?}");
        assert!((tx.fast_sent as f64 / seconds) < 40.0, "{tx:?}");
        assert!(client.events().len() >= 245);
        assert_eq!(client.events(), &host.events()[..client.events().len()]);
    }
}
