# Starter generators

The authoring CLI builds a fresh, editable project when you call
`./auteur new`. These generators and their tests implement the optional
templates listed in the [starter guide](../START.md#create-another-game).
The empty, switchback and bells templates start in
[authoring/templates.py](../authoring/templates.py).

```sh
./auteur new --help
./auteur new projects/my-game --template empty
```

A generated project owns its own rules, inputs and asset files.
Run the [authoring checks](../BUILD.md) after changing a generator.
