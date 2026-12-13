# 0039. Stable shadows and material finish

**provisional, chosen unattended**

A body can set `roughness` from zero to one alongside `colour`.
Roughness is perceptual, with 0.8 as the default. The shader clamps
the minimum internally. The renderer rebuilds an instance when its
colour, roughness or mesh changes. The value survives world round trips,
diffs, reload and director protection. It never enters the physics scene.

[One lighting module](../../crates/render/src/style.rs) serves play,
review and film. Use three cascades reaching 100 m, Bevy's static Gaussian
filter and the existing fixed view settings. The shadow map has no
random sampling phase. Labels and screen controls do not cast shadows.
A reflectance of 0.43 bleached saturated colours under the ambient light.
0.18 retains the glint while passing the existing colour and glTF tests.

[Picture tests](../../crates/render/tests/render.rs) change only the
material and restore it, then move the object. Compare the brightening
and darkening of two separate patches of floor below the ball. Compare
the entire film in fresh processes as well.

Undo by disabling the shadow map and returning matte, zero-reflectance
materials from the style module. The world reader can keep the extra key.
