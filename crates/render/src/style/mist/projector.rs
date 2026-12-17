//! Finite orthographic light projectors. Draw the surface modulation before
//! the scattering so neither the air nor the HUD picks up the surface pattern.
use super::*;
use bevy::render::render_resource::binding_types::{sampler, texture_2d};
use std::sync::Arc;
use store::{lighting::MAX_PROJECTORS, panel::Atlas};

#[derive(Default, Clone, Copy, PartialEq, ShaderType)]
struct Beam {
    source: Vec4,
    across: Vec4,
    down: Vec4,
    travel: Vec4,
    pixels: Vec4,
}

#[derive(Clone, PartialEq)]
pub(super) struct Slides {
    sheet: Arc<Atlas>,
    beams: Vec<Beam>,
    samples: u32,
    receivers: bool,
    air: bool,
}

pub(super) fn slides(
    lighting: &Lighting,
    bodies: &[BodyState],
    fog: bool,
    balanced: bool,
) -> Option<Slides> {
    let sheet = lighting.projections.as_ref()?;
    let size = &sheet.texture;
    let mut beams = Vec::with_capacity(lighting.projectors.len());
    let mut receivers = false;
    let mut air = false;
    for (id, m) in &lighting.projectors {
        let Ok(at) = bodies.binary_search_by_key(id, |b| b.id) else {
            continue;
        };
        let body = &bodies[at];
        let q = Quat::from_array(body.rotation);
        let scatter = if fog { m.scatter } else { 0. };
        if m.gain == 0. && scatter == 0. {
            continue;
        }
        let [x, y, w, h] = m.crop.unwrap_or([0, 0, size.width, size.height]);
        // Sample only between the centres of the outermost pixels. Adjacent
        // images on the same sheet cannot leak in from the next region.
        let pixels = Vec4::new(
            x as f32 + 0.5,
            y as f32 + 0.5,
            (w - 1) as f32,
            (h - 1) as f32,
        );
        beams.push(Beam {
            source: Vec3::from_array(body.position).extend(m.gain),
            across: (q * Vec3::X * m.width).extend(scatter),
            down: (q * (-Vec3::Y) * m.height).extend(0.),
            travel: (q * Vec3::NEG_Z).extend(m.reach),
            pixels,
        });
        receivers |= m.gain > 0.;
        air |= scatter > 0.;
    }
    (!beams.is_empty()).then(|| Slides {
        sheet: sheet.clone(),
        beams,
        samples: if balanced { 6 } else { 12 },
        receivers,
        air,
    })
}

#[derive(PartialEq, ShaderType)]
struct Field {
    world_from_view: Mat4,
    clip: Vec4,
    beams: [Beam; MAX_PROJECTORS],
}

pub(super) struct Pass {
    surface: RenderPipeline,
    scatter: RenderPipeline,
    layout: BindGroupLayout,
    field: UniformBuffer<Field>,
    pattern: TextureView,
    revision: u64,
    linear: Sampler,
}

pub(super) struct Frame<'a> {
    pub(super) device: &'a RenderDevice,
    pub(super) queue: &'a RenderQueue,
    pub(super) camera: Mat4,
    pub(super) clip: Vec4,
    pub(super) target: &'a ViewTarget,
    pub(super) depth: &'a TextureView,
}

impl Frame<'_> {
    fn upload(&self, sheet: &Atlas) -> TextureView {
        let image = &sheet.texture;
        self.device
            .create_texture_with_data(
                self.queue,
                &TextureDescriptor {
                    label: Some("projector slides"),
                    size: Extent3d {
                        width: image.width,
                        height: image.height,
                        depth_or_array_layers: 1,
                    },
                    mip_level_count: 1,
                    sample_count: 1,
                    dimension: TextureDimension::D2,
                    format: TextureFormat::Rgba8UnormSrgb,
                    usage: TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST,
                    view_formats: &[],
                },
                TextureDataOrder::default(),
                &image.rgba,
            )
            .create_view(&default())
    }

    fn create(&self, sheet: &Atlas, data: Field) -> Pass {
        let device = self.device;
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some("projected light"),
            source: ShaderSource::Wgsl(include_str!("projector.wgsl").into()),
        });
        let layout = device.create_bind_group_layout(
            "projected light",
            &BindGroupLayoutEntries::sequential(
                ShaderStages::VERTEX_FRAGMENT,
                (
                    uniform_buffer::<Field>(false),
                    texture_depth_2d(),
                    texture_2d(TextureSampleType::Float { filterable: true }),
                    sampler(SamplerBindingType::Filtering),
                ),
            ),
        );
        let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
            label: Some("projected light"),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = |entry: &'static str, src_factor| {
            device.create_render_pipeline(&RawRenderPipelineDescriptor {
                label: Some(entry),
                layout: Some(&bindings),
                vertex: RawVertexState {
                    module: &module,
                    entry_point: Some("prism"),
                    compilation_options: default(),
                    buffers: &[],
                },
                fragment: Some(RawFragmentState {
                    module: &module,
                    entry_point: Some(entry),
                    compilation_options: default(),
                    targets: &[Some(ColorTargetState {
                        format: self.target.main_texture_format(),
                        blend: Some(BlendState {
                            color: BlendComponent {
                                src_factor,
                                dst_factor: BlendFactor::One,
                                ..BlendComponent::REPLACE
                            },
                            alpha: BlendComponent::REPLACE,
                        }),
                        write_mask: ColorWrites::COLOR,
                    })],
                }),
                primitive: PrimitiveState {
                    topology: PrimitiveTopology::TriangleStrip,
                    ..default()
                },
                depth_stencil: None,
                multisample: default(),
                multiview_mask: None,
                cache: None,
            })
        };
        let mut field = UniformBuffer::from(data);
        field.write_buffer(device, self.queue);
        Pass {
            surface: pipeline("illuminate", BlendFactor::Dst),
            scatter: pipeline("scatter", BlendFactor::One),
            layout,
            field,
            pattern: self.upload(sheet),
            revision: sheet.revision,
            linear: device.create_sampler(&SamplerDescriptor {
                mag_filter: FilterMode::Linear,
                min_filter: FilterMode::Linear,
                ..default()
            }),
        }
    }

    pub(super) fn draw(&self, saved: &mut Option<Pass>, slides: &Slides, ctx: &mut RenderContext) {
        let mut data = Field {
            world_from_view: self.camera,
            clip: self.clip,
            beams: [Beam::default(); MAX_PROJECTORS],
        };
        data.clip.w = slides.samples as f32;
        data.beams[..slides.beams.len()].copy_from_slice(&slides.beams);
        let pass = if let Some(pass) = saved.as_mut() {
            if pass.revision != slides.sheet.revision {
                pass.pattern = self.upload(&slides.sheet);
                pass.revision = slides.sheet.revision;
            }
            if *pass.field.get() != data {
                pass.field.set(data);
                pass.field.write_buffer(self.device, self.queue);
            }
            pass
        } else {
            saved.insert(self.create(&slides.sheet, data))
        };
        let group = self.device.create_bind_group(
            "projected light",
            &pass.layout,
            &BindGroupEntries::sequential((&pass.field, self.depth, &pass.pattern, &pass.linear)),
        );
        let mut render = ctx
            .command_encoder()
            .begin_render_pass(&RenderPassDescriptor {
                label: Some("projected light"),
                color_attachments: &[Some(self.target.get_color_attachment())],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
        render.set_bind_group(0, &group, &[]);
        for (on, pipeline) in [
            (slides.receivers, &pass.surface),
            (slides.air, &pass.scatter),
        ] {
            if on {
                render.set_pipeline(pipeline);
                render.draw(0..4, 0..slides.beams.len() as u32);
            }
        }
    }
}
