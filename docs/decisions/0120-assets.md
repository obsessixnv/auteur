# 0120 · Asset relationships

Provisional, chosen unattended. Build a reverse index from referenced assets instead of treating every file in an art folder as a shipped asset. Resolve model and sound paths beside their world. Follow the glTF recipe, local textures and buffers beside the model. Embedded data travels in the model's own digest. Reject nonlocal links. Preserve recipe metadata as recorded and never execute a provider during inspection.

Show removed references using the saved graph, current references using the working graph. This is a byte comparison of referenced content. An unchanged asset may have different uses or transforms after a rule or world edit. Check the source diff and use the native loader for import and geometry checks. Engine validation and on-screen verification remain separate.

Test with `python3 -B -m unittest authoring.test_project.Workflow.test_asset_dependencies`.
