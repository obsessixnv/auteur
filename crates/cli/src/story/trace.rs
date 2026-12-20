//! A state hash cannot attest to a camera, caption or cue. Expose all
//! three, plus the input that produced this frame and measured body poses.
use kernel::{BodyKind, Kernel, Result, View};
use script::Sound;
use std::{fmt::Write as _, fs::File, io::Write as _};

type Pose = ([f32; 3], [f32; 4]);

#[derive(Default)]
struct Watch {
    values: Vec<String>,
    bodies: Vec<u64>,
}

pub(crate) struct Trace {
    file: File,
    watch: Option<Watch>,
    physics: bool,
    details: bool,
    interface: bool,
    layout: bool,
    coverage: bool,
    story: bool,
    mounted: bool,
    // Output compression only. The first frame of a window or level is complete.
    statics: Option<std::collections::BTreeMap<u64, Pose>>,
}

pub(crate) struct LevelFrame<'a> {
    pub lights: &'a store::lighting::Lighting,
    pub tick: u64,
    pub name: &'a str,
    pub hash: u64,
    pub event: &'a str,
    pub answer: Option<(&'a str, usize)>,
    pub raw: &'a kernel::Input,
}

impl Trace {
    pub fn create(path: &str, dialogue: bool) -> Result<Self> {
        Self::open(path, dialogue, false, None, false, None)
    }

    pub fn levels(path: &str, details: Option<&str>, physics: bool) -> Result<Self> {
        Self::open(path, true, true, details, physics, None)
    }

    /// An absent body or value is omitted on that picture. A static body
    /// is sampled in full, even if it did not move since the last picture.
    pub fn watched(path: &str, selection: &str, mode: Option<&str>) -> Result<Self> {
        let mut watch = Watch::default();
        let checks = mode == Some("checks");
        if selection != "-" {
            for name in selection.split(',') {
                if checks {
                    if watch.values.len() == 64 || name.starts_with("body:") {
                        return Err(
                            "--watch with --details checks accepts up to 64 values and no bodies"
                                .into(),
                        );
                    }
                } else if watch.values.len() + watch.bodies.len() == 24 {
                    return Err("--watch accepts at most 24 values and bodies in total".into());
                }
                if let Some(raw) = name.strip_prefix("body:") {
                    let id = raw
                        .parse::<u64>()
                        .ok()
                        .filter(|id| id.to_string() == raw && !watch.bodies.contains(id))
                        .ok_or("--watch needs distinct body:ID entries with decimal IDs")?;
                    watch.bodies.push(id);
                } else {
                    if name.len() > 63
                        || !kernel::is_name(name)
                        || watch.values.iter().any(|k| k == name)
                    {
                        return Err("--watch needs distinct value names of up to 63 characters, body:ID, or - for inputs alone".into());
                    }
                    watch.values.push(name.to_owned());
                }
            }
        }
        Self::open(path, true, true, mode, false, Some(watch))
    }

    fn open(
        path: &str,
        dialogue: bool,
        levels: bool,
        mode: Option<&str>,
        physics: bool,
        watch: Option<Watch>,
    ) -> Result<Self> {
        let mut file = File::create(path)?;
        let extra = if dialogue {
            "\tdialogue\tselected\tvalues"
        } else {
            ""
        };
        let campaign = if levels {
            "\tlevel\tlocal\tstate\tevent\traw"
        } else {
            ""
        };
        let details = mode.is_some();
        let mounted = mode == Some("mounted");
        let spatial = mode == Some("spatial") || mounted;
        let story = mode == Some("story");
        let coverage = mode == Some("coverage");
        let layout = coverage || mode == Some("layout");
        let interface = spatial || story || layout || matches!(mode, Some("interface" | "checks"));
        let suffix = if interface {
            "\tcontacts\toutcome\tcontrols\tclipped"
        } else if details {
            "\tcontacts\toutcome"
        } else {
            ""
        };
        let poses = if mounted {
            "\tstatic_updates\tmounts\tstretch\tpanels"
        } else if spatial {
            "\tstatic_updates"
        } else if coverage {
            "\tlayout\tstatic_centers"
        } else if layout {
            "\tlayout"
        } else if story {
            "\tanswer"
        } else {
            ""
        };
        let metrics = if physics { "\tphysics" } else { "" };
        if let Some(keys) = &watch {
            let events = if details { "\tevent\tsounds" } else { "" };
            let report = if interface { "\tsubtitle" } else { "" };
            let columns = if interface { suffix } else { "" };
            let poses = if keys.bodies.is_empty() {
                ""
            } else {
                "\tposes"
            };
            writeln!(
                file,
                "tick\thash\tlevel\tlocal\traw\tvalues{events}{report}{columns}{poses}"
            )?;
        } else {
            writeln!(
                file,
                "tick\thash\tview\tsubtitle\tsounds\tinput\tbodies{extra}{campaign}{suffix}{poses}{metrics}"
            )?;
        }
        Ok(Self {
            file,
            watch,
            physics,
            details,
            interface,
            layout,
            coverage,
            story,
            mounted,
            statics: spatial.then(Default::default),
        })
    }

    // Full and selected traces must apply the same caption and contact rules.
    fn observations(&self, kernel: &mut Kernel, line: &mut String) -> Result<()> {
        if self.details {
            line.push('\t');
            let mut separator = "";
            for (a, b) in kernel.touching() {
                write!(line, "{separator}{a}:{b}")?;
                separator = " ";
            }
            line.push('\t');
            if let Some(result) = &kernel.structure().outcome {
                write!(line, "{} {}", result.result, result.score)?;
            }
        }
        if self.interface {
            // Report the renderer's capacity without copying a player's typed text.
            let controls = &kernel.structure().controls;
            line.push('\t');
            for (i, name) in controls.keys().enumerate() {
                if i > 0 {
                    line.push(' ');
                }
                line.push_str(name);
            }
            line.push('\t');
            let mut separator = "";
            for (name, control) in controls {
                if let Some((length, fits)) = render::clipped_caption(control) {
                    write!(line, "{separator}{name}:{length}:{fits}")?;
                    separator = " ";
                }
            }
        }
        Ok(())
    }

    pub fn write(
        &mut self,
        kernel: &mut Kernel,
        view: &View,
        subtitle: &str,
        cues: &[Sound],
        dialogue: Option<&store::dialogue::Dialogue>,
    ) -> Result<()> {
        self.frame(kernel, view, subtitle, cues, dialogue, None)
    }

    pub fn frame(
        &mut self,
        kernel: &mut Kernel,
        view: &View,
        subtitle: &str,
        cues: &[Sound],
        dialogue: Option<&store::dialogue::Dialogue>,
        level: Option<LevelFrame<'_>>,
    ) -> Result<()> {
        let local = kernel.tick();
        let tick = level.as_ref().map_or(local, |f| f.tick);
        let names = || {
            cues.iter()
                .map(|n| match n.output {
                    script::Output::Once => n.name.clone(),
                    _ => format!("[{n}]"),
                })
                .collect::<Vec<_>>()
                .join(" ")
        };
        if let Some(keys) = &self.watch {
            // The journey already hashed this picture. Only query poses
            // when requested. Dynamic positions must come from physics.
            let info = level.as_ref().ok_or("--watch requires a campaign")?;
            let mut line = format!(
                "{tick}\t{:016x}\t{}\t{local}\t{}\t",
                info.hash,
                info.name,
                info.raw.to_text()
            );
            let values = &kernel.structure().values;
            let mut space = "";
            for key in &keys.values {
                if let Some(value) = values.get(key) {
                    write!(line, "{space}{key}={value}")?;
                    space = " ";
                }
            }
            if self.details {
                write!(line, "\t{}\t{}", info.event, names())?;
            }
            if self.interface {
                write!(line, "\t{subtitle}")?;
                self.observations(kernel, &mut line)?;
            }
            if !keys.bodies.is_empty() {
                line.push('\t');
                let poses = kernel.bodies();
                let mut space = "";
                for id in &keys.bodies {
                    if let Ok(i) = poses.binary_search_by_key(id, |p| p.id) {
                        let [x, y, z] = poses[i].position;
                        let [a, b, c, d] = poses[i].rotation;
                        write!(line, "{space}{id} {x} {y} {z} {a} {b} {c} {d}")?;
                        space = " ";
                    }
                }
            }
            writeln!(self.file, "{line}")?;
            return Ok(());
        }
        let bodies = kernel.bodies();
        let scene = kernel.structure();
        let state = scene.frame_hash_at(&bodies, local);
        let hash = level.as_ref().map_or(state, |f| f.hash);
        let [x, y, z] = view.position;
        let [a, b, c] = view.target;
        let names = names();
        let mut line = format!(
            "{tick}\t{hash:016x}\t{} {x} {y} {z} {a} {b} {c} {}\t{subtitle}\t{names}\t{}\t",
            view.id,
            view.fov,
            kernel.last_input().to_text()
        );
        let mut space = "";
        let mut updates = String::new();
        if local == 0
            && let Some(previous) = &mut self.statics
        {
            previous.clear();
        }
        for body in &bodies {
            let i = scene
                .bodies
                .binary_search_by_key(&body.id, |b| b.id)
                .map_err(|_| format!("missing body {} in trace", body.id))?;
            if scene.bodies[i].kind == BodyKind::Static {
                if self.coverage {
                    // A removed static must disappear on that same picture.
                    let [x, y, z] = body.position;
                    write!(updates, " {} {x} {y} {z}", body.id)?;
                }
                if let Some(previous) = &mut self.statics {
                    let pose = (body.position, body.rotation);
                    if previous.insert(body.id, pose) != Some(pose) {
                        let [x, y, z] = body.position;
                        let [qx, qy, qz, qw] = body.rotation;
                        write!(updates, " {} {x} {y} {z} {qx} {qy} {qz} {qw}", body.id)?;
                    }
                }
                continue;
            }
            let [x, y, z] = body.position;
            let [qx, qy, qz, qw] = body.rotation;
            write!(line, "{space}{} {x} {y} {z} {qx} {qy} {qz} {qw}", body.id)?;
            space = " ";
        }
        if dialogue.is_some() || level.is_some() {
            let node = dialogue
                .and_then(|script| script.name(scene))
                .unwrap_or("-");
            let selection = dialogue.map_or(0.0, |script| script.cursor(scene)[1]);
            write!(line, "\t{node}\t{selection}\t")?;
            for (i, (key, value)) in scene.values.iter().enumerate() {
                if i > 0 {
                    line.push(' ');
                }
                write!(line, "{key}={value}")?;
            }
        }
        if let Some(info) = &level {
            write!(
                line,
                "\t{}\t{local}\t{state:016x}\t{}\t{}",
                info.name,
                info.event,
                info.raw.to_text()
            )?;
        }
        self.observations(kernel, &mut line)?;
        if self.layout {
            line.push('\t');
            let mut separator = "";
            for (name, control) in &kernel.structure().controls {
                let [x, y, w, h] = control.rect;
                // Observe button captions only. Never copy a field's text or prompt.
                let caption = if control.text.is_some() {
                    "field".to_string()
                } else {
                    kernel::interface::encode(&control.label)
                };
                write!(
                    line,
                    "{separator}{name}:{}:{x}:{y}:{w}:{h}:{}:{}:{caption}",
                    control.player,
                    u8::from(control.hovered),
                    u8::from(control.active)
                )?;
                separator = " ";
            }
        }
        if self.statics.is_some() || self.coverage {
            line.push('\t');
            line.push_str(updates.trim_start());
        }
        if self.mounted {
            line.push('\t');
            let mut separator = "";
            let mut stretch = String::new();
            let values = &kernel.structure().values;
            let lighting = level
                .as_ref()
                .ok_or("mounted parts require a level")?
                .lights;
            for (id, mount) in &lighting.mounts {
                if let Some(pose) = render::part_pose(mount, &bodies, values) {
                    let [x, y, z] = pose.position;
                    let [qx, qy, qz, qw] = pose.rotation;
                    write!(line, "{separator}{id} {x} {y} {z} {qx} {qy} {qz} {qw}")?;
                    separator = " ";
                    if mount.span.is_some() {
                        write!(stretch, " {id}={}", pose.scale_z)?;
                    }
                }
            }
            line.push('\t');
            line.push_str(stretch.trim_start());
            line.push('\t');
            let mut quads = Vec::new();
            let mut separator = "";
            for (id, panel) in &lighting.panels {
                panel.draw(values, |q| quads.push(q));
                for q in quads.drain(..) {
                    let [x, y, w, h] = q.rect;
                    let [u, v, a, b] = q.crop;
                    write!(
                        line,
                        "{separator}{id} {x} {y} {w} {h} {u} {v} {a} {b} {}",
                        q.opacity
                    )?;
                    separator = " ";
                }
            }
        }
        if self.story {
            line.push('\t');
            if let Some((stage, source)) = level.and_then(|frame| frame.answer) {
                write!(line, "{stage}:{source}")?;
            }
        }
        if self.physics {
            line.push('\t');
            let mut separator = "";
            for peak in judges::physics::peaks(kernel.structure(), &bodies)? {
                write!(
                    line,
                    "{separator}{}:{}:{}",
                    peak.count, peak.subject, peak.value
                )?;
                separator = " ";
            }
        }
        writeln!(self.file, "{line}")?;
        Ok(())
    }
}
