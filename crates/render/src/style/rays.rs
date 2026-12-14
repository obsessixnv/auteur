//! Local, one-bounce indirect lighting through Bevy's experimental
//! hardware ray queries. The only state shared with the main app is a
//! record of whether the pass executed or encountered a device error.
mod geometry;
mod pipeline;

use bevy::{
    core_pipeline::{Core3dSystems, schedule::Core3d},
    prelude::*,
    render::{
        RenderApp, RenderStartup,
        render_resource::{WgpuFeatures, WgpuLimits},
        renderer::RenderDevice,
    },
};
use std::sync::{
    Arc, OnceLock,
    atomic::{AtomicU64, Ordering},
};

#[derive(Default)]
struct Execution {
    draws: AtomicU64,
    error: OnceLock<String>,
}

#[derive(Resource, Clone, Default)]
struct Status(Arc<Execution>);

impl Status {
    fn fail(&self, reason: impl Into<String>) {
        self.0.error.get_or_init(|| reason.into());
    }

    fn failed(&self) -> bool {
        self.0.error.get().is_some()
    }

    fn check(&self) -> crate::Result<()> {
        if let Some(message) = self.0.error.get() {
            return Err(message.clone().into());
        }
        Ok(())
    }

    fn record(&self) {
        self.0.draws.fetch_add(1, Ordering::Release);
    }

    fn count(&self) -> u64 {
        self.0.draws.load(Ordering::Acquire)
    }
}

/// A missing render system must never leave a successful raster film
/// labelled as ray traced. Off-screen draws are synchronous.
pub(crate) struct Ticket(Status, u64);

impl Ticket {
    pub(crate) fn verify(self) -> crate::Result<()> {
        self.0.check()?;
        if self.0.count() == self.1 {
            return Err("ray lighting did not execute on this view".into());
        }
        Ok(())
    }
}

pub(crate) fn ticket(world: &World) -> Option<Ticket> {
    let status = world.get_resource::<Status>()?;
    Some(Ticket(status.clone(), status.count()))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, SystemSet)]
pub(super) struct Light;

pub(super) fn install(app: &mut App) {
    let status = Status::default();
    app.insert_resource(status.clone());
    geometry::install(app);
    app.sub_app_mut(RenderApp)
        .insert_resource(status)
        .add_systems(RenderStartup, pipeline::init)
        .add_systems(
            Core3d,
            pipeline::light
                .in_set(Light)
                .in_set(Core3dSystems::PostProcess),
        );
}

fn available(features: WgpuFeatures, limits: &WgpuLimits) -> bool {
    features.contains(WgpuFeatures::EXPERIMENTAL_RAY_QUERY)
        && limits.max_tlas_instance_count != 0
        && limits.max_blas_geometry_count != 0
        && limits.max_blas_primitive_count != 0
        && limits.max_acceleration_structures_per_shader_stage != 0
        && limits.max_storage_buffers_per_shader_stage >= 2
}

fn supported(device: &RenderDevice) -> bool {
    available(device.features(), &device.limits())
}

pub(super) fn check(world: &World) -> crate::Result<()> {
    if !supported(world.resource::<RenderDevice>()) {
        return Err("ray lighting requires hardware with EXPERIMENTAL_RAY_QUERY and acceleration structures. Use --render pbr or --render judge on this adapter".into());
    }
    world.resource::<Status>().check()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn missing_features_and_failed_passes_do_not_fall_back_to_raster() {
        let f = WgpuFeatures::EXPERIMENTAL_RAY_QUERY;
        for i in 1..=24 {
            let limits = WgpuLimits {
                max_tlas_instance_count: i * 8191,
                max_blas_geometry_count: i * 127,
                max_blas_primitive_count: i * 4093,
                max_acceleration_structures_per_shader_stage: i,
                ..default()
            };
            assert!(available(f, &limits));
            assert!(!available(WgpuFeatures::empty(), &limits));
            for j in 0..5 {
                let mut bad = limits.clone();
                match j {
                    0 => bad.max_tlas_instance_count = 0,
                    1 => bad.max_blas_geometry_count = 0,
                    2 => bad.max_blas_primitive_count = 0,
                    3 => bad.max_acceleration_structures_per_shader_stage = 0,
                    _ => bad.max_storage_buffers_per_shader_stage = 1,
                }
                assert!(!available(f, &bad));
            }
            let mut world = World::new();
            let status = Status::default();
            world.insert_resource(status.clone());
            for _ in 0..i {
                let previous = ticket(&world).unwrap();
                status.record();
                previous.verify().unwrap();
            }
            assert!(ticket(&world).unwrap().verify().is_err());
            let frame = ticket(&world).unwrap();
            status.fail("scene import failed");
            status.record();
            assert!(
                frame
                    .verify()
                    .unwrap_err()
                    .to_string()
                    .contains("scene import failed")
            );
        }
    }
}
