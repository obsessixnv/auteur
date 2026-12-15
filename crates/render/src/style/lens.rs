//! Two spatial filters for an HDR camera. The intermediate textures are
//! reusable, but every sample comes from the current picture.
use bevy::{
    core_pipeline::{Core3dSystems, FullscreenShader, schedule::Core3d, tonemapping::tonemapping},
    prelude::*,
    render::{
        Render, RenderApp, RenderStartup, RenderSystems,
        extract_component::{ExtractComponent, ExtractComponentPlugin},
        globals::{GlobalsBuffer, GlobalsUniform},
        render_resource::{
            binding_types::{sampler, texture_2d},
            *,
        },
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::ViewTarget,
    },
    shader::Shader,
};

#[derive(Component, Clone, Copy, ExtractComponent)]
#[extract_app(RenderApp)]
pub(crate) struct Lens {
    pub(crate) bloom: bool,
    pub(crate) antialias: bool,
}

pub(crate) struct LensPlugin;

impl Plugin for LensPlugin {
    fn build(&self, app: &mut App) {
        if app.get_sub_app(RenderApp).is_none() {
            return;
        }
        app.add_plugins(ExtractComponentPlugin::<Lens>::default());
        let shader = app
            .world_mut()
            .resource_mut::<Assets<Shader>>()
            .add(Shader::from_wgsl(
                include_str!("lens/filter.wgsl"),
                "auteur/lens/filter.wgsl",
            ));
        app.sub_app_mut(RenderApp)
            .insert_resource(Source(shader))
            .add_systems(RenderStartup, pipelines)
            .add_systems(
                Render,
                spatial_samples.in_set(RenderSystems::PrepareResourcesFlush),
            )
            .add_systems(Render, prepare.in_set(RenderSystems::PrepareBindGroups))
            .add_systems(
                Core3d,
                (
                    glow.after(super::rays::Light).before(tonemapping),
                    edges.after(tonemapping),
                )
                    .in_set(Core3dSystems::PostProcess),
            );
    }
}

const HDR: TextureFormat = TextureFormat::Rgba16Float;

#[derive(Resource)]
struct Source(Handle<Shader>);

#[derive(Resource)]
struct Filters {
    layout: BindGroupLayout,
    linear: Sampler,
    bloom: [CachedRenderPipelineId; 4],
    aa: CachedRenderPipelineId,
}

fn pipelines(
    mut commands: Commands,
    device: Res<RenderDevice>,
    cache: Res<PipelineCache>,
    vertex: Res<FullscreenShader>,
    source: Res<Source>,
) {
    let layout = BindGroupLayoutDescriptor::new(
        "lens",
        &BindGroupLayoutEntries::sequential(
            ShaderStages::FRAGMENT,
            (
                texture_2d(TextureSampleType::Float { filterable: true }),
                sampler(SamplerBindingType::Filtering),
            ),
        ),
    );
    let linear = device.create_sampler(&SamplerDescriptor {
        mag_filter: FilterMode::Linear,
        min_filter: FilterMode::Linear,
        ..default()
    });
    let pipeline = |entry: &'static str, add: bool| {
        let blend = add.then_some(BlendState {
            color: BlendComponent {
                dst_factor: BlendFactor::One,
                ..BlendComponent::REPLACE
            },
            alpha: BlendComponent::REPLACE,
        });
        cache.queue_render_pipeline(RenderPipelineDescriptor {
            label: Some(entry.into()),
            layout: vec![layout.clone()],
            vertex: vertex.to_vertex_state(),
            fragment: Some(FragmentState {
                shader: source.0.clone(),
                entry_point: Some(entry.into()),
                targets: vec![Some(ColorTargetState {
                    format: HDR,
                    blend,
                    write_mask: if add {
                        ColorWrites::COLOR
                    } else {
                        ColorWrites::ALL
                    },
                })],
                ..default()
            }),
            ..default()
        })
    };
    commands.insert_resource(Filters {
        layout: cache.get_bind_group_layout(&layout),
        linear,
        bloom: [
            pipeline("highlights", false),
            pipeline("reduce", false),
            pipeline("spread", true),
            pipeline("combine", true),
        ],
        aa: pipeline("smooth_edges", false),
    });
}

struct ImagePass {
    view: TextureView,
    read: BindGroup,
}

#[derive(Component)]
struct Buffers {
    // Both sides of Bevy's post-process swap chain can be the source.
    main: [ImagePass; 2],
    smaller: Vec<ImagePass>,
}

impl Buffers {
    fn input(&self, view: &TextureView) -> Option<&BindGroup> {
        self.main
            .iter()
            .find(|p| p.view.id() == view.id())
            .map(|p| &p.read)
    }
}

fn prepare(
    mut commands: Commands,
    views: Query<(Entity, &ViewTarget, Option<&Lens>, Option<&Buffers>)>,
    device: Res<RenderDevice>,
    filters: Res<Filters>,
) {
    let attach = |view: TextureView| {
        let read = device.create_bind_group(
            "lens",
            &filters.layout,
            &BindGroupEntries::sequential((&view, &filters.linear)),
        );
        ImagePass { view, read }
    };
    for (entity, target, lens, old) in &views {
        let Some(lens) =
            lens.filter(|l| (l.bloom || l.antialias) && target.main_texture_format() == HDR)
        else {
            if old.is_some() {
                commands.entity(entity).remove::<Buffers>();
            }
            continue;
        };
        let pair = [target.main_texture_view(), target.main_texture_other_view()];
        let depth = if lens.bloom { 4 } else { 0 };
        if let Some(old) = old
            && old.smaller.len() == depth
            && pair.iter().all(|view| old.input(view).is_some())
        {
            continue;
        }
        let mut size = target.main_texture().size();
        let mut smaller = Vec::with_capacity(depth);
        for _ in 0..depth {
            size.width = size.width.div_ceil(2);
            size.height = size.height.div_ceil(2);
            let texture = device.create_texture(&TextureDescriptor {
                label: Some("lens bloom"),
                size,
                mip_level_count: 1,
                sample_count: 1,
                dimension: TextureDimension::D2,
                format: HDR,
                usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
            });
            smaller.push(attach(texture.create_view(&default())));
        }
        commands.entity(entity).insert(Buffers {
            main: pair.map(|view| attach(view.clone())),
            smaller,
        });
    }
}

fn draw(
    ctx: &mut RenderContext,
    pipeline: &RenderPipeline,
    input: &BindGroup,
    output: &TextureView,
    accumulate: bool,
) {
    let mut pass = ctx
        .command_encoder()
        .begin_render_pass(&RenderPassDescriptor {
            label: Some("lens"),
            color_attachments: &[Some(RenderPassColorAttachment {
                view: output,
                depth_slice: None,
                resolve_target: None,
                ops: Operations {
                    load: if accumulate {
                        LoadOp::Load
                    } else {
                        LoadOp::Clear(default())
                    },
                    store: StoreOp::Store,
                },
            })],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
    pass.set_pipeline(pipeline);
    pass.set_bind_group(0, input, &[]);
    pass.draw(0..3, 0..1);
}

fn glow(
    view: ViewQuery<(&ViewTarget, &Lens, &Buffers)>,
    filters: Res<Filters>,
    cache: Res<PipelineCache>,
    mut ctx: RenderContext,
) {
    let (target, lens, buffers) = view.into_inner();
    if !lens.bloom {
        return;
    }
    let [Some(start), Some(down), Some(up), Some(finish)] =
        filters.bloom.map(|id| cache.get_render_pipeline(id))
    else {
        return;
    };
    let frame = target.main_texture_view();
    let input = buffers.input(frame).expect("camera target was prepared");
    let levels = &buffers.smaller;
    draw(&mut ctx, start, input, &levels[0].view, false);
    for pair in levels.windows(2) {
        draw(&mut ctx, down, &pair[0].read, &pair[1].view, false);
    }
    // Each larger level already contains this frame's tighter highlights.
    // The final blend reads only the smallest blur and preserves frame alpha.
    for pair in levels.windows(2).rev() {
        draw(&mut ctx, up, &pair[1].read, &pair[0].view, true);
    }
    draw(&mut ctx, finish, &levels[0].read, frame, true);
}

fn edges(
    view: ViewQuery<(&ViewTarget, &Lens, &Buffers)>,
    filters: Res<Filters>,
    cache: Res<PipelineCache>,
    mut ctx: RenderContext,
) {
    let (target, lens, buffers) = view.into_inner();
    if !lens.antialias {
        return;
    }
    let Some(aa) = cache.get_render_pipeline(filters.aa) else {
        return;
    };
    // Only advance the swap chain when we can write the entire frame.
    let pair = target.post_process_write();
    let input = buffers
        .input(pair.source)
        .expect("camera target was prepared");
    draw(&mut ctx, aa, input, pair.destination, false);
}

// Bevy's reflection raymarch seeds its spatial samples with globals.frame_count.
// A repeated camera picture must get the same rays, even on a seek. Overwrite
// only the shader globals in reflective views after PrepareResources. The app
// clock, CPU frame counter, mesh collection and depth buffers keep advancing.
// Auteur material motion is sampled separately from the local simulation tick.
fn spatial_samples(
    cameras: Query<(), With<bevy::pbr::ScreenSpaceReflectionsUniform>>,
    mut globals: ResMut<GlobalsBuffer>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
) {
    if !cameras.is_empty() {
        globals.buffer.set(GlobalsUniform::default());
        globals.buffer.write_buffer(&device, &queue);
    }
}
