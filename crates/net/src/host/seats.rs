//! A local match can explicitly allow a seat to become vacant. A fixed
//! lobby still fails if a guest leaves before the last tick.
use super::{Host, Peer, Stage};
use crate::{INPUT_QUEUE, Line};
use kernel::Result;

impl Host {
    fn local_seat(&mut self, player: u32) -> Result<&mut Peer> {
        self.peers
            .iter_mut()
            .find(|p| p.player == player && p.line.is_local())
            .ok_or_else(|| format!("no local seat for player {player}").into())
    }

    /// Nonblocking read for a lobby that accepts replacements. Some
    /// contains the available control messages (possibly none yet).
    /// None means this exact stream ended, so the seat is now vacant.
    /// Wait for the step receipt before spending any of its inputs.
    pub fn poll_local_seat(
        &mut self,
        player: u32,
        socket: &mut crate::local::Socket,
    ) -> Result<Option<Vec<String>>> {
        if !self.local_seat(player)?.line.belongs_to(socket) {
            return Err(format!("socket does not own player {player}").into());
        }
        let messages = socket.poll_seat()?;
        if messages.is_none() {
            self.disconnect_local(player)?;
        }
        Ok(messages)
    }

    /// The owner of a loopback socket reports a transport disconnect.
    /// Drop any pending data from that stream, including unspent inputs.
    pub fn disconnect_local(&mut self, player: u32) -> Result<()> {
        let seat = self.local_seat(player)?;
        seat.leave();
        seat.line = Line::local(Default::default());
        seat.states = Default::default();
        Ok(())
    }

    /// Give an unoccupied local seat to a new connection. Only the player
    /// number and the previous debug index survive. Old bytes, held inputs
    /// and acknowledged state bases all belong to the previous occupant.
    pub fn rejoin_local(&mut self, player: u32, line: Line) -> Result<()> {
        let seat = self.local_seat(player)?;
        if !line.is_local() || seat.stage != Stage::Gone {
            return Err(
                format!("player {player} needs a vacant seat and a local connection").into(),
            );
        }
        let prior = seat
            .prior
            .checked_add(seat.used)
            .ok_or("local input count overflow")?;
        *seat = Peer::new(line, player);
        seat.prior = prior;
        Ok(())
    }

    /// Like local_ready, but wait only for occupied seats. A world with
    /// no guests at all returns false. Use the fixed lobby by default.
    pub fn ready_with_vacancies(&mut self) -> Result<bool> {
        self.ready(true)
    }

    pub(super) fn ready(&mut self, vacancies: bool) -> Result<bool> {
        let tick = self.tick();
        let mut ready = true;
        let mut occupied = false;
        for peer in &mut self.peers {
            if !peer.line.is_local() {
                return Err("only a loopback lobby waits for every input".into());
            }
            for line in peer.line.frame(tick) {
                peer.take_in(&line);
            }
            if peer.refused != 0
                || peer.inputs.len() > 4 * INPUT_QUEUE
                || (!vacancies && peer.stage == Stage::Gone)
            {
                return Err(format!("invalid input from player {}", peer.player).into());
            }
            if peer.stage == Stage::Gone {
                continue;
            }
            occupied = true;
            // Each new local connection starts numbering at one, even
            // when the simulation has already run for thousands of ticks.
            let expected = peer.next.max(1);
            if peer
                .inputs
                .first_key_value()
                .is_some_and(|(&n, _)| n < expected)
            {
                return Err(format!("invalid input number from player {}", peer.player).into());
            }
            ready &= peer.inputs.contains_key(&expected);
        }
        Ok(occupied && ready)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::{Kernel, Scene};

    fn local() -> Line {
        Line::local(Default::default())
    }

    #[test]
    fn only_a_vacant_local_seat_can_change_occupants() {
        let mut host = Host::new(Kernel::new(&Scene::default()));
        let player = host.link(local());
        assert!(host.rejoin_local(player, local()).is_err());
        assert!(host.rejoin_local(player + 1, local()).is_err());
        host.disconnect_local(player).unwrap();
        let (a, b) = crate::link::pair();
        let remote = host.link(Line::new(a, crate::Conditions::none()));
        assert!(host.disconnect_local(remote).is_err());
        assert!(
            host.rejoin_local(player, Line::new(b, crate::Conditions::none()))
                .is_err()
        );
        host.rejoin_local(player, local()).unwrap();
        assert_eq!(host.peers.len(), 2);
    }

    #[test]
    fn late_input_numbers_do_not_wrap_the_record() {
        let mut p = Peer::new(local(), 2);
        p.prior = 10;
        assert!(p.inputs_in("18446744073709551614", "1", "1:x").is_none());
        assert!(p.inputs.is_empty());
    }
}
