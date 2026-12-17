//! A camera can focus independently of its look direction. Store the two
//! authored controls, never an autofocus history or a previous picture.
use super::fullscreen;
use bevy::{
    core_pipeline::{Core3d, Core3dSystems},
    prelude::*,
    render::{
        RenderApp,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_resource::{
            binding_types::{sampler, texture_2d, texture_depth_2d, uniform_buffer},
            *,
        },
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::{ExtractedView, ViewDepthStencilTexture, ViewTarget},
    },
};
use std::collections::BTreeMap;

const HDR: TextureFormat = TextureFormat::Rgba16Float;

#[derive(Resource, Clone, Copy, PartialEq, ExtractResource)]
#[extract_app(RenderApp)]
struct Focus(Option<(Entity, f32, f32)>);

#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub(super) struct Focusing;

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_none() {
        return;
    }
    app.add_plugins(ExtractResourcePlugin::<Focus>::default());
    app.sub_app_mut(RenderApp).add_systems(
        Core3d,
        draw.after(super::rays::Light)
            .in_set(Focusing)
            .in_set(Core3dSystems::PostProcess),
    );
}

pub(crate) fn controls(
    bindings: Option<&[String; 2]>,
    values: &BTreeMap<String, f64>,
) -> Option<(f32, f32)> {
    let [target, stop] = bindings?;
    let metres = values.get(target)?.clamp(0.05, 10000.) as f32;
    let pupil = values.get(stop)?.clamp(0., 64.) as f32;
    Some((metres, pupil))
}

pub(crate) fn place(
    world: &mut World,
    camera: Entity,
    bindings: Option<&[String; 2]>,
    values: &BTreeMap<String, f64>,
) {
    let next = Focus(
        controls(bindings, values)
            .and_then(|(metres, pupil)| (pupil > 0.).then_some((camera, metres, pupil))),
    );
    if next.0.is_some() {
        super::sample_depth(world, camera);
    }
    if let Some(mut focus) = world.get_resource_mut::<Focus>() {
        if *focus != next {
            *focus = next;
        }
    } else if next.0.is_some() {
        world.insert_resource(next);
    }
}

#[derive(ShaderType)]
struct Optical {
    lens: Vec4,
    taps: [Vec4; 45],
}

// Four concentric rings of increasing circumference and a central sample.
// The weights sum to the area of a unit disc divided by pi.
fn taps() -> [Vec4; 45] {
    let mut samples = [Vec4::ZERO; 45];
    samples[0].w = 0.075 * 0.075;
    let mut start = 1;
    let mut inner = 0.075;
    for (count, radius, outer, phase) in [
        (6, 0.16, 0.285, 0.),
        (9, 0.41, 0.538, 0.39),
        (13, 0.665, 0.79, 0.67),
        (16, 0.909, 1., 0.21),
    ] {
        let share = (outer * outer - inner * inner) / count as f32;
        for i in 0..count {
            let angle = std::f32::consts::TAU * (i as f32 + phase) / count as f32;
            let (s, c) = angle.sin_cos();
            samples[start + i] = Vec4::new(c * radius, s * radius, radius, share);
        }
        inner = outer;
        start += count;
    }
    samples
}

// The camera has a 24 mm virtual negative. Keep the radius at infinity
// and the maximum tap radius identical in the shader and framing probe.
pub(crate) fn radii(y_scale: f32, height: u32, metres: f32, pupil: f32) -> (f32, f32) {
    let f = 12. * y_scale.abs();
    let far = height as f32 * pupil * f / (48. * (metres * 1000. - f).max(1.));
    let limit = (height as f32 / 80.).clamp(4., 22.);
    (far, limit)
}

fn lens(projection: Mat4, height: u32, metres: f32, pupil: f32) -> Vec4 {
    // Reverse depth supplies the 1/z term per pixel.
    let (far, limit) = radii(projection.y_axis.y, height, metres, pupil);
    Vec4::new(metres / projection.w_axis.z, far, limit, 0.)
}

struct Planes {
    size: Extent3d,
    reduced: TextureView,
    foreground: TextureView,
    background: TextureView,
}

impl Planes {
    fn new(device: &RenderDevice, size: Extent3d) -> Self {
        let image = |label| {
            let tex = device.create_texture(&TextureDescriptor {
                label: Some(label),
                size: Extent3d {
                    width: size.width.div_ceil(2),
                    height: size.height.div_ceil(2),
                    depth_or_array_layers: 1,
                },
                mip_level_count: 1,
                sample_count: 1,
                dimension: TextureDimension::D2,
                format: HDR,
                usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
            });
            tex.create_view(&default())
        };
        Self {
            size,
            reduced: image("lens colour and focus"),
            foreground: image("foreground defocus"),
            background: image("background defocus"),
        }
    }
}

struct Optics {
    layout: BindGroupLayout,
    field: UniformBuffer<Optical>,
    linear: Sampler,
    sieve: RenderPipeline,
    iris: RenderPipeline,
    resolve: RenderPipeline,
    planes: Option<Planes>,
}

impl Optics {
    fn new(device: &RenderDevice, queue: &RenderQueue, lens: Vec4) -> Self {
        let label = "depth of field";
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(label),
            source: ShaderSource::Wgsl(include_str!("focus.wgsl").into()),
        });
        let image = || texture_2d(TextureSampleType::Float { filterable: true });
        let layout = device.create_bind_group_layout(
            label,
            &BindGroupLayoutEntries::sequential(
                ShaderStages::FRAGMENT,
                (
                    uniform_buffer::<Optical>(false),
                    texture_depth_2d(),
                    sampler(SamplerBindingType::Filtering),
                    image(),
                    image(),
                    image(),
                ),
            ),
        );
        let linear = device.create_sampler(&SamplerDescriptor {
            mag_filter: FilterMode::Linear,
            min_filter: FilterMode::Linear,
            ..default()
        });
        let mut field = UniformBuffer::from(Optical { lens, taps: taps() });
        field.write_buffer(device, queue);
        let stage = |entry, count| {
            fullscreen::pipeline(
                device,
                &module,
                &layout,
                entry,
                HDR,
                ColorWrites::ALL,
                count,
            )
        };
        Self {
            sieve: stage("sieve", 1),
            iris: stage("iris", 2),
            resolve: stage("resolve", 1),
            field,
            layout,
            linear,
            planes: None,
        }
    }
}

fn draw(
    focus: Option<Res<Focus>>,
    view: ViewQuery<(&ExtractedView, &ViewTarget, &ViewDepthStencilTexture)>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    mut saved: Local<Option<Optics>>,
    mut ctx: RenderContext,
) {
    let Some((id, metres, pupil)) = focus.and_then(|f| f.0) else {
        if let Some(optics) = saved.as_mut() {
            optics.planes = None;
        }
        return;
    };
    let (camera, target, depth) = view.into_inner();
    if camera.retained_view_entity.main_entity.id() != id || target.main_texture_format() != HDR {
        return;
    }
    let Some(depth) = depth.attachment.depth_stencil_views().depth_only_view() else {
        return;
    };
    let size = target.main_texture().size();
    let lens = lens(camera.clip_from_view, size.height, metres, pupil);
    let pass = saved.get_or_insert_with(|| Optics::new(&device, &queue, lens));
    if pass.field.get().lens != lens {
        pass.field.get_mut().lens = lens;
        pass.field.write_buffer(&device, &queue);
    }
    if pass.planes.as_ref().is_none_or(|p| p.size != size) {
        pass.planes = Some(Planes::new(&device, size));
    }
    let p = pass.planes.as_ref().unwrap();
    let pair = target.post_process_write();
    let group = |picture: &TextureView, back: &TextureView, front: &TextureView| {
        device.create_bind_group(
            "focus",
            &pass.layout,
            &BindGroupEntries::sequential((&pass.field, depth, &pass.linear, picture, back, front)),
        )
    };
    let first = group(pair.source, pair.source, pair.source);
    fullscreen::draw(&mut ctx, &pass.sieve, &first, &p.reduced, false);
    let second = group(&p.reduced, &p.reduced, &p.reduced);
    fullscreen::write(
        &mut ctx,
        &pass.iris,
        &second,
        [&p.background, &p.foreground],
        false,
    );
    let last = group(pair.source, &p.background, &p.foreground);
    fullscreen::draw(&mut ctx, &pass.resolve, &last, pair.destination, false);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_disc_accounts_for_its_whole_area() {
        let kernel = taps();
        let sum: f32 = kernel.iter().map(|t| t.w).sum();
        assert!((sum - 1.).abs() < 1e-6);
        for t in kernel {
            assert!(t.w > 0. && t.z < 1.);
            assert!((t.truncate().truncate().length() - t.z).abs() < 1e-6);
        }
    }
}
