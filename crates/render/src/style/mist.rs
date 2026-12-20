//! Scattering between the lens and the nearest opaque surface. Both the
//! thickness of the layer and the visible parts of lamp volumes use depth.
use bevy::{
    core_pipeline::{
        Core3d, Core3dSystems,
        core_3d::{main_opaque_pass_3d, main_transparent_pass_3d},
    },
    prelude::*,
    render::{
        RenderApp,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_resource::{
            binding_types::{texture_depth_2d, uniform_buffer},
            *,
        },
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::{ExtractedView, ViewDepthStencilTexture, ViewTarget},
    },
};
use kernel::BodyState;
use store::lighting::{GroundFog, Lighting, MAX_MIST_VOLUMES, Mist, MistVolume};

mod projector;

const LIGHTS: usize = 64;
const SHADOWS: usize = 64;
const REPEAT: f64 = 512.;

#[derive(Clone, Copy, PartialEq)]
struct Lamp {
    centre: Vec4,
    tint: Vec4,
}

#[derive(Clone, Copy, PartialEq)]
struct Shadow {
    origin: Vec4,
    axis: Vec4,
}

#[derive(Resource, Clone, Default, PartialEq, ExtractResource)]
#[extract_app(RenderApp)]
struct Air {
    camera: Option<Entity>,
    layer: Option<Mist>,
    ground: Option<GroundFog>,
    volumes: Vec<MistVolume>,
    drift: [f32; 2],
    lamps: Vec<Lamp>,
    shadows: Vec<Shadow>,
    projected: Option<projector::Slides>,
    decals: Option<projector::Slides>,
}

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_none() {
        return;
    }
    app.add_plugins(ExtractResourcePlugin::<Air>::default());
    app.sub_app_mut(RenderApp).add_systems(
        Core3d,
        draw.after(main_opaque_pass_3d)
            .before(main_transparent_pass_3d)
            .in_set(Core3dSystems::MainPass),
    );
}

fn linear([r, g, b]: [f32; 3], w: f32) -> Vec4 {
    let c = Color::srgb(r, g, b).to_linear();
    Vec4::new(c.red, c.green, c.blue, w)
}

// Reconstruct the drift at each shot, even when edited out of order.
fn drift(wind: [f32; 2], tick: u64) -> [f32; 2] {
    wind.map(|v| {
        let hz = f64::from(kernel::TICKS_PER_SECOND);
        // Reduce before dividing so the fractional tick is preserved
        // when seeking beyond millions of complete wind cycles.
        ((f64::from(v) * tick as f64).rem_euclid(REPEAT * hz) / hz) as f32
    })
}

pub(crate) fn place(
    world: &mut World,
    camera: Entity,
    lighting: Option<&Lighting>,
    eye: [f32; 3],
    bodies: &[BodyState],
    values: &std::collections::BTreeMap<String, f64>,
    tick: u64,
) {
    let style = super::pbr(world);
    let fog = style.is_some_and(|s| s.fog);
    let occlusion = style.is_some_and(|s| s.occlusion);
    let Some(lighting) = lighting.filter(|l| {
        let env = l.environment;
        ((env.mist.is_some()
            || env.ground_fog.is_some()
            || env.halos.is_some()
            || !l.mist_volumes.is_empty())
            && fog)
            || (occlusion && !l.capsule_shadows.is_empty())
            || (style.is_some() && (!l.projectors.is_empty() || !l.decals.is_empty()))
    }) else {
        if let Some(mut old) = world.get_resource_mut::<Air>()
            && old.camera.is_some()
        {
            *old = Air::default();
        }
        return;
    };
    let env = lighting.environment;
    let mut next = Air {
        camera: Some(camera),
        decals: projector::decals(lighting, bodies, values),
        projected: projector::slides(
            lighting,
            bodies,
            fog,
            world.get_resource::<super::RenderMode>() == Some(&super::RenderMode::Balanced),
        ),
        ..Default::default()
    };
    if fog && let Some(mist) = env.mist {
        next.layer = Some(mist);
        next.drift = drift(mist.wind, tick);
    }
    if fog {
        next.ground = env.ground_fog;
        // Keep a stable order across cuts, even for intersecting volumes.
        next.volumes.extend(
            lighting
                .mist_volumes
                .values()
                .copied()
                .take(MAX_MIST_VOLUMES),
        );
    }
    if occlusion && !lighting.capsule_shadows.is_empty() {
        next.shadows = shadows(lighting, bodies, Vec3::from_array(eye));
    }
    if fog && let Some(strength) = env.halos {
        // IDs break ties at equal distances. Skip invisible sources and
        // small distant lights before filling the fixed uniform.
        let mut sources = Vec::new();
        for (id, appearance) in &lighting.bodies {
            let Some([r, g, b, lumens, range]) = appearance.light else {
                continue;
            };
            if lumens <= 0. {
                continue;
            }
            let Ok(i) = bodies.binary_search_by_key(id, |s| s.id) else {
                continue;
            };
            let centre = Vec3::from_array(bodies[i].position);
            let d = centre.distance_squared(Vec3::from_array(eye));
            let radius = (0.017 * lumens.sqrt()).min(0.55 * range).min(9.);
            if radius < 0.01 || d > radius * radius * 10_000. {
                continue;
            }
            sources.push((
                d,
                *id,
                Lamp {
                    centre: centre.extend(radius),
                    tint: linear([r, g, b], strength * (lumens / 20_000.).sqrt().min(2.)),
                },
            ));
        }
        sources.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        sources.truncate(LIGHTS);
        // Accumulation order must not change as lights trade distances.
        sources.sort_unstable_by_key(|s| s.1);
        next.lamps.extend(sources.into_iter().map(|s| s.2));
    }
    // A replacement camera has a fresh attachment, even in a world that
    // already rendered another scene with mist enabled.
    if world.get_resource::<Air>().and_then(|air| air.camera) != Some(camera) {
        super::sample_depth(world, camera);
    }
    if let Some(mut old) = world.get_resource_mut::<Air>() {
        if *old != next {
            *old = next;
        }
    } else {
        world.insert_resource(next);
    }
}

fn shadows(lighting: &Lighting, bodies: &[BodyState], eye: Vec3) -> Vec<Shadow> {
    let mut list = Vec::new();
    for (id, s) in &lighting.capsule_shadows {
        let Ok(i) = bodies.binary_search_by_key(id, |state| state.id) else {
            continue;
        };
        let body = &bodies[i];
        let rotation = Quat::from_array(body.rotation);
        let a = Vec3::from_array(s.a);
        let origin = Vec3::from_array(body.position) + rotation * a;
        let axis = rotation * (Vec3::from_array(s.b) - a);
        let distance =
            ((origin + 0.5 * axis).distance(eye) - 0.5 * axis.length()).max(0.) / s.radius;
        if distance >= 142. {
            continue;
        }
        let fade = ((142. - distance) / 54.).min(1.);
        list.push((
            distance,
            *id,
            Shadow {
                origin: origin.extend(s.radius),
                axis: axis.extend(s.opacity * fade),
            },
        ));
    }
    list.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
    list.truncate(SHADOWS);
    list.sort_unstable_by_key(|s| s.1);
    list.into_iter().map(|s| s.2).collect()
}

#[derive(ShaderType, PartialEq)]
struct Field {
    world_from_view: Mat4,
    clip: Vec4,
    air: Vec4,
    band: Vec4,
    ground: Vec4,
    taper: Vec4,
    centres: [Vec4; LIGHTS],
    tints: [Vec4; LIGHTS],
    origins: [Vec4; SHADOWS],
    axes: [Vec4; SHADOWS],
    volumes: [Vec4; MAX_MIST_VOLUMES],
    radiance: [Vec4; MAX_MIST_VOLUMES],
    profile: [Vec4; MAX_MIST_VOLUMES],
}

struct Pass {
    pipeline: RenderPipeline,
    layout: BindGroupLayout,
    field: UniformBuffer<Field>,
}

impl Pass {
    fn new(device: &RenderDevice, queue: &RenderQueue, format: TextureFormat, data: Field) -> Self {
        let label = "mist";
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(label),
            source: ShaderSource::Wgsl(include_str!("mist.wgsl").into()),
        });
        let layout = device.create_bind_group_layout(
            label,
            &BindGroupLayoutEntries::sequential(
                ShaderStages::VERTEX_FRAGMENT,
                (uniform_buffer::<Field>(false), texture_depth_2d()),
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
                entry_point: Some("volume"),
                compilation_options: default(),
                buffers: &[],
            },
            fragment: Some(RawFragmentState {
                module: &module,
                entry_point: Some("scatter"),
                compilation_options: default(),
                targets: &[Some(ColorTargetState {
                    format,
                    blend: Some(BlendState::PREMULTIPLIED_ALPHA_BLENDING),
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
        });
        let mut field = UniformBuffer::from(data);
        field.write_buffer(device, queue);
        Self {
            pipeline,
            layout,
            field,
        }
    }
}

fn draw(
    air: Option<Res<Air>>,
    view: ViewQuery<(&ExtractedView, &ViewTarget, &ViewDepthStencilTexture)>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    mut saved: Local<Option<Pass>>,
    mut layers: Local<[Option<projector::Pass>; 2]>,
    mut ctx: RenderContext,
) {
    let Some(air) = air else { return };
    if air.camera.is_none() {
        *layers = [None, None];
        return;
    }
    let (camera, target, depth) = view.into_inner();
    if Some(camera.retained_view_entity.main_entity.id()) != air.camera {
        return;
    }
    let Some(depth) = depth.attachment.depth_stencil_views().depth_only_view() else {
        return;
    };
    let projection = camera.clip_from_view;
    let mut data = Field {
        world_from_view: camera.world_from_view.to_matrix(),
        clip: Vec4::new(
            projection.x_axis.x,
            projection.y_axis.y,
            projection.w_axis.z,
            0.,
        ),
        air: Vec4::ZERO,
        band: Vec4::ZERO,
        ground: Vec4::ZERO,
        taper: Vec4::ZERO,
        centres: [Vec4::ZERO; LIGHTS],
        tints: [Vec4::ZERO; LIGHTS],
        origins: [Vec4::ZERO; SHADOWS],
        axes: [Vec4::ZERO; SHADOWS],
        volumes: [Vec4::ZERO; MAX_MIST_VOLUMES],
        radiance: [Vec4::ZERO; MAX_MIST_VOLUMES],
        profile: [Vec4::ZERO; MAX_MIST_VOLUMES],
    };
    let frame = projector::Frame {
        device: &device,
        queue: &queue,
        camera: data.world_from_view,
        clip: data.clip,
        target,
        depth,
    };
    // Surface paint is part of the receiver. The window light and haze
    // can cross it, but never colour subtitles or transparent trails.
    for (slides, slot) in [&air.decals, &air.projected]
        .into_iter()
        .zip(layers.iter_mut())
    {
        if let Some(slides) = slides {
            frame.draw(slot, slides, &mut ctx);
        } else {
            *slot = None;
        }
    }
    if air.layer.is_none()
        && air.ground.is_none()
        && air.lamps.is_empty()
        && air.shadows.is_empty()
        && air.volumes.is_empty()
    {
        return;
    }
    if let Some(m) = air.layer {
        data.air = linear(m.colour, m.density);
        data.band = Vec4::new(m.base, m.height, air.drift[0], air.drift[1]);
    }
    if let Some(f) = air.ground {
        data.ground = linear(f.colour, f.density);
        data.taper = Vec4::new(f.base, f.thickness.recip(), 0., 0.);
    }
    for (i, volume) in air.volumes.iter().enumerate() {
        let span = Vec3::from_array(volume.size);
        let centre = Vec3::from_array(volume.position);
        data.volumes[i] = centre.extend(span.max_element() * 0.5);
        data.profile[i] = Vec4::new(2. / span.x, 2. / span.y, 2. / span.z, volume.density);
        data.radiance[i] = linear(volume.colour, volume.radiance);
    }
    for (i, lamp) in air.lamps.iter().enumerate() {
        data.centres[i] = lamp.centre;
        data.tints[i] = lamp.tint;
    }
    for (i, shadow) in air.shadows.iter().enumerate() {
        data.origins[i] = shadow.origin;
        data.axes[i] = shadow.axis;
    }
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
    let group = device.create_bind_group(
        "mist",
        &pass.layout,
        &BindGroupEntries::sequential((&pass.field, depth)),
    );
    let mut render = ctx
        .command_encoder()
        .begin_render_pass(&RenderPassDescriptor {
            label: Some("mist"),
            color_attachments: &[Some(target.get_color_attachment())],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
    render.set_pipeline(&pass.pipeline);
    render.set_bind_group(0, &group, &[]);
    // Occlude the surface first, then add air and local light in front of it.
    if !air.shadows.is_empty() {
        render.draw(0..4, 0..air.shadows.len() as u32);
    }
    let layer = SHADOWS as u32;
    let lamps = layer + 1;
    let volumes = lamps + LIGHTS as u32;
    if air.layer.is_some() || air.ground.is_some() {
        render.draw(0..4, layer..lamps);
    }
    if !air.volumes.is_empty() {
        render.draw(0..4, volumes..volumes + air.volumes.len() as u32);
    }
    if !air.lamps.is_empty() {
        render.draw(0..4, lamps..lamps + air.lamps.len() as u32);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn drifting_clouds_close_exactly_without_a_history_buffer() {
        let wind = [-0.25, 1.];
        assert_eq!(drift(wind, 60), [511.75, 1.]);
        assert_eq!(drift(wind, 17), drift(wind, 17 + 2048 * 60));
        assert_eq!(drift(wind, 1), drift(wind, (1u64 << 22) * 2048 * 60 + 1));
    }
}
