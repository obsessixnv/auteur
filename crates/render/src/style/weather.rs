//! A camera samples one periodic volume at a time. The shader constructs
//! the flakes and clips them to the exposed parts of the scene.
pub(super) mod shelter;

use bevy::{
    core_pipeline::{
        Core3d, Core3dSystems,
        core_3d::{CORE_3D_DEPTH_FORMAT, main_transparent_pass_3d},
    },
    prelude::*,
    render::{
        RenderApp,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_resource::{binding_types::uniform_buffer, *},
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::{ExtractedView, ViewDepthStencilTexture, ViewTarget},
    },
};
use store::lighting::{Lighting, Precipitation, Weather};

#[derive(Resource, Clone, Copy, PartialEq, ExtractResource)]
#[extract_app(RenderApp)]
struct Sky(Option<(Entity, Weather, u64)>);

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_none() {
        return;
    }
    app.add_plugins(ExtractResourcePlugin::<Sky>::default());
    app.add_plugins(ExtractResourcePlugin::<shelter::Volumes>::default());
    app.sub_app_mut(RenderApp).add_systems(
        Core3d,
        draw.after(main_transparent_pass_3d)
            .in_set(Core3dSystems::MainPass),
    );
}

pub(crate) fn place(world: &mut World, camera: Entity, lighting: Option<&Lighting>, tick: u64) {
    // Ripples can be active even when the air is clear.
    shelter::place(world, lighting);
    let weather = lighting.and_then(|l| l.environment.weather);
    let next = Sky(weather.map(|w| (camera, w, tick)));
    if let Some(mut sky) = world.get_resource_mut::<Sky>() {
        if *sky != next {
            *sky = next;
        }
    } else if weather.is_some() {
        world.insert_resource(next);
    }
}

const SIZE: f32 = 32.;
const PERIOD: u64 = 128;
const CYCLE: u64 = PERIOD * kernel::TICKS_PER_SECOND as u64;

// Wind and the camera use the same torus. Reduce before converting to
// shader precision, so long films retain motion at single-tick intervals.
fn offset(eye: Vec3, wind: [f32; 2], tick: u64) -> Vec4 {
    let seconds = tick as f64 / f64::from(kernel::TICKS_PER_SECOND);
    let shift = |x: f32, speed: f32| {
        ((f64::from(speed) * seconds - f64::from(x)) / f64::from(SIZE)).rem_euclid(1.) as f32
    };
    Vec4::new(
        shift(eye.x, wind[0]),
        shift(eye.y, 0.),
        shift(eye.z, wind[1]),
        (tick % CYCLE) as f32 / CYCLE as f32,
    )
}

#[derive(ShaderType, PartialEq)]
struct Field {
    clip: Mat4,
    // Translation is part of offset. Directions use homogeneous w = 0.
    view: Mat4,
    origin: Vec4,
    wind: Vec4,
    units: Vec4,
    cover: shelter::Uniform,
}

struct Pass {
    pipeline: RenderPipeline,
    field: UniformBuffer<Field>,
    group: BindGroup,
}

impl Pass {
    // All Auteur stages have one scene view and a fixed target format. Create
    // this pass only when a configured level first reaches that view.
    fn new(device: &RenderDevice, queue: &RenderQueue, format: TextureFormat, data: Field) -> Self {
        let label = "weather";
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(label),
            source: ShaderSource::Wgsl(
                concat!(
                    include_str!("weather/shelter.wgsl"),
                    include_str!("weather.wgsl")
                )
                .into(),
            ),
        });
        let layout = device.create_bind_group_layout(
            label,
            &BindGroupLayoutEntries::single(
                ShaderStages::VERTEX_FRAGMENT,
                uniform_buffer::<Field>(false),
            ),
        );
        let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
            label: Some(label),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = device.create_render_pipeline(&RawRenderPipelineDescriptor {
            label: Some(label),
            layout: Some(&bindings),
            vertex: RawVertexState {
                module: &module,
                entry_point: Some("particle"),
                compilation_options: default(),
                buffers: &[],
            },
            fragment: Some(RawFragmentState {
                module: &module,
                entry_point: Some("shade"),
                compilation_options: default(),
                targets: &[Some(ColorTargetState {
                    format,
                    blend: Some(BlendState::ALPHA_BLENDING),
                    write_mask: ColorWrites::COLOR,
                })],
            }),
            primitive: PrimitiveState {
                topology: PrimitiveTopology::TriangleStrip,
                ..default()
            },
            depth_stencil: Some(DepthStencilState {
                format: CORE_3D_DEPTH_FORMAT,
                depth_write_enabled: Some(false),
                depth_compare: Some(CompareFunction::Greater),
                stencil: default(),
                bias: default(),
            }),
            multisample: default(),
            multiview_mask: None,
            cache: None,
        });
        let mut field = UniformBuffer::from(data);
        field.write_buffer(device, queue);
        let group = device.create_bind_group(label, &layout, &BindGroupEntries::single(&field));
        Self {
            pipeline,
            field,
            group,
        }
    }
}

fn draw(
    sky: Option<Res<Sky>>,
    shelters: Option<Res<shelter::Volumes>>,
    view: ViewQuery<(&ExtractedView, &ViewTarget, &ViewDepthStencilTexture)>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    mut saved: Local<Option<Pass>>,
    mut ctx: RenderContext,
) {
    let Some((scene, weather, tick)) = sky.and_then(|s| s.0) else {
        return;
    };
    let (camera, target, depth) = view.into_inner();
    // Controls use a second Camera3d with an orthographic projection.
    // Reusing its transform would collapse the volume onto the HUD.
    if camera.retained_view_entity.main_entity.id() != scene {
        return;
    }
    let (limit, ash) = match weather.kind {
        Precipitation::Rain => (16_384., 0.),
        Precipitation::Ash => (8_192., 1.),
    };
    let [x, z] = weather.wind;
    let pixel = 2. / (camera.viewport.w as f32 * camera.clip_from_view.y_axis.y);
    let eye = camera.world_from_view.translation();
    let data = Field {
        clip: camera.clip_from_view,
        view: camera.world_from_view.to_matrix().inverse(),
        origin: offset(eye, weather.wind, tick),
        wind: Vec4::new(x, z, pixel, ash),
        units: Vec4::new(SIZE, SIZE / PERIOD as f32, 0., 0.),
        // 15.7 m fade, at most 39 cm of streak, and a two-pixel margin.
        cover: shelter::Uniform::nearby(shelters.as_deref(), eye, 17. * (1. + 2. * pixel)),
    };
    let pass = if let Some(pass) = saved.as_mut() {
        if *pass.field.get() != data {
            pass.field.set(data);
            pass.field.write_buffer(&device, &queue);
        }
        pass
    } else {
        saved.insert(Pass::new(
            &device,
            &queue,
            target.main_texture_format(),
            data,
        ))
    };
    let mut render = ctx
        .command_encoder()
        .begin_render_pass(&RenderPassDescriptor {
            label: Some("weather"),
            color_attachments: &[Some(target.get_color_attachment())],
            depth_stencil_attachment: Some(depth.get_attachment(StoreOp::Store)),
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
    render.set_pipeline(&pass.pipeline);
    render.set_bind_group(0, &pass.group, &[]);
    render.draw(0..4, 0..(weather.intensity * limit).ceil() as u32);
}
