use super::*;
use bevy::{asset::RenderAssetUsages, ecs::system::SystemState, mesh::Indices};

fn mesh() -> Mesh {
    Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::default(),
    )
}

#[test]
fn tlas_rows_match_world_space_under_rotation_translation_and_scale() {
    for seed in 0..32 {
        let t = (seed as f32 + 1.) / 32.;
        let rotation = Quat::from_rotation_x(2. * t) * Quat::from_rotation_z(-4. * t);
        let scale = Vec3::new(0.5 + t, 3. - t, 0.9);
        let translation = Vec3::new(7. * t, 1. - t, -5.);
        let matrix = Mat4::from_scale_rotation_translation(scale, rotation, translation);
        let rows = rows(matrix).unwrap();
        for p in [Vec3::ZERO, Vec3::X, Vec3::Y, Vec3::Z, Vec3::new(t, -3., 1.)] {
            let got = Vec3::from_array(std::array::from_fn(|i| {
                Vec4::from_array(rows.as_chunks::<4>().0[i]).dot(p.extend(1.))
            }));
            let expected = rotation * (scale * p) + translation;
            assert!(
                got.abs_diff_eq(expected, 0.000005),
                "seed {seed}: {got} vs {expected}"
            );
        }
    }
    assert!(rows(Mat4::ZERO).is_err());
}

#[test]
fn four_weight_skin_uses_world_joints_and_inverse_binds() {
    let mut app = App::new();
    app.init_resource::<Assets<SkinnedMeshInverseBindposes>>()
        .init_resource::<Assets<Mesh>>()
        .init_resource::<Assets<Image>>()
        .init_resource::<Assets<StandardMaterial>>()
        .add_message::<AssetEvent<Mesh>>()
        .add_message::<AssetEvent<Image>>();
    let world = app.world_mut();
    let mut state = SystemState::<Sources>::new(world);
    for seed in 0..32 {
        let t = (seed as f32 + 1.) / 33.;
        let rest = [Vec3::X, Vec3::Y, Vec3::Z, Vec3::new(-1., 2., t)];
        let inverse = rest.map(|p| Mat4::from_translation(-p));
        let joints = rest.map(|p| {
            let r = Quat::from_rotation_z(t + p.x) * Quat::from_rotation_y(p.z - t);
            let d = p * t + Vec3::new(0.1, 0.7, -0.5);
            world
                .spawn(GlobalTransform::from(Mat4::from_rotation_translation(r, d)))
                .id()
        });
        let skin = SkinnedMesh {
            joints: joints.to_vec(),
            inverse_bindposes: world
                .resource_mut::<Assets<SkinnedMeshInverseBindposes>>()
                .add(inverse.to_vec()),
        };
        let pose = state.get_mut(world).unwrap().pose(&skin).unwrap();
        let indices = [2, 1, 3, 0];
        let weights = [0.5 * t, 0.25, 0.5 * (1. - t), 0.25];
        let skin_mesh = mesh()
            .with_inserted_attribute(
                Mesh::ATTRIBUTE_JOINT_INDEX,
                VertexAttributeValues::Uint16x4(vec![indices; 3]),
            )
            .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT, vec![weights; 3]);
        let points = [[-0.2, 0.1, t], [1., -1., 2.], [0., t, -1.]];
        let vertices = deform(&skin_mesh, &points, &pose).unwrap();
        for (src, &got) in points.into_iter().zip(vertices.as_float3().unwrap()) {
            let mut expected = Vec3::ZERO;
            for (bone, weight) in indices.into_iter().zip(weights) {
                let p = rest[usize::from(bone)];
                let r = Quat::from_rotation_z(t + p.x) * Quat::from_rotation_y(p.z - t);
                let d = p * t + Vec3::new(0.1, 0.7, -0.5);
                expected += (r * (Vec3::from_array(src) - p) + d) * weight;
            }
            assert!(
                Vec3::from_array(got).abs_diff_eq(expected, 0.000003),
                "seed {seed}"
            );
        }
        assert!(deform(&skin_mesh, &points, &pose[..3]).is_err());
    }
}

#[test]
fn albedo_decodes_then_averages_and_survives_render_only_extraction() {
    let mut images = Assets::<Image>::default();
    let mut maps = material::Maps::default();
    for seed in 0u8..32 {
        let t = f32::from(seed) / 31.;
        let pixels = [seed * 7, 240 - seed * 5, seed * 3];
        let image = |data, format| {
            Image::new(
                Extent3d {
                    width: 2,
                    height: 1,
                    depth_or_array_layers: 1,
                },
                TextureDimension::D2,
                data,
                format,
                RenderAssetUsages::RENDER_WORLD,
            )
        };
        let [r, g, b] = pixels;
        let mut colour = image(
            vec![r, g, b, 255, 255, 0, 255, 255],
            TextureFormat::Rgba8UnormSrgb,
        );
        colour.data.as_mut().unwrap().extend([0, 0, 0, 255]);
        colour.texture_descriptor.mip_level_count = 2;
        let rgb = images.add(colour);
        let finish = images.add(image(
            vec![0, 255, r, 255, 0, 25, b, 255],
            TextureFormat::Rgba8Unorm,
        ));
        let mat = StandardMaterial {
            base_color: Color::linear_rgb(1., 0.6, 0.2),
            base_color_texture: Some(rgb.clone()),
            metallic_roughness_texture: Some(finish.clone()),
            metallic: t,
            ..default()
        };
        let linear = Color::srgb_u8(r, g, b).to_linear();
        let metal = t * (f32::from(r) + f32::from(b)) / 510.;
        let expected = Vec3::new(
            1. + linear.red,
            linear.green * 0.6,
            (1. + linear.blue) * 0.2,
        ) * (0.5 * (1. - metal));
        let got = maps.surface(&mat, &images);
        assert!(
            got.abs_diff_eq(expected, 0.000001),
            "seed {seed}: {got} vs {expected}"
        );
        for handle in [&rgb, &finish] {
            images.get_mut_untracked(handle).unwrap().data.take();
        }
        assert_eq!(maps.surface(&mat, &images), got);
        images.get_mut_untracked(&rgb).unwrap().data = Some(vec![0; 8]);
        maps.invalidate([AssetEvent::Modified { id: rgb.id() }].iter());
        assert_eq!(maps.surface(&mat, &images), Vec3::ZERO);
    }
}

#[test]
fn primitive_order_matches_both_index_formats_and_unindexed_triangles() {
    let limits = WgpuLimits::default().using_minimum_supported_acceleration_structure_values();
    let points = [[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., 0., 1.]];
    let expected = [[0., 0., -1., 0.], [1., 0., 0., 0.], [0.; 4]];
    for indices in [
        Indices::U16(vec![0, 2, 1, 0, 2, 3, 0, 0, 0]),
        Indices::U32(vec![0, 2, 1, 0, 2, 3, 0, 0, 0]),
    ] {
        let format = IndexFormat::from(&indices);
        let flat: Vec<_> = indices.iter().map(|i| points[i]).collect();
        let indexed = mesh().with_inserted_indices(indices);
        assert_eq!(
            descriptor(&limits, &indexed, 4).unwrap().index_format,
            Some(format)
        );
        assert_eq!(normals(&indexed, &points), expected);
        assert_eq!(normals(&mesh(), &flat), expected);
    }
}

#[test]
fn triangle_colour_loss_uses_all_three_painted_corners() {
    let colours = [
        [0., 0., 1., 1.],
        [0., 1., 1., 1.],
        [0., 0., 0., 1.],
        [1.; 4],
    ];
    let points = [[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., 0., 1.]];
    let indexed = mesh()
        .with_inserted_indices(Indices::U32(vec![2, 0, 1, 3, 3, 3, 2, 2, 2]))
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, colours.to_vec());
    let flat = mesh().with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, colours[..3].to_vec());
    let out = normals(&indexed, &points);
    assert_eq!(out[0], normals(&flat, &points[..3])[0]);
    assert_eq!(out[0][3] as u32, 255 | (170 << 8) | (85 << 16));
    assert_eq!(out[1][3], 0.);
    assert_eq!(out[2][3] as u32, 0x00ff_ffff);
}

#[test]
fn refuse_out_of_range_indices_and_device_limits_before_build() {
    let mut limits = WgpuLimits::default().using_minimum_supported_acceleration_structure_values();
    assert_eq!(capacity(&limits, 0).unwrap(), 1);
    assert!(descriptor(&limits, &mesh(), 0).is_err());
    assert!(descriptor(&limits, &mesh(), 4).is_err());
    let bad = mesh().with_inserted_indices(Indices::U32(vec![0, 1, 3]));
    assert!(descriptor(&limits, &bad, 3).is_err());
    limits.max_tlas_instance_count = u32::MAX;
    limits.max_storage_buffer_binding_size = 1 << 29;
    limits.max_buffer_size = 1 << 29;
    assert_eq!(capacity(&limits, 1 << 24).unwrap(), 1 << 24);
    assert!(capacity(&limits, (1 << 24) + 1).is_err());
    limits.max_tlas_instance_count = 3;
    assert!(capacity(&limits, 4).is_err());
    limits.max_storage_buffer_binding_size = 32;
    assert!(capacity(&limits, 2).is_ok());
    assert!(capacity(&limits, 3).is_err());
    limits.max_blas_primitive_count = 3;
    assert!(descriptor(&limits, &mesh(), 3).is_ok());
    assert!(descriptor(&limits, &mesh(), 6).is_err());
    limits.max_buffer_size = 35;
    assert!(descriptor(&limits, &mesh(), 3).is_err());
    limits.max_buffer_size = 36;
    assert!(descriptor(&limits, &mesh(), 3).is_ok());
    limits.max_blas_geometry_count = 0;
    assert!(descriptor(&limits, &mesh(), 3).is_err());
}
