//! Examine the geometry between a recorded camera and a subject. The
//! kernel still runs every tick, including the unsampled ones.
use crate::{Args, Session, levels::Journey, raycast::point};
use kernel::{Kernel, Result, View};
use render::framing::Framing;
use std::{
    fs::File,
    io::{BufWriter, Write},
    ops::RangeInclusive,
};

const LIMIT: u64 = 216_000;

struct Probe<'a> {
    first: u64,
    last: u64,
    stride: u64,
    focus: Option<(u64, [f32; 3])>,
    owners: RangeInclusive<u64>,
    reach: f32,
    margin: f32,
    lens_height: Option<u32>,
    window: RangeInclusive<u64>,
    when: Option<&'a str>,
}

impl<'a> Probe<'a> {
    fn new(args: &'a Args) -> Result<Self> {
        args.unique()?;
        args.allow(&[
            "from",
            "rules",
            "levels",
            "inputs",
            "ticks",
            "out",
            "target",
            "reach",
            "margin",
            "lens-height",
            "window",
            "only",
            "when-zero",
            "stride",
        ])?;
        let first = args.opt("from").map_or(Ok(0), |_| args.num("from"))?;
        let last = first.saturating_add(args.num("ticks")?);
        let stride = args.opt("stride").map_or(Ok(1), |_| args.num("stride"))?;
        if last > LIMIT || !(1..=LIMIT).contains(&stride) {
            return Err(
                "framing requires --from plus --ticks <=216000 and --stride 1..216000".into(),
            );
        }
        let focus = match args.opt("target").unwrap_or("look") {
            "look" => None,
            s => {
                let body = s
                    .strip_prefix("body:")
                    .ok_or("expected look or body:ID@x,y,z")?;
                let (id, offset) = body.split_once('@').unwrap_or((body, "0,0,0"));
                Some((id.parse()?, point(offset)?))
            }
        };
        let mut owners = 0..=u64::MAX;
        if let Some(ids) = args.opt("only") {
            let (lo, hi) = ids.split_once(':').ok_or("--only takes LOW:HIGH")?;
            owners = lo.parse()?..=hi.parse()?;
            if owners.is_empty() {
                return Err("--only requires LOW <= HIGH".into());
            }
        }
        let reach = args.opt("reach").unwrap_or("5").parse::<f32>()?;
        let margin = args.opt("margin").unwrap_or("0.24").parse::<f32>()?;
        if !(0.1..=10000.).contains(&reach) || !(0.0..=10000.).contains(&margin) {
            return Err("expected --reach 0.1..10000 and --margin 0..10000 metres".into());
        }
        let when = args.opt("when-zero");
        let window = if let Some(text) = args.opt("window") {
            let (lo, hi) = text.split_once(':').ok_or("--window takes FIRST:LAST")?;
            let lo = lo.parse::<u64>()?;
            let hi = hi.parse::<u64>()?;
            if lo < first || lo > hi || hi > last {
                return Err("framing window must be inside the replay interval".into());
            }
            lo..=hi
        } else {
            first..=last
        };
        let lens_height = args.opt("lens-height").map(str::parse::<u32>).transpose()?;
        if lens_height.is_some_and(|h| !(1..=16384).contains(&h)) {
            return Err("--lens-height requires a height of 1..16384 pixels".into());
        }
        Ok(Self {
            first,
            last,
            stride,
            focus,
            owners,
            reach,
            margin,
            lens_height,
            window,
            when,
        })
    }

    fn includes(&self, tick: u64) -> bool {
        (tick - self.first).is_multiple_of(self.stride) || tick == self.last
    }

    fn index(&self, world: &store::World) -> Framing {
        Framing::new(world, |id| {
            self.owners.contains(&id) && self.focus.is_none_or(|(subject, _)| subject != id)
        })
    }

    fn sample(
        &self,
        out: &mut impl Write,
        frame: Snapshot<'_>,
        kernel: &mut Kernel,
    ) -> Result<bool> {
        let Snapshot {
            tick,
            hash,
            level,
            view,
            index,
        } = frame;
        let [x, y, z] = view.position;
        let [a, b, c] = view.target;
        write!(
            out,
            "{tick}\t{hash:016x}\t{level}\t{}\t{}\t{x}\t{y}\t{z}\t{a}\t{b}\t{c}\t{}\t{}",
            kernel.tick(),
            view.id,
            view.fov,
            index.parts()
        )?;
        // A campaign subject may only exist in one chapter. Outside the
        // requested shot still report the hash, without resolving the
        // target or looking up a scene-local filter.
        let skip = if !self.window.contains(&tick) {
            true
        } else if let Some(key) = self.when {
            *kernel
                .structure()
                .values
                .get(key)
                .ok_or_else(|| format!("missing value {key} at tick {tick}"))?
                != 0.
        } else {
            false
        };
        if skip {
            writeln!(
                out,
                "\tskip\t-\t-\t-{}",
                if self.lens_height.is_some() {
                    "\t-\t-\t-\t-"
                } else {
                    ""
                }
            )?;
            return Ok(false);
        }
        let poses = kernel.bodies();
        let target = match self.focus {
            Some((id, local)) => poses
                .iter()
                .find(|p| p.id == id)
                .ok_or_else(|| format!("target body {id} absent at tick {tick}"))?
                .world_point(local),
            None => view.target,
        };
        let coverage = index.sample(
            &view,
            &poses,
            &kernel.structure().values,
            target,
            self.reach,
            self.margin,
        );
        let state = if coverage.sampled != 0 {
            "sample"
        } else {
            "outside"
        };
        if let Some([u, v]) = coverage.screen {
            write!(out, "\t{state}\t{u}\t{v}\t")?;
        } else {
            write!(out, "\t{state}\t-\t-\t")?;
        }
        for (i, crossing) in coverage.hits.iter().enumerate() {
            if i > 0 {
                write!(out, ",")?;
            }
            if let Some(hit) = crossing {
                write!(out, "{}:{}", hit.id, hit.distance)?;
            } else if coverage.sampled & (1 << i) == 0 {
                write!(out, "-")?;
            } else {
                write!(out, ".")?;
            }
        }
        if let Some(height) = self.lens_height {
            if let Some([depth, focus, pupil, blur]) =
                index.optics(&view, &kernel.structure().values, &coverage, height)
            {
                write!(out, "\t{depth}\t{focus}\t{pupil}\t{blur}")?;
            } else {
                write!(out, "\t-\t-\t-\t-")?;
            }
        }
        writeln!(out)?;
        Ok(true)
    }
}

struct Snapshot<'a> {
    tick: u64,
    hash: u64,
    level: &'a str,
    view: View,
    index: &'a Framing,
}

pub(super) fn run(args: &Args) -> Result<()> {
    let probe = Probe::new(args)?;
    let mut out = BufWriter::new(File::create_new(args.req("out")?)?);
    writeln!(
        out,
        "tick\thash\tlevel\tlocal\tview\tx\ty\tz\ttx\tty\ttz\tfov\tparts\tstate\tu\tv\trays{}",
        if probe.lens_height.is_some() {
            "\tdepth_m\tfocus_m\tpupil_mm\tblur_px"
        } else {
            ""
        }
    )?;
    let mut seen = false;
    if args.opt("levels").is_some() {
        let (mut game, _) = Journey::open(args)?;
        let mut level = game.level().name.clone();
        let mut index = probe.index(&game.level().world);
        loop {
            let tick = game.now;
            if probe.includes(tick) {
                if game.level().name != level {
                    level.clone_from(&game.level().name);
                    index = probe.index(&game.level().world);
                }
                let frame = Snapshot {
                    tick,
                    hash: game.hash,
                    level: &level,
                    view: game.view()?,
                    index: &index,
                };
                seen |= probe.sample(&mut out, frame, &mut game.session.kernel)?;
            }
            if tick == probe.last {
                break;
            }
            game.advance(game.input())?;
        }
    } else {
        let world = store::load(&args.file()?)?;
        let index = probe.index(&world);
        let mut session = Session::new(Kernel::new(&world.scene), args, Some(world.sounds))?;
        session.steps(probe.first)?;
        for tick in probe.first..=probe.last {
            if probe.includes(tick) {
                let view = session
                    .kernel
                    .structure()
                    .views
                    .first()
                    .ok_or("no camera in scene")?
                    .clone();
                let frame = Snapshot {
                    tick,
                    hash: session.kernel.state_hash(),
                    level: "-",
                    view,
                    index: &index,
                };
                seen |= probe.sample(&mut out, frame, &mut session.kernel)?;
            }
            if tick < probe.last {
                session.step()?;
            }
        }
    }
    out.flush()?;
    if !seen {
        return Err("no matching views in this interval".into());
    }
    Ok(())
}
