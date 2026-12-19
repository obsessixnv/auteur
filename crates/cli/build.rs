mod native;

fn main() -> std::io::Result<()> {
    let checkout = std::path::Path::new("../..");
    for path in [
        "Cargo.toml",
        "Cargo.lock",
        "rust-toolchain.toml",
        "review/page.html",
        "crates",
    ] {
        println!("cargo:rerun-if-changed=../../{path}");
    }
    println!(
        "cargo:rustc-env=AUTEUR_SOURCE={}",
        native::source(checkout)?
    );
    println!(
        "cargo:rustc-env=AUTEUR_PROFILE={}",
        std::env::var("PROFILE").unwrap()
    );
    Ok(())
}
