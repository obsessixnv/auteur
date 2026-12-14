//! Evaluate alternative world patches on independent copies of one session.
//! Agent input never supplies judge numbers, a tolerance or a decision.
use crate::{Session, review};
use judges::{Verdict, Watch};
use kernel::{Checkpoint, Result};
use rmcp::serde_json::{self, Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    fmt::Write as _,
};
use store::World;

pub(crate) fn schema() -> Value {
    json!({
        "type":"object", "required":["proposal"], "additionalProperties": false,
        "properties":{"proposal":{
            "type":"object","required":["ticks","options"],"additionalProperties":false,
            "properties":{
                "ticks":{"type":"integer","minimum":1,"maximum":600},
                "options":{"type":"array","minItems":2,"maxItems":8,"items":{
                    "type":"object","required":["name","set"],"additionalProperties":false,
                    "properties":{
                        "name":{"type":"string","minLength":1,"maxLength":160},
                        "set":{"type":"object","minProperties":1,
                            "additionalProperties":{"type":["string","null"]}}
                    }
                }}
            }
        }}
    })
}

/// Use canonical records, so comments never take part in an edit and
/// patching one option cannot feed a change into a later option.
fn patched(world: &World, patch: &Value) -> Result<String> {
    let patch = patch
        .as_object()
        .filter(|p| !p.is_empty())
        .ok_or("expected set of world values")?;
    let text = store::to_text(world);
    let mut fields: BTreeMap<_, _> = text.lines().filter_map(|s| s.split_once(' ')).collect();
    for (key, value) in patch {
        if key == "world.complete"
            || key.contains(['#', '\r', '\n'])
            || key.chars().any(char::is_whitespace)
        {
            return Err("invalid world key in option".into());
        }
        match value {
            Value::Null => {
                fields
                    .remove(key.as_str())
                    .ok_or_else(|| format!("no such value to remove: {key}"))?;
            }
            Value::String(v) if !v.contains(['#', '\n', '\r']) && !v.trim().is_empty() => {
                fields.insert(key.as_str(), v.trim());
            }
            _ => return Err(format!("expected one line of text or null for {key}").into()),
        }
    }
    let mut out = String::new();
    for (k, v) in fields {
        writeln!(out, "{k} {v}")?;
    }
    out.push_str("world.complete\n");
    Ok(out)
}

fn check_base(session: &Session) -> Result<()> {
    let drift = session.store.drift();
    if !drift.is_empty() {
        return Err(format!("refused queue: director {}", drift.join(", ")).into());
    }
    if !session.store.candidate()?.1.is_empty()
        || session
            .rules
            .as_ref()
            .map(script::RuleDir::prepare)
            .transpose()?
            .flatten()
            .is_some()
    {
        return Err("pending edits on disk, sync before filing options".into());
    }
    Ok(())
}

fn evidence(v: &Verdict) -> Value {
    // Use the short round-trip decimal of each f32, including readings
    // smaller than the four decimal places in the human-readable line.
    let number = |x: f32| serde_json::from_str::<Value>(&x.to_string()).unwrap_or(Value::Null);
    json!({"judge":v.judge,"subject":v.subject,"pass":v.pass,"text":v.to_string(),
           "worst":v.worst.map(number),"unit":v.unit,"tolerance":number(v.tolerance),
           "worstTick":v.worst_tick,"measured":v.measured,"ticks":v.ticks})
}

struct Trial<'a> {
    checkpoint: Checkpoint,
    base: &'a World,
    inputs: &'a kernel::InputLog,
    dialogue: Option<&'a store::dialogue::Dialogue>,
    rules: Option<script::RuleDir>,
    ticks: u64,
}

impl Trial<'_> {
    fn run(&mut self, world: &World, out: &mut String) -> Result<Value> {
        if let Some(script) = self.dialogue {
            script.check_scene(&world.scene)?;
        }
        let mut game = self.checkpoint.restore()?;
        let edits = store::edits(&self.base.scene, &world.scene);
        game.apply(&edits)?;
        let mut watch = Watch::new();
        let mut sounds = Vec::new();
        for _ in 0..self.ticks {
            let input = self.inputs.at(game.tick());
            for cue in crate::playback::step(
                &mut game,
                self.rules.as_mut(),
                Some(&world.sounds),
                input,
                self.dialogue,
                |_, _| {},
            )? {
                writeln!(out, "{cue}")?;
                sounds.push(cue.to_string());
            }
            watch.observe(&mut game, world);
        }
        let verdicts = watch.verdicts();
        if verdicts.is_empty() {
            return Err("no judges to verify these options".into());
        }
        for v in &verdicts {
            writeln!(out, "{v}")?;
        }
        let judges: Vec<_> = verdicts.iter().map(evidence).collect();
        Ok(json!({"judges":judges, "hash":format!("{:016x}",game.state_hash()), "sounds":sounds}))
    }
}

pub(crate) fn file(session: &mut Session, text: &str, out: &mut String) -> Result<()> {
    if text.len() > 65536 {
        return Err("queue proposal exceeds 64 KiB".into());
    }
    let request: Value =
        serde_json::from_str(text).map_err(|e| format!("queue expects one JSON proposal: {e}"))?;
    let ticks = request["ticks"]
        .as_u64()
        .filter(|n| (1..=600).contains(n))
        .ok_or("a trial takes 1 to 600 ticks")?;
    let options = request["options"]
        .as_array()
        .filter(|a| (2..=8).contains(&a.len()))
        .ok_or("file 2 to 8 options together")?;
    if request.as_object().is_none_or(|o| o.len() != 2) {
        return Err("queue takes only ticks and options".into());
    }
    check_base(session)?;
    let base = session.store.world();
    let mut trial = Trial {
        checkpoint: session.kernel.checkpoint(),
        base,
        inputs: &session.options.inputs,
        dialogue: session.dialogue.as_ref(),
        ticks,
        rules: session
            .options
            .rules
            .as_ref()
            .map(|dir| {
                let work = std::env::temp_dir().join(format!("eng-options-{}", std::process::id()));
                script::RuleDir::open(dir, &work)
            })
            .transpose()?,
    };
    writeln!(out, "baseline tick {}", session.kernel.tick())?;
    let before = trial.run(base, out)?;
    let mut names = BTreeSet::new();
    let mut unique = BTreeSet::new();
    let mut choices = Vec::new();
    for (index, option) in options.iter().enumerate() {
        let name = option["name"]
            .as_str()
            .map(str::trim)
            .filter(|s| {
                !s.is_empty() && s.chars().count() <= 160 && !s.chars().any(char::is_control)
            })
            .ok_or("give each option a one-line name of at most 160 characters")?;
        if option
            .as_object()
            .is_none_or(|o| o.len() != 2 || !o.contains_key("set"))
        {
            return Err("each option takes only name and set".into());
        }
        if !names.insert(name) {
            return Err("give each option a distinct name".into());
        }
        let (world, changes) = session.store.proposal(&patched(base, &option["set"])?)?;
        let changes: Vec<_> = changes.iter().map(|c| c.to_string()).collect();
        if changes.is_empty() || !unique.insert(changes.clone()) {
            return Err("each option must make a different change".into());
        }
        writeln!(out, "option {} {name}", index + 1)?;
        for change in &changes {
            writeln!(out, "{change}")?;
        }
        let result = trial.run(&world, out)?;
        let judges = result["judges"].as_array().unwrap();
        if judges.iter().any(|v| v["pass"] != true)
            || before["judges"].as_array().unwrap().iter().any(|old| {
                !judges
                    .iter()
                    .any(|v| v["subject"] == old["subject"] && v["judge"] == old["judge"])
            })
        {
            return Err(format!(
                "option {} failed or removed a judge, nothing filed",
                index + 1
            )
            .into());
        }
        choices.push(json!({"name":name,"changes":changes,"result":result}));
    }
    check_base(session)?;
    let file = session.options.world.canonicalize()?;
    let path = review::relative(&file)?;
    let facts = json!({"world":path,"tick":session.kernel.tick(),"ticks":ticks,
        "hash":format!("{:016x}",session.kernel.state_hash()),"before":before,"options":choices});
    let (id, file) = review::file_options(&facts)?;
    writeln!(
        out,
        "queue {id}\nfile {}\n{} passing options, no edits applied",
        file.display(),
        options.len()
    )?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::{Input, InputLog, Kernel};

    #[test]
    fn tick_zero_fork_stays_unsettled() -> Result<()> {
        let world = store::parse_files(
            "1.body static\n1.shape box 6 .1 4\n1.position 0 -.05 0\n\
             2.body static\n2.shape box .3 .4 .5\n2.position 1 .2 0\n\
             value.fare 1\nworld.complete\n",
            "30.intent touch 1 2\n30.tolerance .001\n",
        )?;
        let mut option = world.clone();
        option.scene.values.insert("fare".into(), 2.);
        let inputs = InputLog::default();
        let mut start = Kernel::new(&world.scene);
        assert_eq!(start.checkpoint().restore()?.disturbed_at(), None);
        let mut fork = start.cold_fork();
        // An ordinary value change does not restart the settling interval.
        // The restored trial must reject all first 30 ticks and measure 31.
        for tick in 0..=30 {
            let checkpoint = fork.checkpoint();
            let mut restored = checkpoint.restore()?;
            assert_eq!(restored.disturbed_at(), Some(0));
            assert_eq!(restored.state_hash(), fork.state_hash());
            let mut trial = Trial {
                checkpoint,
                base: &world,
                inputs: &inputs,
                dialogue: None,
                rules: None,
                ticks: 1,
            };
            for candidate in [&world, &option] {
                let result = trial.run(candidate, &mut String::new())?;
                let judge = &result["judges"][0];
                assert_eq!(judge["pass"], tick == 30, "{tick}: {judge}");
                assert_eq!(judge["measured"], u64::from(tick == 30), "{tick}: {judge}");
            }
            fork.step(Input::default());
        }
        Ok(())
    }
}
