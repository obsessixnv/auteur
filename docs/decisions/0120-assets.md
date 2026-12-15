# 0120 · Asset relationships

Provisional, chosen unattended. Build a reverse index from referenced assets instead of treating every file in an art folder as a shipped asset. Resolve model and sound paths beside their world. Follow the glTF recipe, local textures and buffers beside the model. Embedded data travels in the model's own digest. Reject nonlocal links. Preserve recipe metadata as recorded and never execute a provider during inspection.

Show removed references using the saved graph, current references using the working graph. This is a byte comparison of referenced content. An unchanged asset may have different uses or transforms after a rule or world edit. Check the source diff and use the native loader for import and geometry checks. Engine validation and on-screen verification remain separate.

Test with `python3 -B -m unittest authoring.test_project.Workflow.test_asset_dependencies`.

## Compare sounds before joining stages

Provisional, chosen unattended. A campaign shares sound names across all declared stages. Clocktower and Night Crossing each used `air` for different recordings. Discover the conflict before rendering with `./game assets --against ../other`. Report both definitions, source lines, file paths and digests, including disagreements between stages already in the same project. Ignore unused worlds. Preserve spaces inside a filename.

Use SHA-256 to recognise identical files cheaply. For different files sharing a name, compare the native whole-file FNV-1a revisions, including RIFF metadata. The header check is only an early warning. The native decoder still decides if a sound is playable. The CLI accepts another local project. Project MCP retains its single project boundary.

Test with `python3 -B -m unittest authoring.test_sound_pair authoring.test_project.Workflow.test_asset_dependencies`.
