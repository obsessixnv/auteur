//! The scene section of a snapshot has a single contact policy.
//! Changes inside the recorded timeline remain separate, ordered edits.
use kernel::{ContactMode, Edit, Input, Kernel, Scene, Snapshot};

#[test]
fn one_contact_mode_per_scene_even_in_a_snapshot() {
    for old in ["cached", "fresh"] {
        let single = format!("contacts {old}\n");
        assert_eq!(Scene::parse(&single).unwrap().contacts.word(), old);
        for new in ["cached", "fresh"] {
            let text = format!("{single}gravity 0 -9.81 0\ncontacts {new}\n");
            let err = Scene::parse(&text).unwrap_err().to_string();
            assert!(err.contains("contacts") && err.contains("twice"), "{err}");
            let snap = format!("eng-snapshot 1\nepoch 0\ntick 0\n{text}");
            let err = Snapshot::parse(&snap).unwrap_err().to_string();
            assert!(err.contains("contacts") && err.contains("twice"), "{err}");
        }
    }
}

#[test]
fn repeated_contact_edits_are_valid_history() {
    let scene = Scene::parse("contacts fresh\n").unwrap();
    let mut k = Kernel::new(&scene);
    for mode in [ContactMode::Cached, ContactMode::Fresh, ContactMode::Cached] {
        k.step(Input::default());
        k.apply(&[Edit::Contacts(mode)]).unwrap();
    }
    let raw = k.snapshot().to_text();
    let snap = Snapshot::parse(&raw).unwrap();
    assert_eq!(snap.scene.contacts, ContactMode::Fresh);
    assert_eq!(snap.edits.len(), 3);
    assert_eq!(snap.to_text(), raw);
    let restored = Kernel::restore(&snap).unwrap();
    assert_eq!(restored.structure().contacts, ContactMode::Cached);
    assert_eq!(restored.tick(), 3);
}
