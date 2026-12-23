# Changes to GodotAP

This is [GodotAP](https://github.com/EmilyV99/GodotAP) 0.4.1 (commit f396e64) by EmilyV99, under the MIT license in
`LICENSE-GodotAP.md`. It is written for Godot 4.4. Digseum uses Godot 4.2.2, so these things were changed:

- Typed dictionaries became plain dictionaries, and some inferred types were removed.
- `Dictionary.assign` was replaced with a copy.
- `get():` property getters became `get:`.
- The `@warning_ignore_start` and `@warning_ignore_restore` annotations were removed.
- Built-in signal methods passed as callables were replaced with small functions.

The code is in `godot_ap/`. `assets.zip` holds GodotAP's scenes, images and fonts, with the copies Godot 4.2.2 imported.
`classes.cfg` lists its script classes.
