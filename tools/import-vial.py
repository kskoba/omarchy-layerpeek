#!/usr/bin/env python3
"""Build a Layer Peek keymap.json from Vial data.

Two inputs are needed: where the keys are (a Vial keyboard definition,
vial.json) and what they do (either a layout saved from the Vial app, .vil,
or a QMK keymap.c).

    # Your own keymap: in Vial, File > Save Current Layout, then
    import-vial.py --variant imprint_function_row_5key_bottom_row --vil my.vil

    # The stock keymap for a Cyboard Imprint variant
    import-vial.py --variant imprint_number_row_2key_bottom_row

    # Any other Vial keyboard, from local files
    import-vial.py --vial-json vial.json --vil my.vil

--variant downloads the definition from Cyboard's vial-qmk fork. Nothing else
touches the network. Standard library only.
"""

import argparse
import json
import os
import re
import sys
import urllib.request

REPO_RAW = "https://raw.githubusercontent.com/Cyboard-DigitalTailor/vial-qmk/cyboard/keyboards/cyboard/imprint"
VARIANTS = [
    "imprint_function_row_5key_bottom_row",
    "imprint_function_row_2key_bottom_row",
    "imprint_function_row_no_bottom_row",
    "imprint_number_row_5key_bottom_row",
    "imprint_number_row_2key_bottom_row",
    "imprint_number_row_no_bottom_row",
    "imprint_letters_only_5key_bottom_row",
    "imprint_letters_only_2key_bottom_row",
    "imprint_letters_only_no_bottom_row",
]
MAX_LABEL = 12

# QMK keycode (without KC_) -> legend. Anything missing falls back to the
# keycode's own name, so an unknown key is still readable.
NAMES = {
    "ENT": "Enter", "ENTER": "Enter", "ESC": "Esc", "ESCAPE": "Esc",
    "BSPC": "Bksp", "BACKSPACE": "Bksp", "TAB": "Tab", "SPC": "Space", "SPACE": "Space",
    "MINS": "-", "MINUS": "-", "EQL": "=", "EQUAL": "=",
    "LBRC": "[", "LEFT_BRACKET": "[", "RBRC": "]", "RIGHT_BRACKET": "]",
    "BSLS": "\\", "BACKSLASH": "\\", "NUHS": "#", "NONUS_HASH": "#",
    "SCLN": ";", "SEMICOLON": ";", "QUOT": "'", "QUOTE": "'",
    "GRV": "`", "GRAVE": "`", "COMM": ",", "COMMA": ",", "DOT": ".",
    "SLSH": "/", "SLASH": "/", "NUBS": "\\", "NONUS_BACKSLASH": "\\",
    "CAPS": "Caps", "CAPS_LOCK": "Caps", "CAPSLOCK": "Caps",
    "PSCR": "PrtSc", "PRINT_SCREEN": "PrtSc", "SCRL": "ScrLk", "SCROLL_LOCK": "ScrLk",
    "PAUS": "Pause", "PAUSE": "Pause", "INS": "Ins", "INSERT": "Ins",
    "HOME": "Home", "END": "End", "PGUP": "PgUp", "PAGE_UP": "PgUp",
    "PGDN": "PgDn", "PAGE_DOWN": "PgDn", "DEL": "Del", "DELETE": "Del",
    "RGHT": "→", "RIGHT": "→", "LEFT": "←", "DOWN": "↓", "UP": "↑",
    "NUM": "NumLk", "NUM_LOCK": "NumLk", "APP": "Menu", "APPLICATION": "Menu", "MENU": "Menu",
    "LCTL": "Ctrl", "LEFT_CTRL": "Ctrl", "RCTL": "Ctrl", "RIGHT_CTRL": "Ctrl",
    "LSFT": "Shift", "LEFT_SHIFT": "Shift", "RSFT": "Shift", "RIGHT_SHIFT": "Shift",
    "LALT": "Alt", "LEFT_ALT": "Alt", "LOPT": "Alt", "RALT": "AltGr", "RIGHT_ALT": "AltGr", "ALGR": "AltGr",
    "LGUI": "Super", "LEFT_GUI": "Super", "LCMD": "Super", "LWIN": "Super",
    "RGUI": "Super", "RIGHT_GUI": "Super", "RCMD": "Super", "RWIN": "Super",
    "MUTE": "Mute", "AUDIO_MUTE": "Mute", "VOLU": "Vol+", "AUDIO_VOL_UP": "Vol+",
    "VOLD": "Vol-", "AUDIO_VOL_DOWN": "Vol-", "MNXT": "Next", "MEDIA_NEXT_TRACK": "Next",
    "MPRV": "Prev", "MEDIA_PREV_TRACK": "Prev", "MPLY": "Play", "MEDIA_PLAY_PAUSE": "Play",
    "MSTP": "Stop", "MEDIA_STOP": "Stop", "BRIU": "Bri+", "BRIGHTNESS_UP": "Bri+",
    "BRID": "Bri-", "BRIGHTNESS_DOWN": "Bri-",
    "BTN1": "LClick", "MS_BTN1": "LClick", "BTN2": "RClick", "MS_BTN2": "RClick",
    "BTN3": "MClick", "MS_BTN3": "MClick", "BTN4": "Btn4", "BTN5": "Btn5",
    "MS_U": "Ms↑", "MS_UP": "Ms↑", "MS_D": "Ms↓", "MS_DOWN": "Ms↓",
    "MS_L": "Ms←", "MS_LEFT": "Ms←", "MS_R": "Ms→", "MS_RIGHT": "Ms→",
    "WH_U": "Wh↑", "MS_WHLU": "Wh↑", "WH_D": "Wh↓", "MS_WHLD": "Wh↓",
    "WH_L": "Wh←", "MS_WHLL": "Wh←", "WH_R": "Wh→", "MS_WHLR": "Wh→",
    "TILD": "~", "TILDE": "~", "EXLM": "!", "EXCLAIM": "!", "AT": "@", "HASH": "#",
    "DLR": "$", "DOLLAR": "$", "PERC": "%", "PERCENT": "%", "CIRC": "^", "CIRCUMFLEX": "^",
    "AMPR": "&", "AMPERSAND": "&", "ASTR": "*", "ASTERISK": "*",
    "LPRN": "(", "LEFT_PAREN": "(", "RPRN": ")", "RIGHT_PAREN": ")",
    "UNDS": "_", "UNDERSCORE": "_", "PLUS": "+", "LCBR": "{", "LEFT_CURLY_BRACE": "{",
    "RCBR": "}", "RIGHT_CURLY_BRACE": "}", "PIPE": "|", "COLN": ":", "COLON": ":",
    "DQUO": '"', "DOUBLE_QUOTE": '"', "DQT": '"', "LABK": "<", "LEFT_ANGLE_BRACKET": "<", "LT": "<",
    "RABK": ">", "RIGHT_ANGLE_BRACKET": ">", "GT": ">", "QUES": "?", "QUESTION": "?",
    "PSLS": "KP /", "KP_SLASH": "KP /", "PAST": "KP *", "KP_ASTERISK": "KP *",
    "PMNS": "KP -", "KP_MINUS": "KP -", "PPLS": "KP +", "KP_PLUS": "KP +",
    "PENT": "KP Ent", "KP_ENTER": "KP Ent", "PDOT": "KP .", "KP_DOT": "KP .",
    "GESC": "Esc `", "QK_GESC": "Esc `", "QK_GRAVE_ESCAPE": "Esc `",
}
# Spellings the Vial app writes into .vil files.
NAMES.update({
    "LCTRL": "Ctrl", "RCTRL": "Ctrl", "LSHIFT": "Shift", "RSHIFT": "Shift",
    "BSPACE": "Bksp", "SCOLON": ";", "BSLASH": "\\", "LBRACKET": "[", "RBRACKET": "]",
    "PGDOWN": "PgDn", "PSCREEN": "PrtSc", "SCROLLLOCK": "ScrLk", "NUMLOCK": "NumLk",
    "NONUS_BSLASH": "\\", "KP_COMMA": "KP ,", "KP_EQUAL": "KP =",
})
for _i in range(10):
    NAMES["P%d" % _i] = NAMES["KP_%d" % _i] = "KP %d" % _i

# Unprefixed firmware keycodes.
SPECIAL = {
    "QK_BOOT": "Boot", "QK_BOOTLOADER": "Boot", "RESET": "Boot", "QK_RBT": "Reboot", "QK_REBOOT": "Reboot",
    "EE_CLR": "EE Clr", "QK_CLEAR_EEPROM": "EE Clr", "QK_CAPS_WORD_TOGGLE": "CapsWd", "CW_TOGG": "CapsWd",
    "QK_REPEAT_KEY": "Repeat", "QK_REP": "Repeat", "QK_ALT_REPEAT_KEY": "AltRep", "QK_AREP": "AltRep",
    "RGB_TOG": "RGB", "RGB_MOD": "RGB Md+", "RGB_RMOD": "RGB Md-",
    "RGB_HUI": "Hue+", "RGB_HUD": "Hue-", "RGB_SAI": "Sat+", "RGB_SAD": "Sat-",
    "RGB_VAI": "Bri+", "RGB_VAD": "Bri-", "RGB_SPI": "Spd+", "RGB_SPD": "Spd-",
    "RM_TOGG": "RGB", "RM_NEXT": "RGB Md+", "RM_PREV": "RGB Md-",
    "RM_HUEU": "Hue+", "RM_HUED": "Hue-", "RM_SATU": "Sat+", "RM_SATD": "Sat-",
    "RM_VALU": "Bri+", "RM_VALD": "Bri-", "RM_SPDU": "Spd+", "RM_SPDD": "Spd-",
}

MODS = {
    "LCTL": "Ctrl", "RCTL": "Ctrl", "CTL": "Ctrl", "C": "Ctrl",
    "LSFT": "Shift", "RSFT": "Shift", "SFT": "Shift", "S": "Shift",
    "LALT": "Alt", "ALT": "Alt", "A": "Alt", "LOPT": "Alt", "OPT": "Alt",
    "RALT": "AltGr", "ALGR": "AltGr", "ROPT": "AltGr",
    "LGUI": "Super", "RGUI": "Super", "GUI": "Super", "G": "Super",
    "LCMD": "Super", "RCMD": "Super", "CMD": "Super", "LWIN": "Super", "RWIN": "Super", "WIN": "Super",
    "MEH": "Meh", "HYPR": "Hyper", "ALL": "Hyper",
    "C_S": "Ctrl+Shift", "LCS": "Ctrl+Shift", "RCS": "Ctrl+Shift",
    "LCA": "Ctrl+Alt", "RCA": "Ctrl+Alt", "LSA": "Shift+Alt", "RSA": "Shift+Alt", "SAGR": "Shift+AltGr",
    "LSG": "Shift+Super", "SGUI": "Shift+Super", "SCMD": "Shift+Super", "SWIN": "Shift+Super", "RSG": "Shift+Super",
    "LCG": "Ctrl+Super", "RCG": "Ctrl+Super", "LAG": "Alt+Super", "RAG": "Alt+Super",
    "LCAG": "Ctrl+Alt+Super", "RCAG": "Ctrl+Alt+Super",
}

SHIFTED = {
    "1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*", "9": "(", "0": ")",
    "-": "_", "=": "+", "[": "{", "]": "}", "\\": "|", ";": ":", "'": '"', "`": "~", ",": "<", ".": ">", "/": "?",
}

LAYER_KEYS = {"MO": "L%d", "TG": "TG %d", "TO": "TO %d", "TT": "TT %d", "DF": "DF %d", "OSL": "OS L%d", "PDF": "DF %d"}


def clip(text):
    return str(text)[:MAX_LABEL]


def plain(code):
    """Legend for a keycode with no arguments."""
    if code in SPECIAL:
        return SPECIAL[code]
    name = code[3:] if code.startswith("KC_") else code
    if name in NAMES:
        return NAMES[name]
    if re.fullmatch(r"[A-Z]|\d|F\d{1,2}", name):
        return name
    m = re.fullmatch(r"(?:QK_MACRO_|MACRO|M|MC_)(\d+)", name)
    if m:
        return "M" + m.group(1)
    m = re.fullmatch(r"(?:QK_KB_|USER|QK_USER_)0*(\d+)", name)
    if m:
        return "User " + m.group(1)
    return name.replace("QK_", "").replace("_", " ").title()


def split_args(text):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def tap_text(legend):
    if legend is None:
        return ""
    return legend if isinstance(legend, str) else legend.get("t", "")


def legend(code, tap_dances=None):
    """Legend for one keycode: None (transparent), a string, or
    {"t": tap, "h": hold, "l": target layer}."""
    if isinstance(code, int):
        return None if code == 1 else "" if code <= 0 else clip("0x%04X" % code)
    code = str(code).strip()
    if code in ("_______", "KC_TRNS", "KC_TRANSPARENT"):
        return None
    if code in ("XXXXXXX", "KC_NO", ""):
        return ""
    # Vial's "Fn1 (Fn3)" and "Fn2 (Fn3)": momentary layer 1 or 2, and layer 3
    # while both are held.
    tri = re.fullmatch(r"FN_MO([12])3", code)
    if tri:
        n = int(tri.group(1))
        return {"t": "L%d" % n, "l": n}

    m = re.fullmatch(r"(\w+?)\((.*)\)", code)
    if not m:
        return clip(plain(code))
    fn, args = m.group(1), split_args(m.group(2))

    if fn in LAYER_KEYS and args and args[0].isdigit():
        n = int(args[0])
        return {"t": LAYER_KEYS[fn] % n, "l": n}
    # LT(1, KC_SPC) in QMK source, LT1(KC_SPC) in Vial saves.
    lt = re.fullmatch(r"LT(\d*)", fn)
    if lt and args:
        n = int(lt.group(1)) if lt.group(1) else int(args[0]) if args[0].isdigit() else None
        if n is not None:
            return {"t": clip(tap_text(legend(args[-1], tap_dances))), "h": "L%d" % n, "l": n}
    if fn == "LM" and len(args) == 2 and args[0].isdigit():
        return {"t": "L%s" % args[0], "l": int(args[0])}
    if fn == "TD" and args and args[0].isdigit():
        n = int(args[0])
        if tap_dances and n < len(tap_dances) and len(tap_dances[n]) >= 2:
            out = {"t": clip(tap_text(legend(tap_dances[n][0])) or "TD%d" % n)}
            hold = tap_text(legend(tap_dances[n][1]))
            if hold:
                out["h"] = clip(hold)
            return out
        return "TD%d" % n
    if fn == "OSM" and args:
        mods = [MODS.get(p.replace("MOD_", ""), p) for p in re.split(r"\s*\|\s*", args[0])]
        return clip("OS " + "+".join(mods))
    if fn == "MT" and len(args) == 2:
        mods = [MODS.get(p.replace("MOD_", ""), p) for p in re.split(r"\s*\|\s*", args[0])]
        return {"t": clip(tap_text(legend(args[1], tap_dances))), "h": clip("+".join(mods))}
    if fn.endswith("_T") and fn[:-2] in MODS and args:
        return {"t": clip(tap_text(legend(args[0], tap_dances))), "h": clip(MODS[fn[:-2]])}
    if fn in MODS and args:
        inner = tap_text(legend(args[0], tap_dances))
        if MODS[fn] == "Shift":
            if inner in SHIFTED:
                return SHIFTED[inner]
            if re.fullmatch(r"[A-Z]", inner):
                return "Shift+" + inner
        return clip(MODS[fn] + "+" + inner)
    return clip(code)


def parse_kle(rows):
    """KLE rows -> [{x, y, w, h, m: "row,col"}], keeping layout option 0."""
    keys, y = [], 0.0
    for row in rows:
        if not isinstance(row, list):
            continue
        x, w, h, decal = 0.0, 1.0, 1.0, False
        for item in row:
            if isinstance(item, dict):
                x += item.get("x", 0)
                y += item.get("y", 0)
                w = item.get("w", w)
                h = item.get("h", h)
                decal = item.get("d", False)
                if "r" in item or "rx" in item or "ry" in item:
                    sys.exit("Rotated keys in vial.json are not supported yet.")
                continue
            lines = str(item).split("\n")
            option = lines[3] if len(lines) > 3 else ""
            chosen = not option or option.split(",")[-1].strip() == "0"
            if not decal and chosen and re.fullmatch(r"\d+,\d+", lines[0].strip()):
                keys.append({"x": x, "y": y, "w": w, "h": h, "m": lines[0].strip()})
            x += w
            w, h, decal = 1.0, 1.0, False
        y += 1
    if not keys:
        sys.exit("No keys found in the Vial definition.")
    left = min(k["x"] for k in keys)
    top = min(k["y"] for k in keys)
    for k in keys:
        k["x"] = round(k["x"] - left, 3)
        k["y"] = round(k["y"] - top, 3)
    return keys


def layers_from_vil(vil, keys):
    tap_dances = vil.get("tap_dance")
    layers = []
    for grid in vil.get("layout", []):
        row = []
        for key in keys:
            r, c = (int(v) for v in key["m"].split(","))
            code = grid[r][c] if r < len(grid) and c < len(grid[r]) else -1
            row.append(legend(code, tap_dances))
        layers.append(row)
    return layers


def layers_from_keymap_c(source, info, keys):
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"//[^\n]*", "", source)
    macros = info.get("layouts", {})
    layers = {}
    for m in re.finditer(r"\[\s*(\w+)\s*\]\s*=\s*(LAYOUT\w*)\s*\(", source):
        depth, i = 1, m.end()
        while i < len(source) and depth:
            depth += source[i] == "("
            depth -= source[i] == ")"
            i += 1
        codes = split_args(source[m.end():i - 1])
        macro = macros.get(m.group(2))
        if not macro:
            sys.exit("info.json does not define %s." % m.group(2))
        if len(codes) != len(macro["layout"]):
            sys.exit("%s expects %d keys, layer %s has %d." % (m.group(2), len(macro["layout"]), m.group(1), len(codes)))
        by_matrix = {"%d,%d" % tuple(k["matrix"]): codes[n] for n, k in enumerate(macro["layout"])}
        index = int(m.group(1)) if m.group(1).isdigit() else len(layers)
        layers[index] = [legend(by_matrix.get(key["m"], "KC_NO")) for key in keys]
    if not layers:
        sys.exit("No layers found in keymap.c.")
    return [layers[i] for i in sorted(layers)]


def fetch(variant, path):
    url = "%s/%s/%s" % (REPO_RAW, variant, path)
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            return response.read(2_000_000).decode("utf-8")
    except Exception as error:
        sys.exit("Could not download %s: %s" % (url, error))


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def main():
    default_out = os.path.join(
        os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "layerpeek", "keymap.json")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--variant", help="Cyboard Imprint variant to download the definition for")
    parser.add_argument("--list-variants", action="store_true", help="print the standard Imprint variants and exit")
    parser.add_argument("--vial-json", help="local Vial keyboard definition (instead of --variant)")
    parser.add_argument("--vil", help="layout saved from the Vial app")
    parser.add_argument("--keymap-c", help="local QMK keymap.c (needs --info-json)")
    parser.add_argument("--info-json", help="local QMK info.json defining the LAYOUT macro")
    parser.add_argument("--name", help="title shown in the overlay")
    parser.add_argument("-o", "--output", default=default_out, help="where to write (default: %(default)s)")
    args = parser.parse_args()

    if args.list_variants:
        print("\n".join(VARIANTS))
        return
    if not args.variant and not args.vial_json:
        parser.error("give --variant or --vial-json")
    if args.variant and not re.fullmatch(r"[\w/]+", args.variant):
        parser.error("--variant must be a plain directory name")

    definition = json.loads(read(args.vial_json) if args.vial_json else fetch(args.variant, "keymaps/vial/vial.json"))
    keys = parse_kle(definition["layouts"]["keymap"])

    if args.vil:
        layers = layers_from_vil(json.loads(read(args.vil)), keys)
    else:
        if args.keymap_c and not args.info_json and not args.variant:
            parser.error("--keymap-c needs --info-json or --variant")
        if not args.keymap_c and not args.variant:
            parser.error("give --vil, or --keymap-c with --info-json")
        source = read(args.keymap_c) if args.keymap_c else fetch(args.variant, "keymaps/vial/keymap.c")
        info = json.loads(read(args.info_json) if args.info_json else fetch(args.variant, "info.json"))
        layers = layers_from_keymap_c(source, info, keys)

    name = args.name or definition.get("name") or "Keymap"
    out = {
        "name": name,
        "keys": [{k: v for k, v in key.items() if k != "m"} for key in keys],
        "layers": [{"name": "Base" if n == 0 else "Layer %d" % n, "keys": row} for n, row in enumerate(layers)],
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(out, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")
    used = sum(1 for row in layers if any(v is not None for v in row))
    print("Wrote %s: %d keys, %d layers (%d in use)." % (args.output, len(keys), len(layers), used))


if __name__ == "__main__":
    main()
