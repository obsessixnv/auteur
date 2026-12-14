//! Both passes run in linear HDR, before bloom and tone mapping. Synchronous
//! WGSL compilation allows the experimental extension to be declared directly.
use super::{Status, geometry::Scene, supported};
use bevy::{
    core_pipeline::prepass::ViewPrepassTextures,
    prelude::*,
    render::{
        render_resource::{
            binding_types::{
                acceleration_structure, storage_buffer_read_only, texture_2d, texture_depth_2d,
                uniform_buffer,
            },
            *,
        },
        renderer::{RenderContext, RenderDevice, ViewQuery},
        view::{ViewTarget, ViewUniform, ViewUniformOffset, ViewUniforms},
    },
};

struct Pass {
    layout: BindGroupLayout,
    pipeline: RenderPipeline,
}

const HDR: TextureFormat = TextureFormat::Rgba16Float;

#[derive(Resource)]
pub(super) struct Light {
    bounce: Pass,
    denoise: Pass,
}

pub(super) fn init(mut commands: Commands, device: Res<RenderDevice>) {
    if !supported(&device) {
        return;
    }
    let sun = super::super::SUN
        .normalize()
        .to_array()
        .map(|x| x.to_string())
        .join(",");
    let shader = include_str!("diffuse.wgsl")
        .replace("SUN_DIRECTION", &sun)
        .replace("SUN_ILLUMINANCE", &format!("{:.1}", super::super::LUX));
    let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
        label: Some("ray indirect light"),
        source: ShaderSource::Wgsl(shader.into()),
    });
    let pipeline = |entry: &'static str, entries: &[BindGroupLayoutEntry]| {
        let layout = device.create_bind_group_layout(entry, entries);
        let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
            label: Some(entry),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = device.create_render_pipeline(&RawRenderPipelineDescriptor {
            label: Some(entry),
            layout: Some(&bindings),
            vertex: RawVertexState {
                module: &module,
                entry_point: Some("fullscreen"),
                compilation_options: default(),
                buffers: &[],
            },
            fragment: Some(RawFragmentState {
                module: &module,
                entry_point: Some(entry),
                compilation_options: default(),
                targets: &[Some(ColorTargetState {
                    format: HDR,
                    blend: None,
                    write_mask: ColorWrites::ALL,
                })],
            }),
            primitive: default(),
            depth_stencil: None,
            multisample: default(),
            multiview_mask: None,
            cache: None,
        });
        Pass { layout, pipeline }
    };
    let texture = || texture_2d(TextureSampleType::Float { filterable: false });
    let bounce = pipeline(
        "gather",
        &BindGroupLayoutEntries::sequential(
            ShaderStages::FRAGMENT,
            (
                uniform_buffer::<ViewUniform>(true),
                texture_depth_2d(),
                texture(),
                acceleration_structure(),
                storage_buffer_read_only::<Vec4>(false),
                storage_buffer_read_only::<Vec4>(false),
            ),
        ),
    );
    let denoise = pipeline(
        "apply_light",
        &BindGroupLayoutEntries::with_indices(
            ShaderStages::FRAGMENT,
            (
                (1, texture_depth_2d()),
                (2, texture()),
                (6, texture()),
                (7, texture()),
            ),
        ),
    );
    commands.insert_resource(Light { bounce, denoise });
}

impl Pass {
    fn draw(
        &self,
        ctx: &mut RenderContext,
        bindings: &BindGroup,
        offsets: &[u32],
        output: &TextureView,
    ) {
        let mut pass = ctx
            .command_encoder()
            .begin_render_pass(&RenderPassDescriptor {
                label: Some("indirect illumination"),
                color_attachments: &[Some(RenderPassColorAttachment {
                    view: output,
                    depth_slice: None,
                    resolve_target: None,
                    ops: Operations {
                        load: LoadOp::Clear(default()),
                        store: StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
        pass.set_pipeline(&self.pipeline);
        pass.set_bind_group(0, bindings, offsets);
        pass.draw(0..3, 0..1);
    }
}

fn temp(device: &RenderDevice, size: Extent3d) -> TextureView {
    device
        .create_texture(&TextureDescriptor {
            label: Some("ray estimates"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: TextureDimension::D2,
            format: HDR,
            usage: TextureUsages::RENDER_ATTACHMENT | TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
        })
        .create_view(&default())
}

#[derive(Default)]
pub(super) struct Scratch(Option<(Extent3d, TextureView)>);

#[derive(bevy::ecs::system::SystemParam)]
pub(super) struct Inputs<'w> {
    layer: Option<Res<'w, Light>>,
    scene: Option<Res<'w, Scene>>,
    device: Res<'w, RenderDevice>,
    status: Res<'w, Status>,
    cameras: Res<'w, ViewUniforms>,
}

pub(super) fn light(
    view: ViewQuery<(&ViewTarget, &ViewUniformOffset, &ViewPrepassTextures)>,
    inputs: Inputs,
    mut cache: Local<Scratch>,
    mut ctx: RenderContext,
) {
    let (target, index, prepass) = view.into_inner();
    let Inputs {
        layer,
        scene,
        device,
        status,
        cameras,
    } = inputs;
    if status.failed() || !supported(&device) {
        return;
    }
    let (Some(light), Some(scene), Some(uniform), Some(depth), Some(normals)) = (
        layer,
        scene,
        cameras.uniforms.binding(),
        prepass.depth_only_view(),
        prepass.normal_view(),
    ) else {
        return status.fail("missing ray scene, camera or geometry prepass");
    };
    let size = target.main_texture().size();
    if target.main_texture_format() != HDR || size != prepass.size {
        return status.fail("ray lighting needs matching depth, normals and HDR camera dimensions");
    }
    if cache.0.as_ref().is_none_or(|(old, _)| *old != size) {
        cache.0 = Some((size, temp(&device, size)));
    }
    let scratch = &cache.0.as_ref().unwrap().1;
    let input = device.create_bind_group(
        "indirect light inputs",
        &light.bounce.layout,
        &BindGroupEntries::sequential((
            uniform,
            depth,
            normals,
            scene.tlas.as_binding(),
            scene.colours.as_entire_binding(),
            scene.normals.as_entire_binding(),
        )),
    );
    light
        .bounce
        .draw(&mut ctx, &input, &[index.offset], scratch);
    let frame = target.post_process_write();
    let combine = device.create_bind_group(
        "indirect light blend",
        &light.denoise.layout,
        &BindGroupEntries::with_indices((
            (1, depth),
            (2, normals),
            (6, frame.source),
            (7, scratch),
        )),
    );
    light
        .denoise
        .draw(&mut ctx, &combine, &[], frame.destination);
    status.record();
}
