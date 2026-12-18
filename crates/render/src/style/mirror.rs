//! A deterministic screen ray from the deferred normal. Keep Bevy's
//! existing specular light until a visible reflection can replace it.
use bevy::{
    core_pipeline::{
        Core3d, Core3dSystems, core_3d::main_opaque_pass_3d, prepass::ViewPrepassTextures,
    },
    light::EnvironmentMapLight,
    pbr::deferred::deferred_lighting,
    prelude::*,
    render::{
        RenderApp,
        camera::ExtractedCamera,
        extract_component::{ExtractComponent, ExtractComponentPlugin},
        render_asset::RenderAssets,
        render_resource::{
            binding_types::{sampler, texture_2d, texture_cube, texture_depth_2d, uniform_buffer},
            *,
        },
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        texture::{FallbackImage, GpuImage},
        view::{ExtractedView, ViewTarget},
    },
};

#[derive(Component, Clone, PartialEq, ExtractComponent)]
#[extract_app(RenderApp)]
pub(super) struct Mirror {
    specular: Option<Handle<Image>>,
    brightness: f32,
    balanced: bool,
}

impl Mirror {
    pub(super) fn set(world: &mut World, camera: Entity, balanced: bool) {
        let map = world.get::<EnvironmentMapLight>(camera);
        let value = Self {
            specular: map.map(|m| m.specular_map.clone()),
            brightness: map.map_or(0., |m| m.intensity),
            balanced,
        };
        if world.get::<Self>(camera) != Some(&value) {
            world.entity_mut(camera).insert(value);
        }
    }
}

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_none() {
        return;
    }
    app.add_plugins(ExtractComponentPlugin::<Mirror>::default());
    app.sub_app_mut(RenderApp).add_systems(
        Core3d,
        draw.after(deferred_lighting)
            .before(main_opaque_pass_3d)
            .in_set(Core3dSystems::MainPass),
    );
}

#[derive(ShaderType, PartialEq)]
struct Field {
    world_from_view: Mat4,
    clip: Vec4,
    quality: Vec4,
}

struct Pass {
    pipeline: RenderPipeline,
    layout: BindGroupLayout,
    linear: Sampler,
    field: UniformBuffer<Field>,
}

impl Pass {
    fn new(device: &RenderDevice, queue: &RenderQueue, data: Field) -> Self {
        let label = "stable screen reflections";
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(label),
            source: ShaderSource::Wgsl(include_str!("mirror.wgsl").into()),
        });
        let filtered = TextureSampleType::Float { filterable: true };
        let layout = device.create_bind_group_layout(
            label,
            &BindGroupLayoutEntries::sequential(
                ShaderStages::FRAGMENT,
                (
                    uniform_buffer::<Field>(false),
                    texture_depth_2d(),
                    texture_2d(TextureSampleType::Uint),
                    texture_2d(filtered),
                    sampler(SamplerBindingType::Filtering),
                    texture_cube(filtered),
                ),
            ),
        );
        let linear = device.create_sampler(&SamplerDescriptor {
            label: Some(label),
            mag_filter: FilterMode::Linear,
            min_filter: FilterMode::Linear,
            mipmap_filter: MipmapFilterMode::Linear,
            ..default()
        });
        let pipeline = super::fullscreen::pipeline(
            device,
            &module,
            &layout,
            "mirror",
            TextureFormat::Rgba16Float,
            ColorWrites::ALL,
            1,
        );
        let mut field = UniformBuffer::from(data);
        field.write_buffer(device, queue);
        Self {
            pipeline,
            layout,
            linear,
            field,
        }
    }
}

type Camera<'a> = (
    &'a ExtractedView,
    &'a ExtractedCamera,
    &'a Mirror,
    &'a ViewTarget,
    &'a ViewPrepassTextures,
);

fn draw(
    view: ViewQuery<Camera<'_>>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    images: Res<RenderAssets<GpuImage>>,
    fallback: Res<FallbackImage>,
    mut saved: Local<Option<Pass>>,
    mut ctx: RenderContext,
) {
    let (camera, lens, settings, target, textures) = view.into_inner();
    let (Some(depth), Some(buffer)) = (textures.depth_only_view(), textures.deferred_view()) else {
        return;
    };
    let sky = match &settings.specular {
        Some(id) => {
            let Some(image) = images.get(id) else { return };
            &image.texture_view
        }
        None => &fallback.cube.texture_view,
    };
    let p = camera.clip_from_view;
    let data = Field {
        world_from_view: camera.world_from_view.to_matrix(),
        clip: Vec4::new(
            p.x_axis.x,
            p.y_axis.y,
            p.w_axis.z,
            lens.exposure * settings.brightness,
        ),
        quality: if settings.balanced {
            Vec4::new(12., 5., 25., 0.)
        } else {
            Vec4::new(24., 5., 45., 1.)
        },
    };
    let pass = if let Some(pass) = saved.as_mut() {
        if *pass.field.get() != data {
            pass.field.set(data);
            pass.field.write_buffer(&device, &queue);
        }
        pass
    } else {
        saved.insert(Pass::new(&device, &queue, data))
    };
    let pair = target.post_process_write();
    let input = device.create_bind_group(
        "stable reflections",
        &pass.layout,
        &BindGroupEntries::sequential((&pass.field, depth, buffer, pair.source, &pass.linear, sky)),
    );
    super::fullscreen::draw(&mut ctx, &pass.pipeline, &input, pair.destination, false);
}
