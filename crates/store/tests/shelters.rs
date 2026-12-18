//! A live edit to cover must leave the running scene alone.
use kernel::{Input, Kernel};
use std::{fs, path::Path};
use store::{Store, director_path};

#[test]
fn insert_move_resize_remove_and_lock_shelters() {
    let path =
        Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("roof-{}.world", std::process::id()));
    let update = |shelter: &str| {
        fs::write(
            &path,
            format!("1.body dynamic\n1.shape ball .2\n1.position 0 5 0\n{shelter}world.complete\n"),
        )
        .unwrap();
    };
    update("");
    let mut store = Store::open(&path).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let first = "7.shelter 4 3 2\n7.position 0 1.4 0\n";
    update(first);
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 2);
    assert_eq!(store.world().lighting.shelters[&7].size, [4., 3., 2.]);
    let moved = "7.shelter 2 3 5\n7.position 3 1.4 4\n";
    update(moved);
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 2);
    let new = store.world().lighting.shelters[&7];
    assert_eq!(new.size, [2., 3., 5.]);
    assert_eq!(new.position, [3., 1.4, 4.]);
    assert!(store.sync(&mut kernel).unwrap().is_empty());
    update("7.shelter 2 3 0\n7.position 1 4 8\n");
    assert!(store.sync(&mut kernel).is_err());
    assert_eq!(store.world().lighting.shelters[&7], new);
    update("");
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 2);
    assert!(store.world().lighting.shelters.is_empty());
    assert_eq!(kernel.state_hash(), hash);

    update(first);
    fs::write(director_path(&path), "8.fixed 7.position\n").unwrap();
    let mut locked = Store::open(&path).unwrap();
    update(moved);
    let err = locked.sync(&mut kernel).unwrap_err().to_string();
    assert!(err.contains("fixed") && err.contains("7.position"), "{err}");
    assert_eq!(locked.world().lighting.shelters[&7].size, [4., 3., 2.]);
    assert_eq!(kernel.state_hash(), hash);
    fs::remove_file(director_path(&path)).unwrap();
    fs::remove_file(path).unwrap();
}
