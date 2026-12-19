//! Bevy's GPU light culling appends point and spot lights with atomic increments.
//! Keep the selected lights but give every cluster a stable summation order.
use bevy::{
    core_pipeline::{Core3d, Core3dSystems},
    light::cluster::GlobalClusterSettings,
    pbr::{
        ExtractedPointLight, GlobalClusterableObjectMeta, PointAndSpotLightViewEntities,
        ViewClusterBindings, prepare_lights,
    },
    prelude::*,
    render::{
        Render, RenderApp, RenderSystems,
        extract_component::{ExtractComponent, ExtractComponentPlugin},
        render_resource::*,
        renderer::{RenderContext, RenderDevice, RenderQueue, ViewQuery},
        view::RenderShadowMapVisibleEntities,
    },
};

// Bevy entities can be recycled in a different order when seeking. A
// lamp's authored owner keeps its identity across those replacements.
#[derive(Component, Clone, Copy, ExtractComponent)]
#[extract_app(RenderApp)]
pub(crate) struct Lamp(pub u64);

pub(super) fn install(app: &mut App) {
    if app.get_sub_app(RenderApp).is_some() {
        app.add_plugins(ExtractComponentPlugin::<Lamp>::default());
        app.sub_app_mut(RenderApp).add_systems(
            Render,
            retire_shadow_views
                .in_set(RenderSystems::CreateViews)
                .before(prepare_lights),
        );
        app.sub_app_mut(RenderApp).add_systems(
            Core3d,
            order
                .after(Core3dSystems::Prepass)
                .before(Core3dSystems::MainPass),
        );
    }
}

type LightViews<'a> = (
    Entity,
    &'a PointAndSpotLightViewEntities,
    Option<&'a ExtractedPointLight>,
);
type WithoutCasters = (With<Lamp>, Without<RenderShadowMapVisibleEntities>);

// After a lamp leaves the frustum, Bevy 0.20.1 can retain its extracted
// light or its cube views for longer than the six caster lists. Retire
// both together so prepare_lights cannot recreate a cube without lists.
// Bevy recreates them when the lamp is next visible.
fn retire_shadow_views(mut commands: Commands, stale: Query<LightViews<'_>, WithoutCasters>) {
    for (entity, views, light) in &stale {
        if light.is_some_and(|light| light.shadow_maps_enabled)
            || (light.is_none() && !views.is_empty())
        {
            commands
                .entity(entity)
                .remove::<(ExtractedPointLight, PointAndSpotLightViewEntities)>();
        }
    }
}

const LABEL: &str = "local light order";

// Bevy 0.20.1 uses two uvec4s per cluster in storage buffers. The first
// three words are the index list offset, point count and spot count.
type Header = [UVec4; 2];

struct Pass {
    layout: BindGroupLayout,
    pipeline: ComputePipeline,
    owners: Vec<u64>,
    slots: Vec<usize>,
    ranks: RawBufferVec<u32>,
}

impl Pass {
    fn new(device: &RenderDevice) -> Self {
        let module = device.create_and_validate_shader_module(ShaderModuleDescriptor {
            label: Some(LABEL),
            source: ShaderSource::Wgsl(include_str!("order.wgsl").into()),
        });
        let layout = device.create_bind_group_layout(
            LABEL,
            &BindGroupLayoutEntries::sequential(
                ShaderStages::COMPUTE,
                (
                    binding_types::storage_buffer_read_only::<Header>(false),
                    binding_types::storage_buffer::<u32>(false),
                    binding_types::storage_buffer_read_only::<u32>(false),
                ),
            ),
        );
        let bindings = device.create_pipeline_layout(&PipelineLayoutDescriptor {
            label: Some(LABEL),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = device.create_compute_pipeline(&RawComputePipelineDescriptor {
            label: Some(LABEL),
            layout: Some(&bindings),
            module: &module,
            entry_point: Some("order"),
            compilation_options: default(),
            cache: None,
        });
        Self {
            layout,
            pipeline,
            owners: Vec::new(),
            slots: Vec::new(),
            ranks: RawBufferVec::new(BufferUsages::STORAGE),
        }
    }

    fn refresh(
        &mut self,
        lights: &GlobalClusterableObjectMeta,
        lamps: &Query<&Lamp>,
        device: &RenderDevice,
        queue: &RenderQueue,
    ) {
        let keys = &mut self.owners;
        let indices = &lights.entity_to_index;
        let mut changed = keys.len() != indices.len();
        keys.resize(indices.len(), 0);
        // Bevy assigns a dense slot to each visible render entity. Walk
        // in any order, but always address the slot the shader will read.
        for (&entity, &index) in indices {
            let owner = lamps.get(entity).map_or(index as u64, |lamp| lamp.0);
            if keys[index] != owner {
                keys[index] = owner;
                changed = true;
            }
        }
        if changed {
            // Upload one compact rank per slot only on a change of owners.
            self.slots.clear();
            self.slots.extend(0..keys.len());
            self.slots.sort_unstable_by_key(|&slot| (keys[slot], slot));
            let ranks = self.ranks.values_mut();
            ranks.resize(keys.len(), 0);
            for (rank, &slot) in self.slots.iter().enumerate() {
                ranks[slot] = rank as u32;
            }
            self.ranks.write_buffer(device, queue);
        }
    }
}

fn order(
    settings: Option<Res<GlobalClusterSettings>>,
    cluster: (Option<Res<GlobalClusterableObjectMeta>>, Query<&Lamp>),
    view: ViewQuery<Option<&ViewClusterBindings>>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    mut saved: Local<Option<Pass>>,
    mut ctx: RenderContext,
) {
    let (Some(lights), lamps) = cluster else {
        return;
    };
    if settings.is_none_or(|s| s.gpu_clustering.is_none()) || lights.entity_to_index.len() < 2 {
        return;
    }
    let Some(bindings) = view.into_inner() else {
        return;
    };
    let (Some(BindingResource::Buffer(headers)), Some(indices)) = (
        bindings.offsets_and_counts_binding(),
        bindings.clusterable_object_index_lists_binding(),
    ) else {
        return;
    };
    let bytes = headers
        .size
        .map_or_else(|| headers.buffer.size() - headers.offset, |size| size.get());
    let count = (bytes / size_of::<Header>() as u64) as u32;
    if count == 0 {
        return;
    }
    let pass = saved.get_or_insert_with(|| Pass::new(&device));
    pass.refresh(&lights, &lamps, &device, &queue);
    let group = device.create_bind_group(
        LABEL,
        &pass.layout,
        &[
            BindGroupEntry {
                binding: 0,
                resource: BindingResource::Buffer(headers),
            },
            BindGroupEntry {
                binding: 1,
                resource: indices,
            },
            BindGroupEntry {
                binding: 2,
                resource: pass.ranks.binding().unwrap(),
            },
        ],
    );
    let mut compute = ctx
        .command_encoder()
        .begin_compute_pass(&ComputePassDescriptor {
            label: Some(LABEL),
            timestamp_writes: None,
        });
    compute.set_pipeline(&pass.pipeline);
    compute.set_bind_group(0, &group, &[]);
    compute.dispatch_workgroups(count.div_ceil(64), 1, 1);
}
