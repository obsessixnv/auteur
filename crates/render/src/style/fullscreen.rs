//! Write one full-screen triangle, optionally retaining the earlier colour.
use bevy::{
    prelude::default,
    render::{render_resource::*, renderer::RenderContext},
};

pub(super) fn draw(
    ctx: &mut RenderContext,
    pipeline: &RenderPipeline,
    input: &BindGroup,
    output: &TextureView,
    preserve: bool,
) {
    let mut pass = ctx
        .command_encoder()
        .begin_render_pass(&RenderPassDescriptor {
            label: Some("fullscreen"),
            color_attachments: &[Some(RenderPassColorAttachment {
                view: output,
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
