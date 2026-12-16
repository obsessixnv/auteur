//! A moving part drawn in a body's local frame. Only the parent is physical.
use crate::{
    format::{Fields, nums, vec3},
    lighting::Appearance,
    model::Model,
};
use kernel::Result;
use std::{collections::BTreeMap, sync::Arc};

pub(crate) const FIELDS: &[&str] = &[
    "mount", "position", "slide", "rotate", "show", "model", "light", "emission", "unlit", "flow",
];

#[derive(Clone, Debug, PartialEq)]
pub struct Drive {
    pub axis: [f32; 3],
    pub value: String,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Mount {
    pub parent: u64,
    pub position: [f32; 3],
    pub slide: Vec<Drive>,
    pub rotate: Vec<Drive>,
    pub show: Option<String>,
    pub model: Arc<Model>,
    pub appearance: Appearance,
}

const AXES: [(&str, [f32; 3]); 6] = [
    ("x", [1., 0., 0.]),
    ("-x", [-1., 0., 0.]),
    ("y", [0., 1., 0.]),
    ("-y", [0., -1., 0.]),
    ("z", [0., 0., 1.]),
    ("-z", [0., 0., -1.]),
];

impl Mount {
    pub(crate) fn parse(
        id: u64,
        parent: (&str, usize),
        mut fields: Fields,
        model: Arc<Model>,
        values: &BTreeMap<String, f64>,
    ) -> Result<Self> {
        let (body, n) = parent;
        let parent = body
            .parse()
            .map_err(|_| format!("line {n}: {id}.mount expects a body ID"))?;
        let position = fields
            .remove("position")
            .map(|(v, n)| vec3(v, n))
            .transpose()?
            .unwrap_or([0.; 3]);
        let name = |word: &str, n| -> Result<String> {
            if !values.contains_key(word) {
                return Err(format!("line {n}: mount {id} needs value.{word}").into());
            }
            Ok(word.to_owned())
        };
        let mut read = |key| -> Result<Vec<Drive>> {
            let Some((text, n)) = fields.remove(key) else {
                return Ok(Vec::new());
            };
            let words: Vec<_> = text.split_whitespace().collect();
            if !(2..=6).contains(&words.len()) || !words.len().is_multiple_of(2) {
                return Err(format!(
                    "line {n}: {id}.{key} expects one to three axis and value pairs"
                )
                .into());
            }
            words
                .chunks_exact(2)
                .map(|pair| {
                    let &(_, axis) =
                        AXES.iter()
                            .find(|(axis, _)| *axis == pair[0])
                            .ok_or_else(|| {
                                format!("line {n}: {id}.{key} expects x, y, z, -x, -y or -z")
                            })?;
                    Ok(Drive {
                        axis,
                        value: name(pair[1], n)?,
                    })
                })
                .collect()
        };
        let slide = read("slide")?;
        let rotate = read("rotate")?;
        let show = fields.remove("show").map(|(v, n)| name(v, n)).transpose()?;
        let appearance = Appearance::parse(id, &mut fields, model.material.as_ref())?;
        if let Some((key, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: {id}.{key} is not a value of a mount").into());
        }
        Ok(Self {
            parent,
            position,
            slide,
            rotate,
            show,
            model,
            appearance,
        })
    }

    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        put(id, "mount", self.parent.to_string());
        put(id, "position", nums(&self.position));
        put(id, "model", self.model.file.clone());
        for (key, drives) in [("slide", &self.slide), ("rotate", &self.rotate)] {
            if !drives.is_empty() {
                let words = drives
                    .iter()
                    .map(|d| {
                        let axis = AXES.iter().find(|(_, a)| *a == d.axis).unwrap().0;
                        format!("{axis} {}", d.value)
                    })
                    .collect::<Vec<_>>();
                put(id, key, words.join(" "));
            }
        }
        if let Some(value) = &self.show {
            put(id, "show", value.clone());
        }
        self.appearance.records(id, put);
    }
}
