//! Optional evidence from a single successful transaction.
use super::Rules;
use kernel::Result;

/// Commands proposed by one rule in its original call order. The transaction
/// may combine requests, for instance by summing pushes on a body.
#[derive(Debug, PartialEq)]
pub struct RuleRequests {
    pub name: String,
    pub commands: Vec<String>,
}

impl Rules {
    /// Capture the next call only. A failed transaction yields no observations.
    pub fn observe_next(&mut self) {
        self.last = None;
        self.observe = true;
    }

    /// Take the observed groups before running another tick.
    pub fn take_requests(&mut self) -> Option<Vec<RuleRequests>> {
        self.last.take()
    }
}

pub(super) fn split(names: &[String], counts: &str, commands: &str) -> Result<Vec<RuleRequests>> {
    let mut ends = counts.split_whitespace();
    let mut lines = commands.lines();
    let mut start = 0;
    let mut groups = Vec::with_capacity(names.len());
    for name in names {
        let end: usize = ends.next().ok_or("missing rule boundary")?.parse()?;
        let count = end.checked_sub(start).ok_or("unordered rule boundaries")?;
        let commands: Vec<_> = lines.by_ref().take(count).map(str::to_owned).collect();
        if commands.len() != count {
            return Err("rule boundary past end of commands".into());
        }
        groups.push(RuleRequests {
            name: name.clone(),
            commands,
        });
        start = end;
    }
    if ends.next().is_some() || lines.next().is_some() {
        return Err("unmatched rule boundaries or commands".into());
    }
    Ok(groups)
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::{Input, Kernel, Scene};

    #[test]
    fn observing_is_one_shot_ordered_and_transactional() {
        let files = [(
            "roles.js".to_string(),
            r#"
          function chime(w) { w.sound("bell"); }
          rule("right", w => { chime(w); w.report("won", 2); });
          rule("empty", w => {});
          rule("left", w => { chime(w); });
        "#
            .to_string(),
        )];
        let mut rules = Rules::load(&files).unwrap();
        let mut k = Kernel::new(&Scene::default());
        let before = k.state_hash();
        rules.observe_next();
        assert!(
            rules
                .run_with_sounds(&mut k, &Input::default(), |_| false)
                .is_err()
        );
        assert_eq!(k.state_hash(), before);
        assert!(rules.take_requests().is_none());
        let mut ordinary = Kernel::new(&Scene::default());
        let plain = rules
            .run_with_sounds(&mut ordinary, &Input::default(), |_| true)
            .unwrap();
        assert!(rules.take_requests().is_none());
        rules.observe_next();
        let captured = rules
            .run_with_sounds(&mut k, &Input::default(), |_| true)
            .unwrap();
        assert_eq!(captured, plain);
        assert_eq!(k.state_hash(), ordinary.state_hash());
        let rows = rules.take_requests().unwrap();
        assert_eq!(
            rows.iter().map(|r| r.name.as_str()).collect::<Vec<_>>(),
            ["empty", "left", "right"]
        );
        assert!(rows[0].commands.is_empty());
        assert_eq!(rows[1].commands, ["sound bell"]);
        assert_eq!(rows[2].commands, ["sound bell", "report won 2"]);
        assert!(rules.take_requests().is_none());
    }

    #[test]
    fn incomplete_groups_cannot_be_published() {
        for counts in ["1", "1 0", "0 0", "0 2", "0 1 1", "0 -1"] {
            assert!(split(&["a".into(), "b".into()], counts, "stop 3").is_err());
        }
    }
}
