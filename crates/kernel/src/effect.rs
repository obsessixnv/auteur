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
    /// Direct surface transfer in the local frame of this stable body.
    Stain(u64),
    Water,
    Chips,
    HotMetal,
}

impl EffectKind {
    pub fn ticks(self) -> u64 {
        match self {
            Self::Dust | Self::Spray => 42,
            Self::Sparks => 27,
            Self::Pigment | Self::Stain(_) => 3600,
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
            Self::Stain(_) => "stain",
            Self::Water => "water",
            Self::Chips => "chips",
            Self::HotMetal => "hotmetal",
        }
    }

    /// Material impacts carry initial velocity in the launch vector.
    pub fn uses_velocity(self) -> bool {
        matches!(
            self,
            Self::Pigment | Self::Stain(_) | Self::Water | Self::Chips | Self::HotMetal
        )
    }

    pub fn stains(self) -> bool {
        matches!(self, Self::Pigment | Self::Stain(_))
    }
}

#[derive(Debug, Copy, Clone, PartialEq)]
pub struct Effect {
    /// Tick of the rule call. Its result first appears one tick later.
    pub tick: u64,
    pub kind: EffectKind,
    /// Local to the receiver for a stain. In world space otherwise.
    pub origin: [f32; 3],
    /// Direction, or m/s for material impacts, in the same frame as origin.
    pub normal: [f32; 3],
}

impl Effect {
    pub fn age(&self, now: u64) -> Option<u64> {
        let age = now.checked_sub(self.tick)?;
        (age > 0 && age <= self.kind.ticks()).then_some(age)
    }

    pub fn line(&self) -> String {
        let receiver = match self.kind {
            EffectKind::Stain(id) => format!(" {id}"),
            _ => String::new(),
        };
        format!(
            "effect {} {}{receiver}{}{}",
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
            "stain" => EffectKind::Stain(t.u64()?),
            "water" => EffectKind::Water,
            "chips" => EffectKind::Chips,
            "hotmetal" => EffectKind::HotMetal,
            _ => return Err(t.err(
                "unknown effect, expected dust, sparks or spray, pigment, water, chips, hotmetal or stain",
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
        if let EffectKind::Stain(id) = self.kind {
            if id > 9_007_199_254_740_991 {
                return Err("stain needs an exactly representable body ID".into());
            }
            if !self.origin.iter().map(|n| n * n).sum::<f32>().is_finite() {
                return Err("stain local position is out of range".into());
            }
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
        if let EffectKind::Stain(id) = e.kind
            && !self.bodies.iter().any(|body| body.id == id)
        {
            return Err(format!("stain names missing body {id}").into());
        }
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
            .filter(|e| e.kind.stains() && e.tick < now)
            .nth(HISTORY - 1)
            .map_or(0, |e| e.tick)
    }

    /// Select visible launches even when a guest has read ahead.
    pub fn visible_effects(&self, now: u64) -> impl Iterator<Item = &Effect> {
        let oldest = self.oldest_stain(now);
        self.effects
            .iter()
            .filter(move |e| e.age(now).is_some() && (!e.kind.stains() || e.tick >= oldest))
    }

    /// Retire bursts after committing a tick. Pending edits remain intact.
    pub fn expire_effects(&mut self, now: u64) {
        let oldest = self.oldest_stain(now);
        self.effects.retain(|e| {
            now.saturating_sub(e.tick) <= e.kind.ticks() && (!e.kind.stains() || e.tick >= oldest)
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
    fn local_stains_round_trip_and_are_retired_with_the_receiver() {
        let mut scene = Scene::parse("body 7 static box 1 1 1\nbody 8 dynamic box 1 1 1").unwrap();
        let stain = event(2, EffectKind::Stain(8));
        assert_eq!(stain.line(), "effect 2 stain 8 0 1 0 3 1 -4");
        assert_eq!(stain.kind.ticks(), EffectKind::Pigment.ticks());
        let edit = crate::Edit::parse(&stain.line(), 1).unwrap();
        scene.apply(&edit).unwrap();
        let visible = scene.frame_hash_at(&[], 3);
        assert_eq!(Scene::parse_at(&scene.to_text(), 3).unwrap(), scene);
        let mut other = scene.clone();
        other.effects[0].kind = EffectKind::Stain(7);
        assert_ne!(other.frame_hash_at(&[], 3), visible);
        scene.emit(event(2, EffectKind::Stain(7))).unwrap();
        scene.emit(event(2, EffectKind::Pigment)).unwrap();
        let reuse = scene.bodies[1].clone();
        scene.apply(&crate::Edit::Remove(8)).unwrap();
        scene.apply(&crate::Edit::Body(reuse)).unwrap();
        assert_eq!(
            scene.effects,
            [
                event(2, EffectKind::Stain(7)),
                event(2, EffectKind::Pigment)
            ]
        );
        assert!(scene.emit(event(2, EffectKind::Stain(9))).is_err());
        for bad in [
            "effect 2 stain 8 0 0 0 0 0 0",
            "effect 2 stain 8 0 0 0 1 0 NaN",
            "effect 2 stain 8 1e30 0 0 1 0 0",
            "effect 2 stain 8 1 0 0 1e30 0 0",
            "effect 2 stain 8 1 0 0 1 0",
            "effect 2 stain 8 1 0 0 1 0 0 3",
            "effect 2 stain 9007199254740992 1 0 0 1 0 0",
            "effect 2 stain 2.5 1 0 0 1 0 0",
        ] {
            assert!(crate::Edit::parse(bad, 1).is_err(), "{bad}");
        }
        scene.expire_effects(3603);
        assert!(scene.effects.is_empty());
    }

    #[test]
    fn local_and_world_stains_keep_complete_ticks_in_one_bounded_history() {
        let mut scene = Scene::parse("body 7 static box 1 1 1").unwrap();
        for tick in 0..50 {
            for kind in [
                EffectKind::Stain(7),
                EffectKind::Pigment,
                EffectKind::Stain(7),
                EffectKind::Stain(7),
                EffectKind::Pigment,
            ] {
                scene.emit(event(tick, kind)).unwrap();
            }
        }
        assert_eq!(scene.visible_effects(10).count(), 50);
        assert_eq!(scene.visible_effects(45).count(), 100);
        scene.expire_effects(50);
        assert_eq!(scene.effects.len(), 100);
        assert_eq!(scene.effects[0].tick, 30);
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
