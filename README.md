# Layer Peek

An [Omarchy](https://omarchy.org) shell overlay that reminds you what the keys
on a programmable keyboard do: the thumb cluster, the non-letter keys, and
whatever lives on the other layers.

![Layer Peek showing a Cyboard Imprint with its navigation layer](screenshot.png)

Press a hotkey and a card appears at the bottom of the focused monitor. It
never takes keyboard focus, so it can stay up while you type. Press the hotkey
again, or click the card, to put it away.

- **All** view: every key shows its base legend, with what the other layers
  put on it in that layer's colour. Letters are dimmed so everything else
  stands out.
- **Layer** views: one layer at a time; keys the layer leaves alone show the
  base legend faded.
- Keys that switch layer are drawn in the colour of the layer they lead to.
- Tap-hold keys show the tap on top and the hold underneath.

Colours follow the current Omarchy theme: the card uses the theme's menu
surface, layer 1 takes the theme accent, and the other layers take the theme's
palette colours. Switch theme and the card matches the next time it opens.

It ships with the stock keymap of a Cyboard Imprint (function row, 5-key
bottom row) and reads any Vial keyboard's layout through the importer below.

The card shows a saved keymap. It does not talk to the keyboard, so it cannot
follow the layer you are currently holding.

## Install

```bash
omarchy plugin add https://github.com/kskoba/omarchy-layerpeek.git --enable
```

A shell plugin cannot add Hyprland bindings, so add them to
`~/.config/hypr/bindings.lua` (any free keys will do):

```lua
o.bind("SUPER + GRAVE", "Layer Peek", "omarchy-shell shell toggle layerpeek.overlay '{}'")
o.bind("SUPER + SHIFT + GRAVE", "Layer Peek: next layer", "omarchy-shell shell summon layerpeek.overlay '{\"cycle\":1}'")
```

The second binding shows the card if it is hidden and steps to the next view
if it is already up.

## Your own keymap

In the Vial app, save your layout with **File > Save Current Layout**, then:

```bash
cd ~/.config/omarchy/plugins/layerpeek.overlay
tools/import-vial.py --list-variants
tools/import-vial.py --variant imprint_function_row_5key_bottom_row --vil ~/my-layout.vil
```

That writes `~/.config/layerpeek/keymap.json`, which takes precedence over the
bundled keymap and survives plugin updates. The card picks it up the next time
it opens.

`--variant` downloads that variant's key positions from
[Cyboard's vial-qmk fork](https://github.com/Cyboard-DigitalTailor/vial-qmk/tree/cyboard/keyboards/cyboard/imprint).
Without `--vil` you get the variant's stock keymap. For any other Vial
keyboard, pass its definition instead:

```bash
tools/import-vial.py --vial-json path/to/vial.json --vil ~/my-layout.vil
```

The importer needs only Python 3. Rotated keys in a Vial definition are not
supported yet.

### keymap.json

The file is small enough to edit by hand, for example to give layers real
names:

```json
{
  "name": "Cyboard Imprint",
  "keys": [{ "x": 0, "y": 0, "w": 1, "h": 1 }],
  "layers": [
    { "name": "Base", "keys": ["Esc"] },
    { "name": "Nav", "keys": [null] }
  ]
}
```

Each layer lists one legend per key, in the same order as `keys`:

| Legend | Meaning |
|---|---|
| `null` | transparent: the layer below shows through |
| `""` | no action |
| `"Esc"` | a plain key |
| `{ "t": "Space", "h": "L1", "l": 1 }` | tap, hold, and the layer the key switches to (`h` and `l` optional) |

Legends are cut to 12 characters and always drawn as plain text.

## Controlling it

| Command | Effect |
|---|---|
| `omarchy-shell shell toggle layerpeek.overlay '{}'` | show or hide |
| `omarchy-shell shell summon layerpeek.overlay '{"layer":1}'` | show layer 1 (`"all"` for the All view) |
| `omarchy-shell shell summon layerpeek.overlay '{"cycle":1}'` | show, or step to the next view (`-1` for previous) |
| `omarchy-shell shell hide layerpeek.overlay` | hide |
| `omarchy-shell layerpeek next` / `prev` / `all` / `layer <n>` | change view once the card has been shown |

## Files

| File | Purpose |
|---|---|
| `manifest.json` | Shell plugin manifest, kind `overlay` |
| `LayerPeek.qml` | The card: header chips and the key grid |
| `Model.js` | Pure helpers: keymap validation and legend lookup |
| `keymap.json` | Bundled default keymap |
| `tools/import-vial.py` | Builds a keymap.json from Vial data |

## Credits

Adapted from [auggiesoft/omarchy-keymap](https://github.com/auggiesoft/omarchy-keymap)
(MIT), an overlay for practising Hyprland chords. Imprint key positions and
the stock keymap come from Cyboard's vial-qmk fork.

## License

MIT
