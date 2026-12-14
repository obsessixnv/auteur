use bevy::{
    prelude::*,
    render::{
        renderer::initialize_renderer,
        settings::{WgpuFeatures, WgpuSettings},
    },
};
fn main() {
    let settings = WgpuSettings {
        disabled_features: Some(WgpuFeatures::MULTI_DRAW_INDIRECT_COUNT),
        ..default()
    };
    let r = bevy::tasks::block_on(initialize_renderer(
        settings.backends.unwrap(),
        None,
        &settings,
    ));
    println!("{} {:?}, {}", r.2.name, r.2.backend, r.2.driver_info);
    let enabled =
        r.0.features()
            .contains(WgpuFeatures::EXPERIMENTAL_RAY_QUERY);
    println!("EXPERIMENTAL_RAY_QUERY {enabled}");
    let l = r.0.limits();
    println!(
        "blas geometry {} primitives {} tlas instance {} AS bindings {}",
        l.max_blas_geometry_count,
        l.max_blas_primitive_count,
        l.max_tlas_instance_count,
        l.max_acceleration_structures_per_shader_stage
    );
    assert!(enabled);
}
