# 0154 · Draw a model between two moving points

Provisional, chosen unattended.

Saltline's winch connects two independently moving vehicles. A cable placed in the driving rule would miss both anchors when the suspension reacts to the road during the physics step. The renderer already knows both resulting positions. A visual span extends [mounted models](0153-mounted-models.md) to use them.

## Contract

Make a one metre model from the local origin to −Z. The mount's position and slide locate the start. The target body's local offset locates the end. Rotate each offset with the corresponding current pose. Only the model's length changes. The model's width and thickness stay in metres. A span determines its own orientation, so a separate `rotate` binding is invalid. With either end missing, with the show switch off or with the anchors closer than 0.01 mm, the renderer hides the span.

`section a b` selects a chord between two fractions of the span, with `0 <= a < b <= 1`. The default is the whole span. For a point at fraction `u`, subtract `4 u (1 − u) max(0, sag)` metres along world Y from the straight interpolation. The optional sag control names a world value in metres. Use multiple sections to draw a curve. This is a geometric approximation. Game rules or physical joints remain responsible for pulling, breaking, collision and length limits. There is no collision along a visual span.

## Checking a link

The spatial trace records each visible section's anchor, orientation and length. `moment` returns the target body and `length` in metres. `dependencies` lists both bodies and the controls. Both replay viewers use measured lengths. The 3D editor recomputes the segment when either body moves. Clicking it selects the first parent.

Tests check a rotated end, vertical span, missing bodies, coincident anchors, negative sag, a join under load and invalid bindings. A live 1,935-tick rescue replayed with matching hashes. A separate browser check followed ten sections in that replay, sought forward and back, then checked continuity in an editable preview after moving the truck by 2 m and the ambulance by 13 m. The preview approximates the lighting. Use the native view to judge highlights and cable visibility.

An alternative for a later rope simulation is a chain of connected physical segments with their own contacts. That would add simulation work, new state and a tuning problem. A scene can remove these visual mounts independently of such a simulation.
