//! Perturb the actual deferred normals before lighting and screen reflections.
//! The temporary image holds one word per pixel. Never sample the attachment
//! being written, or round-trip any of the colour / emissive / property data.
use bevy::{
    core_pipeline::{
        Core3d, Core3dSystems, deferred::DEFERRED_PREPASS_FORMAT, prepass::ViewPrepassTextures,
    },
    prelude::*,
    render::{
        RenderApp,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_resource::{
            binding_types::{texture_2d, texture_depth_2d, uniform_buffer},
            *,
        },
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::ExtractedView,
    },
};

#[derive(Resource, Clone, Copy, PartialEq, ExtractResource)]
#[extract_app(RenderApp)]
struct Rain(Option<(Entity, [f32; 2], u64)>);

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_none() {
        return;
    }
    app.add_plugins(ExtractResourcePlugin::<Rain>::default());
    app.sub_app_mut(RenderApp).add_systems(
        Core3d,
        draw.after(Core3dSystems::Prepass)
            .before(Core3dSystems::MainPass),
    );
}

pub(crate) fn place(world: &mut World, camera: Entity, values: Option<[f32; 2]>, tick: u64) {
    let next = Rain(values.map(|v| (camera, v, tick)));
    if let Some(mut rain) = world.get_resource_mut::<Rain>() {
        if *rain != next {
            *rain = next;
        }
    } else if values.is_some() {
        world.insert_resource(next);
    }
}

#[derive(ShaderType, PartialEq)]
struct Field {
    world_from_view: Mat4,
    clip: Vec4,
    settings: Vec4,
}

impl Field {
    fn new(camera: &ExtractedView, [strength, limit]: [f32; 2], tick: u64) -> Self {
        let mut world_from_view = camera.world_from_view.to_matrix();
        // Keep cell coordinates small even on a long route. The wrapped
        // origin and phase are both exact at the repeat boundaries.
        const METRES: f32 = 256.;
        const TICKS: u64 = 128 * kernel::TICKS_PER_SECOND as u64;
        world_from_view.w_axis.x = world_from_view.w_axis.x.rem_euclid(METRES);
        world_from_view.w_axis.z = world_from_view.w_axis.z.rem_euclid(METRES);
        let p = camera.clip_from_view;
        Self {
            world_from_view,
            clip: Vec4::new(p.x_axis.x, p.y_axis.y, p.w_axis.z, 0.),
            settings: Vec4::new(
                strength,
                limit,
                (tick % TICKS) as f32 / TICKS as f32,
                METRES,
            ),
        }
    }
}

struct Pass {
    impact: RenderPipeline,
    stamp: RenderPipeline,
    layout: BindGroupLayout,
    field: UniformBuffer<Field>,
    scratch: Option<(Extent3d, TextureView)>,
}

impl Pass {
    fn new(device: &RenderDevice, queue: &RenderQueue, data: Field) -> Self {
        let label = "rain impacts";
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(label),
            source: ShaderSource::Wgsl(include_str!("ripples.wgsl").into()),
        });
        let layout = device.create_bind_group_layout(
            label,
            &BindGroupLayoutEntries::sequential(
                ShaderStages::FRAGMENT,
                (
                    uniform_buffer::<Field>(false),
                    texture_depth_2d(),
                    texture_2d(TextureSampleType::Uint),
                ),
            ),
        );
        let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
            label: Some(label),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = |entry, format, write_mask| {
            device.create_render_pipeline(&RawRenderPipelineDescriptor {
                label: Some(entry),
                layout: Some(&bindings),
                vertex: RawVertexState {
                    module: &module,
                    entry_point: Some("screen"),
                    compilation_options: default(),
                    buffers: &[],
                },
                fragment: Some(RawFragmentState {
                    module: &module,
                    entry_point: Some(entry),
                    compilation_options: default(),
                    targets: &[Some(ColorTargetState {
                        format,
                        blend: None,
                        write_mask,
                    })],
                }),
                primitive: default(),
                depth_stencil: None,
                multisample: default(),
                multiview_mask: None,
                cache: None,
            })
        };
        let mut field = UniformBuffer::from(data);
        field.write_buffer(device, queue);
        Self {
            impact: pipeline("impact", TextureFormat::R32Uint, ColorWrites::RED),
            stamp: pipeline("stamp", DEFERRED_PREPASS_FORMAT, ColorWrites::ALPHA),
            layout,
            field,
            scratch: None,
        }
    }

    fn resize(&mut self, device: &RenderDevice, size: Extent3d) {
        if self.scratch.as_ref().is_some_and(|(old, _)| *old == size) {
            return;
        }
        let texture = device.create_texture(&TextureDescriptor {
            label: Some("rain normals"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: TextureDimension::D2,
            format: TextureFormat::R32Uint,
            usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        });
        self.scratch = Some((size, texture.create_view(&default())));
    }
}

fn draw(
    rain: Option<Res<Rain>>,
    view: ViewQuery<(&ExtractedView, Option<&ViewPrepassTextures>)>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    mut saved: Local<Option<Pass>>,
    mut ctx: RenderContext,
) {
    let Some((id, values, tick)) = rain.and_then(|r| r.0) else {
        if let Some(pass) = saved.as_mut() {
            pass.scratch = None;
        }
        return;
    };
    let (camera, Some(textures)) = view.into_inner() else {
        return;
    };
    if camera.retained_view_entity.main_entity.id() != id {
        return;
    }
    let (Some(depth), Some(buffer)) = (textures.depth_only_view(), textures.deferred_view()) else {
        return;
    };
    let data = Field::new(camera, values, tick);
    let pass = if let Some(pass) = saved.as_mut() {
        if *pass.field.get() != data {
            pass.field.set(data);
            pass.field.write_buffer(&device, &queue);
        }
        pass
    } else {
        saved.insert(Pass::new(&device, &queue, data))
    };
    pass.resize(&device, textures.size);
    let scratch = &pass.scratch.as_ref().unwrap().1;
    let group = |input: &TextureView| {
        device.create_bind_group(
            "rain impacts",
            &pass.layout,
            &BindGroupEntries::sequential((&pass.field, depth, input)),
        )
    };
    super::fullscreen::draw(&mut ctx, &pass.impact, &group(buffer), scratch, false);
    super::fullscreen::draw(&mut ctx, &pass.stamp, &group(scratch), buffer, true);
}
