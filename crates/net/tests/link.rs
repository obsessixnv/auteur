//! The link carries lines of text both ways, once each and in order.

#[test]
fn lines_go_both_ways_in_order() {
    let (mut host, mut client) = net::link::pair();
    let (mut at_host, mut at_client) = (Vec::new(), Vec::new());
    for frame in 0..20 {
        if frame < 10 {
            client.send(format!("from the client {frame}"));
            host.send(format!("from the host {frame}"));
        }
        at_client.extend(client.frame().into_iter().map(|l| (frame, l)));
        at_host.extend(host.frame().into_iter().map(|l| (frame, l)));
    }
    println!("{at_host:?}\n{at_client:?}");
    let lines = |got: &[(i32, String)]| got.iter().map(|(_, l)| l.clone()).collect::<Vec<_>>();
    assert_eq!(
        lines(&at_host),
        (0..10)
            .map(|f| format!("from the client {f}"))
            .collect::<Vec<_>>()
    );
    assert_eq!(
        lines(&at_client),
        (0..10)
            .map(|f| format!("from the host {f}"))
            .collect::<Vec<_>>()
    );
    // A line is at the other end at most one frame after it was sent.
    assert!(
        at_host
            .iter()
            .all(|(frame, l)| l.ends_with(&format!(" {}", frame - 1))
                || l.ends_with(&format!(" {frame}")))
    );
}
