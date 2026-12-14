//! A state hash cannot attest to a camera, caption or cue. Expose all
//! three, plus the input that produced this frame and measured body poses.
use kernel::{BodyKind, Kernel, Result, View};
use script::Sound;
use std::{fmt::Write as _, fs::File, io::Write as _};

pub(super) struct Trace(File);

impl Trace {
    pub fn create(path: &str, dialogue: bool) -> Result<Self> {
        let mut file = File::create(path)?;
        let extra = if dialogue {
            "\tdialogue\tselected\tvalues"
        } else {
            ""
        };
        writeln!(
            file,
            "tick\thash\tview\tsubtitle\tsounds\tinput\tbodies{extra}"
        )?;
        Ok(Self(file))
    }

    pub fn write(
        &mut self,
        kernel: &mut Kernel,
        view: &View,
        subtitle: &str,
        cues: &[Sound],
        dialogue: Option<&store::dialogue::Dialogue>,
    ) -> Result<()> {
        let tick = kernel.tick();
        let bodies = kernel.bodies();
        let scene = kernel.structure();
        let hash = scene.frame_hash_at(&bodies, tick);
        let [x, y, z] = view.position;
        let [a, b, c] = view.target;
        let names = cues
            .iter()
            .map(|n| match n.output {
                script::Output::Once => n.name.clone(),
                _ => format!("[{n}]"),
            })
            .collect::<Vec<_>>()
            .join(" ");
        let mut line = format!(
            "{tick}\t{hash:016x}\t{} {x} {y} {z} {a} {b} {c} {}\t{subtitle}\t{names}\t{}\t",
            view.id,
            view.fov,
            kernel.last_input().to_text()
        );
        let mut space = "";
        for body in bodies {
            let i = scene
                .bodies
                .binary_search_by_key(&body.id, |b| b.id)
                .map_err(|_| format!("missing body {} in trace", body.id))?;
            if scene.bodies[i].kind == BodyKind::Static {
                continue;
            }
            let [x, y, z] = body.position;
            let [qx, qy, qz, qw] = body.rotation;
            write!(line, "{space}{} {x} {y} {z} {qx} {qy} {qz} {qw}", body.id)?;
            space = " ";
        }
        if let Some(script) = dialogue {
            let node = script.name(scene).unwrap_or("-");
            let [_, selection] = script.cursor(scene);
            write!(line, "\t{node}\t{selection}\t")?;
            for (i, (key, value)) in scene.values.iter().enumerate() {
                if i > 0 {
                    line.push(' ');
                }
                write!(line, "{key}={value}")?;
            }
        }
        writeln!(self.0, "{line}")?;
        Ok(())
    }
}
