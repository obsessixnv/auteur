//! One format for display text. A consumer chooses its own font and limits.
use kernel::{Result, is_name};
use std::collections::BTreeMap;

pub(crate) fn content(text: &str) -> impl Iterator<Item = (usize, &str)> {
    text.lines().enumerate().filter_map(|(i, line)| {
        let line = line.trim();
        (!line.is_empty() && !line.starts_with('#')).then_some((i + 1, line))
    })
}

/// Read `key Display text` entries. Only a full line starting with `#`
/// is a comment. Interior spaces and punctuation belong to the text.
pub(crate) fn parse(
    text: &str,
    max_chars: usize,
    supported: impl Fn(char) -> bool,
    alphabet: &str,
) -> Result<BTreeMap<String, String>> {
    let mut strings = BTreeMap::new();
    for (n, line) in content(text) {
        let (key, value) = line
            .split_once(char::is_whitespace)
            .ok_or_else(|| format!("line {n}: expected a key followed by display text"))?;
        if !is_name(key) {
            return Err(format!("line {n}: invalid string key `{key}`").into());
        }
        let value = value.trim_start();
        if let Some(c) = value.chars().find(|&c| !supported(c)) {
            return Err(
                format!("line {n}: `{key}` needs {alphabet} text, cannot show {c:?}").into(),
            );
        }
        if value.chars().count() > max_chars {
            return Err(format!("line {n}: `{key}` exceeds {max_chars} characters").into());
        }
        if strings.insert(key.to_owned(), value.to_owned()).is_some() {
            return Err(format!("line {n}: duplicate string key `{key}`").into());
        }
    }
    Ok(strings)
}
