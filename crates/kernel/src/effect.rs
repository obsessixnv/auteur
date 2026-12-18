//! Presentation events, in rule order. Keep the launch data, never a set
//! of simulated particles. One edit crosses a snapshot or a reliable link.
//! Rendering at a given tick is independent of every earlier picture.
use crate::{
    Result, Scene,
    scene::{Tokens, nums},
};

#[derive(Debug, Copy, Clone, PartialEq, Eq)]
pub enum EffectKind {
    Dust,
    Sparks,
    Spray,
    Pigment,
    Water,
    Chips,
    HotMetal,
}

impl EffectKind {
    pub fn ticks(self) -> u64 {
        match self {
            Self::Dust | Self::Spray => 42,
            Self::Sparks => 27,
            Self::Pigment => 3600,
            Self::Water => 120,
            Self::Chips => 75,
            Self::HotMetal => 45,
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Dust => "dust",
            Self::Sparks => "sparks",
            Self::Spray => "spray",
            Self::Pigment => "pigment",
            Self::Water => "water",
            Self::Chips => "chips",
            Self::HotMetal => "hotmetal",
        }
    }

    /// Material impacts carry initial velocity in the launch vector.
    pub fn uses_velocity(self) -> bool {
        matches!(
            self,
            Self::Pigment | Self::Water | Self::Chips | Self::HotMetal
        )
    }
}

#[derive(Debug, Copy, Clone, PartialEq)]
pub struct Effect {
    /// Tick of the rule call. Its result first appears one tick later.
    pub tick: u64,
    pub kind: EffectKind,
    pub origin: [f32; 3],
    /// World-space direction, or metres per second for material impacts.
    pub normal: [f32; 3],
}

impl Effect {
    pub fn age(&self, now: u64) -> Option<u64> {
        let age = now.checked_sub(self.tick)?;
        (age > 0 && age <= self.kind.ticks()).then_some(age)
    }

    pub fn line(&self) -> String {
        format!(
            "effect {} {}{}{}",
            self.tick,
            self.kind.name(),
            nums(&self.origin),
            nums(&self.normal)
        )
    }

    pub(crate) fn parse(t: &mut Tokens<'_>) -> Result<Self> {
        let tick = t.u64()?;
        let kind = match t.word()? {
            "dust" => EffectKind::Dust,
            "sparks" => EffectKind::Sparks,
            "spray" => EffectKind::Spray,
            "pigment" => EffectKind::Pigment,
            "water" => EffectKind::Water,
            "chips" => EffectKind::Chips,
            "hotmetal" => EffectKind::HotMetal,
            _ => return Err(t.err(
                "unknown effect, expected dust, sparks or spray, pigment, water, chips or hotmetal",
            )),
        };
        let event = Self {
            tick,
            kind,
            origin: t.arr()?,
            normal: t.arr()?,
        };
        event.check()?;
        Ok(event)
    }

    pub(crate) fn check_tick(&self, tick: u64) -> Result<()> {
        if self.tick != tick {
            return Err(format!(
                "effect launch at {} does not match edit tick {tick}",
                self.tick
            )
            .into());
        }
        Ok(())
    }

    fn check(&self) -> Result<()> {
        if self.origin.iter().any(|n| !n.is_finite()) {
            return Err("effect position must be finite".into());
        }
        let length = self.normal.iter().map(|n| n * n).sum::<f32>();
        if !length.is_normal() {
            if self.kind.uses_velocity() {
                return Err("effect needs a finite, non-zero velocity".into());
            }
            return Err("effect needs a finite, non-zero surface normal".into());
        }
        Ok(())
    }
}

impl Scene {
    pub(crate) fn emit(&mut self, e: Effect) -> Result<()> {
        e.check()?;
        if self.effects.last().is_some_and(|prev| prev.tick > e.tick) {
            return Err("effect ticks cannot go backwards".into());
        }
        if self
            .effects
            .iter()
            .rev()
            .take_while(|last| last.tick == e.tick)
            .count()
            >= 8
        {
            return Err("at most 8 effects in one tick".into());
        }
        self.effects.push(e);
        Ok(())
    }

    // Keep at least the last 96 staining launches for their full lifetime.
    // Never split a tick or allow a future edit to evict a visible mark.
    fn oldest_stain(&self, now: u64) -> u64 {
        const HISTORY: usize = 96;
        if self.effects.len() <= HISTORY {
            return 0;
        }
        self.effects
            .iter()
            .rev()
            .filter(|e| e.kind == EffectKind::Pigment && e.tick < now)
            .nth(HISTORY - 1)
            .map_or(0, |e| e.tick)
    }

    /// Select visible launches even when a guest has read ahead.
    pub fn visible_effects(&self, now: u64) -> impl Iterator<Item = &Effect> {
        let oldest = self.oldest_stain(now);
        self.effects.iter().filter(move |e| {
            e.age(now).is_some() && (e.kind != EffectKind::Pigment || e.tick >= oldest)
        })
    }

    /// Retire bursts after committing a tick. Pending edits remain intact.
    pub fn expire_effects(&mut self, now: u64) {
        let oldest = self.oldest_stain(now);
        self.effects.retain(|e| {
            now.saturating_sub(e.tick) <= e.kind.ticks()
                && (e.kind != EffectKind::Pigment || e.tick >= oldest)
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn event(tick: u64, kind: EffectKind) -> Effect {
        Effect {
            tick,
            kind,
            origin: [0., 1., 0.],
            normal: [3., 1., -4.],
        }
    }

    #[test]
    fn material_launches_have_explicit_units_and_expire_in_simulation_time() {
        for kind in [
            EffectKind::Pigment,
            EffectKind::Water,
            EffectKind::Chips,
            EffectKind::HotMetal,
        ] {
            let launch = event(10, kind);
            let end = 10 + kind.ticks();
            let text = launch.line();
            assert_eq!(launch.age(10), None);
            assert_eq!(launch.age(11), Some(1));
            let mut s = Scene::parse_at(&text, end).unwrap();
            assert_eq!(s.effects, [launch]);
            assert!(Scene::parse_at(&text, end + 1).is_err());
            s.expire_effects(end + 1);
            assert!(s.effects.is_empty());
            for bad in [0., f32::NAN, f32::INFINITY] {
                assert!(
                    s.emit(Effect {
                        normal: [bad; 3],
                        ..launch
                    })
                    .is_err()
                );
            }
        }
    }

    #[test]
    fn read_ahead_does_not_evict_earlier_stains_or_split_a_tick() {
        let mut guest = Scene::default();
        let mut host = Scene::default();
        for tick in 0..50 {
            for k in [EffectKind::Pigment, EffectKind::Water] {
                for _ in 0..if k == EffectKind::Pigment { 7 } else { 1 } {
                    guest.emit(event(tick, k)).unwrap();
                }
            }
        }
        for now in 1..=50 {
            for &launch in &guest.effects {
                if launch.tick + 1 == now {
                    host.emit(launch).unwrap();
                }
            }
            host.expire_effects(now);
            assert_eq!(host.effects.len(), now.min(14) as usize * 7 + now as usize);
            assert_eq!(guest.frame_hash_at(&[], now), host.frame_hash(&[]));
            guest.expire_effects(now);
            assert!(guest.visible_effects(now).eq(&host.effects));
        }
        guest.expire_effects(3650);
        assert!(guest.effects.is_empty());
    }
}
