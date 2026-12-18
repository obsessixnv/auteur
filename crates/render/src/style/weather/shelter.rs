//! Shared, non-periodic mask for airborne weather and deferred rings.
use bevy::{
    prelude::*,
    render::{RenderApp, extract_resource::ExtractResource, render_resource::ShaderType},
};
use store::lighting::{Lighting, MAX_SHELTERS, Shelter};

#[derive(Resource, Clone, ExtractResource)]
#[extract_app(RenderApp)]
pub(in crate::style) struct Volumes(Vec<Shelter>);

pub(super) fn place(world: &mut World, lighting: Option<&Lighting>) {
    let next = lighting
        .into_iter()
        .flat_map(|l| l.shelters.values())
        .take(MAX_SHELTERS);
    if let Some(mut resource) = world.get_resource_mut::<Volumes>() {
        if !resource.0.iter().eq(next.clone()) {
            // Extract an empty list on the edit that removes the last box.
            // Removing the resource would leave the render world stale.
            resource.0.clear();
            resource.0.extend(next.copied());
        }
    } else if next.clone().next().is_some() {
        world.insert_resource(Volumes(next.copied().collect()));
    }
}

// Keep in step with Cover in shelter.wgsl. Vec4s have uniform array stride 16.
const _: () = assert!(MAX_SHELTERS == 32);

#[derive(ShaderType, Default, PartialEq)]
pub(in crate::style) struct Uniform {
    low_count: Vec4,
    high: Vec4,
    lo: [Vec4; MAX_SHELTERS],
    hi: [Vec4; MAX_SHELTERS],
}

impl Uniform {
    pub(in crate::style) fn nearby(volumes: Option<&Volumes>, eye: Vec3, reach: f32) -> Self {
        let mut data = Self::default();
        let Some(volumes) = volumes else {
            return data;
        };
        let mut count = 0;
        let mut low = Vec3::splat(f32::MAX);
        let mut high = Vec3::splat(f32::MIN);
        for s in &volumes.0 {
            let centre = Vec3::from_array(s.position) - eye;
            let half = Vec3::from_array(s.size) * 0.5;
            if (centre.abs() - half).max_element() > reach {
                continue;
            }
            let a = centre - half;
            let b = centre + half;
            low = low.min(a);
            high = high.max(b);
            data.lo[count] = a.extend(0.);
            data.hi[count] = b.extend(0.);
            count += 1;
        }
        if count > 0 {
            data.low_count = low.extend(count as f32);
            data.high = high.extend(0.);
        }
        data
    }
}

#[test]
fn order_filter_and_clear_boxes_without_wrapping_to_the_camera() {
    let mut world = World::new();
    let lighting = store::parse(
        "1.body static\n1.shape ball .2\n\
         4.shelter 2 3 4\n4.position 4064 4 1\n\
         7.shelter 4 6 8\n7.position 4098 5 -1\n\
         3.shelter 8 4 4\n3.position 4116 2 1\nworld.complete\n",
    )
    .unwrap()
    .lighting;
    let pack =
        |w: &World| Uniform::nearby(w.get_resource::<Volumes>(), Vec3::new(4096., 4., 1.), 17.);
    place(&mut world, Some(&lighting));
    let data = pack(&world);
    // The nearest face of the first box is in range even though its centre
    // lies beyond the weather radius. The box one cell west stays away.
    assert_eq!(data.lo[0], Vec4::new(16., -4., -2., 0.));
    assert_eq!(data.hi[1], Vec4::new(4., 4., 2., 0.));
    assert_eq!(data.low_count, Vec4::new(0., -4., -6., 2.));
    assert_eq!(data.high, Vec4::new(24., 4., 2., 0.));
    place(&mut world, None);
    assert!(pack(&world) == Uniform::default());
}
