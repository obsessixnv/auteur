# 0035. Local shape recipes

**provisional, chosen unattended**

Run `eng rebuild path/to/name.recipe` to replace only its sibling
`name.gltf`. The loader in decision 0023 still treats a recipe as
data. It never evaluates a prompt. Rebuilding explicitly selects the
one compiled provider by its exact name, `shapes`. Other origins can
still be recorded for import. An unknown provider cannot run.

The complete prompt grammar is `star N`, `crystal N` or `prism N`
with N from 3 to 64. A SplitMix64 sequence from the unsigned seed
controls the inset, depth or belt and peaks. Input paths, clocks
and random state outside the recipe play no part. The provider
uses the already approved libm 0.2.16 of decision 0006. The lockfile
adds an edge from store to that same package. No new package.

The result has a single embedded binary buffer and flat normals.
The reader checks the actual encoded glTF and the recipe's import
scale and budget before installation. An identical file is left alone.
For changed content, write a new regular file in the same directory,
flush it and rename it over the previous regular file. A rejected
recipe or a failed write preserves the previous model. Commit recipes
and generated files together when both should load from a fresh checkout.

Undo by removing `eng rebuild` and `store::model::provider`.
The resulting files are still ordinary glTF and recipe pairs.
