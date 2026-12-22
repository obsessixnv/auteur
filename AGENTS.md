# Working on Auteur

Read the [README](README.md), [plan](docs/plan.md) and [agent workflow](docs/workflow.md). The [director's original notes](docs/director.md) explain the early motivation. The current scope is local game development tooling with Unreal as the first runtime.

- Keep gameplay, project content and engine state in the game repository. Keep Unreal and Blender imports in their respective adapters.
- Preserve the standard-library Python core. Keep model calls and agent selection outside Auteur.
- Protect existing creative direction. A working reference never grants director approval. The previous [pending choice](review/queue/faabd8594fbb4923.json) remains unresolved.
- Preserve original media and input tapes. Report missing evidence and test tolerances explicitly. Never claim visual or audio review on trace evidence alone.
- Run `python3 -B -m unittest discover -v` and exercise changed CLI paths. For adapter changes report which versions and real projects you verified. Offline CI covers neither live Unreal rendering nor Blender execution.
