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
}

impl EffectKind {
    pub fn ticks(self) -> u64 {
        match self {
            Self::Dust | Self::Spray => 42,
            Self::Sparks => 27,
        }
    }

    pub fn name(self) -> &'static str {
        match self {
            Self::Dust => "dust",
            Self::Sparks => "sparks",
            Self::Spray => "spray",
        }
    }
}

#[derive(Debug, Copy, Clone, PartialEq)]
pub struct Effect {
    /// Tick of the rule call. Its result first appears one tick later.
    pub tick: u64,
    pub kind: EffectKind,
    pub origin: [f32; 3],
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
            _ => return Err(t.err("unknown effect, expected dust, sparks or spray")),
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

    /// Retire bursts in simulation time. A guest may already have the
    /// reliable launch message while still showing an older body sample.
    pub fn expire_effects(&mut self, now: u64) {
        self.effects
            .retain(|e| now.saturating_sub(e.tick) <= e.kind.ticks());
    }
}
