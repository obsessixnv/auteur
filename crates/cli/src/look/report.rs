use super::{Match, Review, brief::Brief, decode::Frames};
use judges::look::{Band, Frame, Summary, Swatch, VERSION};
use kernel::Result;
use std::fmt::Write;

pub(super) struct Files {
    pub rows: String,
    pub report: String,
    pub warnings: usize,
}

fn swatches(p: &[Swatch], areas: bool) -> String {
    p.iter()
        .map(|s| {
            if areas {
                format!("{} {:.1}%", s.hex(), s.share * 100.)
            } else {
                s.hex()
            }
        })
        .collect::<Vec<_>>()
        .join(" · ")
}

fn band(Band(a, b): Band) -> String {
    if a == b {
        format!("{a:.3}")
    } else {
        format!("{a:.3} to {b:.3}")
    }
}

fn average(values: impl Iterator<Item = f64>, count: usize) -> f64 {
    values.sum::<f64>() / count as f64
}

pub(super) fn write(
    film: &Frames,
    brief: &Brief,
    matches: &[Match],
    s: &Summary,
    review: Option<&Review>,
    key: &str,
) -> Result<Files> {
    let flags = super::orientation::warnings(film, brief, matches);
    let warnings = flags.iter().filter(|s| !s.is_empty()).count();
    let mut rows = String::from(
        "index\tmatch\ttotal\tpalette\texposure\tcontrast\tdetail\tcolour_distance\texposure_ev\tcontrast_range\tdetail_percent\tcolours\n",
    );
    for (i, (f, m)) in film.all.iter().zip(matches).enumerate() {
        let [p, e, c, d] = m.score.components;
        writeln!(
            rows,
            "{}\t{}\t{:.4}\t{p:.4}\t{e:.4}\t{c:.4}\t{d:.4}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{}",
            film.first + i,
            m.reference + 1,
            m.score.total,
            m.score.palette_distance,
            f.exposure,
            f.contrast,
            f.detail,
            swatches(&f.colours, true)
        )?;
    }
    if warnings > 0 {
        let header = "orientation".to_string();
        rows = rows
            .lines()
            .zip(std::iter::once(&header).chain(&flags))
            .map(|(line, flag)| format!("{line}\t{flag}\n"))
            .collect();
    }
    let n = film.all.len();
    let mut text = String::from("# Film comparison\n\n");
    if warnings > 0 {
        let first = flags.iter().position(|f| !f.is_empty()).unwrap();
        writeln!(
            text,
            "**Inspect orientation before using the score.** Found {warnings} suspect frames. Check {} {} first for a {}. See the orientation column in [frames.tsv](frames.tsv). The four measurements below can survive a reflection.\n",
            film.step,
            film.first + first,
            flags[first]
        )?;
    }
    if let Some(r) = review {
        let combined = 0.7 * s.measured + 3. * r.rating;
        writeln!(
            text,
            "**{combined:.2}/100** across {n} frames. Measurements contributed 70% and the written assessment contributed 30%.\n"
        )?;
        writeln!(
            text,
            "## Agent assessment · {:.2}/10\n\n{}\n",
            r.rating,
            r.text.trim()
        )?;
    } else {
        writeln!(
            text,
            "**Draft.** Measured {n} frames. The agent still needs to inspect the film and compare it with the brief.\n"
        )?;
    }
    writeln!(text, "## Measured resemblance · {:.2}/100\n", s.measured)?;
    writeln!(
        text,
        "The average was {:.2}. The weakest {} frames averaged {:.2} and carry 20% of this mark. See [all frame measurements](frames.tsv).\n",
        s.mean, s.tail_count, s.tail
    )?;
    let descriptors = ["Palette", "Exposure", "Contrast", "Fine detail"];
    let weights = [40., 20., 20., 20.];
    let components: [f64; 4] =
        std::array::from_fn(|i| average(matches.iter().map(|m| m.score.components[i]), n));
    let metric = |f: fn(&Frame) -> f64| average(film.all.iter().map(f), n);
    let metrics = [
        format!(
            "{:.4} Oklab distance",
            average(matches.iter().map(|m| m.score.palette_distance), n)
        ),
        format!("{:+.3} stops from middle grey", metric(|f| f.exposure)),
        format!("{:.3} luma range", metric(|f| f.contrast)),
        format!("{:.2}% high-frequency pixels", metric(|f| f.detail)),
    ];
    writeln!(
        text,
        "| Feature | Film mean | Average points | Available |\n| --- | --- | ---: | ---: |"
    )?;
    let losses: [f64; 4] = std::array::from_fn(|i| weights[i] * (1. - components[i] / 100.));
    for i in 0..4 {
        writeln!(
            text,
            "| {} | {} | {:.2} | {:.0} |",
            descriptors[i],
            metrics[i],
            weights[i] - losses[i],
            weights[i]
        )?;
    }
    let worst = &matches[s.worst];
    let largest = (0..4)
        .max_by(|&a, &b| losses[a].total_cmp(&losses[b]))
        .unwrap();
    if losses[largest] < 0.005 {
        writeln!(
            text,
            "\nAll measured features match within rounding. Composition and subject still require inspection.\n"
        )?;
    } else {
        writeln!(
            text,
            "\n{} cost the most, averaging {:.2} points below its maximum.\n",
            descriptors[largest], losses[largest]
        )?;
    }
    writeln!(
        text,
        "Inspect {} {} first. Its closest match was reference {} at {:.2}/100. The best match was {} {} at {:.2}/100.\n",
        film.step,
        film.first + s.worst,
        worst.reference + 1,
        worst.score.total,
        film.step,
        film.first + s.best,
        matches[s.best].score.total
    )?;
    writeln!(
        text,
        "Colours in the weakest frame were {}.\n",
        swatches(&film.all[s.worst].colours, true)
    )?;
    let title = if brief.written {
        "Written proposal"
    } else {
        "Reference pictures"
    };
    writeln!(text, "## {title}\n")?;
    for line in brief.description.trim().lines() {
        if line.trim().is_empty() {
            writeln!(text, ">")?;
        } else {
            writeln!(text, "> {}", line.trim_end())?;
        }
    }
    for (i, item) in brief.references.iter().enumerate() {
        let t = &item.target;
        let hits = matches.iter().filter(|m| m.reference == i).count();
        let name = item.name.replace(['\n', '\r', '`'], " ");
        writeln!(
            text,
            "\n### {} · `{}`\n\nClosest on {hits} of {n} frames. Exposure {} stops, contrast {}, fine detail {} percent.\n",
            i + 1,
            name,
            band(t.exposure),
            band(t.contrast),
            band(t.detail)
        )?;
        writeln!(text, "{}", swatches(&t.colours, !brief.written))?;
    }
    writeln!(
        text,
        "\nMethod `{VERSION}` samples the whole picture at 256 × 144. The exposure uses mean linear luminance. Contrast uses the 5th and 95th percentiles. Fine detail counts pixels at least nine luma levels from their four neighbours’ mean. A mark measures resemblance and carries no director approval.\n\nInput fingerprint `{key}`"
    )?;
    Ok(Files {
        rows,
        report: text,
        warnings,
    })
}
