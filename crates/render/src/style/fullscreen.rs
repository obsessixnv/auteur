//! Write one full-screen triangle, optionally retaining the earlier colour.
use bevy::{
    prelude::default,
    render::{
        render_resource::*,
        renderer::{RenderContext, RenderDevice},
    },
};

pub(super) fn pipeline(
    device: &RenderDevice,
    module: &ShaderModule,
    layout: &BindGroupLayout,
    entry: &str,
    format: TextureFormat,
    write_mask: ColorWrites,
    count: usize,
) -> RenderPipeline {
    let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
        label: Some(entry),
        bind_group_layouts: &[Some(layout)],
        immediate_size: 0,
    });
    let target = ColorTargetState {
        format,
        blend: None,
        write_mask,
    };
    device.create_render_pipeline(&RawRenderPipelineDescriptor {
        label: Some(entry),
        layout: Some(&bindings),
        vertex: RawVertexState {
            module,
            entry_point: Some("screen"),
            compilation_options: default(),
            buffers: &[],
        },
        fragment: Some(RawFragmentState {
            module,
            entry_point: Some(entry),
            compilation_options: default(),
            targets: &vec![Some(target); count],
        }),
        primitive: default(),
        depth_stencil: None,
        multisample: default(),
        multiview_mask: None,
        cache: None,
    })
}

pub(super) fn draw(
    ctx: &mut RenderContext,
    pipeline: &RenderPipeline,
    input: &BindGroup,
    output: &TextureView,
    preserve: bool,
) {
    write(ctx, pipeline, input, [output], preserve);
}

pub(super) fn write<const N: usize>(
    ctx: &mut RenderContext,
    pipeline: &RenderPipeline,
    input: &BindGroup,
    outputs: [&TextureView; N],
    preserve: bool,
) {
    let mut pass = ctx
        .command_encoder()
        .begin_render_pass(&RenderPassDescriptor {
            label: Some("fullscreen"),
            color_attachments: &outputs.map(|view| {
                Some(RenderPassColorAttachment {
                    view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: Operations {
                        load: if preserve {
                            LoadOp::Load
                        } else {
                            LoadOp::Clear(default())
                        },
                        store: StoreOp::Store,
                    },
                })
            }),
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
    pass.set_pipeline(pipeline);
    pass.set_bind_group(0, input, &[]);
    pass.draw(0..3, 0..1);
}
