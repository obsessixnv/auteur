//! Offline comparison of completed film frames and a look folder.
mod brief;
mod decode;
mod orientation;
mod report;
use super::Args;
use judges::look::{self, Score};
use kernel::{Fnv64, Result};
use std::{fs, path::Path};

struct Match {
    reference: usize,
    score: Score,
}

struct Review {
    rating: f64,
    text: String,
}

impl Review {
    fn parse(input: &str, key: &str) -> Result<Self> {
        let mut lines = input.lines();
        if lines.next().and_then(|s| s.strip_prefix("for ")) != Some(key) {
            return Err(format!("review is for a different film or reference, inspect the current frames and write a review for {key}").into());
        }
        let rating = lines
            .next()
            .and_then(|s| s.strip_prefix("rating "))
            .and_then(|s| s.parse::<f64>().ok())
            .filter(|s| (0.0..=10.).contains(s))
            .ok_or("review line two needs rating 0 to 10")?;
        let text = lines.collect::<Vec<_>>().join("\n");
        // A filename or punctuation alone is no explanation. This only
        // checks the form of a review. Its judgement still needs a reader.
        let words = text
            .split(|c: char| !c.is_alphabetic())
            .filter(|s| s.chars().count() > 1)
            .map(str::to_lowercase)
            .collect::<std::collections::BTreeSet<_>>();
        if words.len() < 3 {
            return Err(
                "review needs a written comparison with reasons in at least three distinct words"
                    .into(),
            );
        }
        Ok(Self { rating, text })
    }
}

fn save(out: &Path, name: &str, text: &str) -> Result<()> {
    let dst = out.join(name);
    if fs::symlink_metadata(&dst).is_ok_and(|f| !f.is_file()) {
        return Err(format!("refusing to overwrite {}", dst.display()).into());
    }
    fs::write(dst, text)?;
    Ok(())
}

pub(super) fn judge(args: &Args) -> Result<()> {
    args.allow(&["against", "review", "out"])?;
    let dir = Path::new(args.opt("against").unwrap_or("docs/look"));
    let out = Path::new(args.req("out")?);
    let mut hash = Fnv64::new();
    hash.write(look::VERSION.as_bytes());
    let brief = brief::load(dir, &mut hash)?;
    let file = args.file()?;
    let film = decode::decode(&file, &mut hash)?;
    let key = format!("{:016x}", hash.finish());
    let review = args
        .opt("review")
        .map(|path| Review::parse(&fs::read_to_string(path)?, &key))
        .transpose()?;
    let matches = film
        .all
        .iter()
        .map(|f| {
            brief
                .references
                .iter()
                .enumerate()
                .map(|(i, r)| Match {
                    reference: i,
                    score: r.target.compare(f),
                })
                .reduce(|a, b| if a.score.total >= b.score.total { a } else { b })
                .unwrap()
        })
        .collect::<Vec<_>>();
    let scores = matches.iter().map(|m| m.score).collect::<Vec<_>>();
    let totals = look::summarize(&scores)?;
    let result = report::write(&film, &brief, &matches, &totals, review.as_ref(), &key)?;
    let combined = review.map(|r| 0.7 * totals.measured + 3. * r.rating);
    fs::create_dir_all(out)?;
    save(out, "frames.tsv", &result.rows)?;
    save(out, "report.md", &result.report)?;
    println!(
        "look {key} frames {} references {} measured {:.2} worst {} {} score {:.2}",
        matches.len(),
        brief.references.len(),
        totals.measured,
        film.step,
        film.first + totals.worst,
        scores[totals.worst].total
    );
    if result.warnings > 0 {
        println!(
            "inspect {} possible orientation errors in frames.tsv before accepting the comparison",
            result.warnings
        );
    }
    if let Some(total) = combined {
        println!("combined {total:.2} of 100, includes the written assessment");
    } else {
        println!("measurements only, compare the pictures and add --review");
    }
    println!("{}", out.join("report.md").display());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_review_must_match_the_film_and_include_reasons() {
        for seed in 0..20 {
            let key = format!("{seed:016x}");
            let record = format!("for {key}\nrating 6.5\nCooler shadows bury the silhouette.");
            assert_eq!(Review::parse(&record, &key).unwrap().rating, 6.5);
            assert!(Review::parse(&record, &format!("{:016x}", seed + 1)).is_err());
            for bad in ["12", "nan", "NaN", "-1", "zero"] {
                assert!(Review::parse(&record.replace("6.5", bad), &key).is_err());
            }
            assert!(Review::parse(&format!("for {key}\nrating 7\n\n"), &key).is_err());
            for empty in [
                ".", "0", "✓", "OK", "ok OK ok", "n/a", "a b c", "?", "+++", "todo",
            ] {
                assert!(Review::parse(&format!("for {key}\nrating 10\n{empty}"), &key).is_err());
            }
        }
    }
}
