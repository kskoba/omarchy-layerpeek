.pragma library

// Pure helpers for Layer Peek: validating keymap.json and reading legends.
// No Qt objects in here, so it also loads under plain node for the tests.

var MAX_KEYS = 256
var MAX_LAYERS = 32
var MAX_LABEL = 12
var MAX_SPAN = 64

function text(value) {
  return typeof value === "string" ? value.slice(0, MAX_LABEL) : ""
}

function size(value, fallback, max) {
  return typeof value === "number" && isFinite(value) && value >= 0 && value <= max ? value : fallback
}

// A legend is null (transparent: falls through to the layer below), a
// string, or { t: tap, h: hold, l: layer it switches to }.
function legend(value) {
  if (value === null || value === undefined) return null
  if (typeof value === "string") return { t: text(value), h: "", l: -1 }
  if (typeof value !== "object") return { t: "", h: "", l: -1 }
  var layer = typeof value.l === "number" && value.l >= 0 && value.l < MAX_LAYERS ? Math.floor(value.l) : -1
  return { t: text(value.t), h: text(value.h), l: layer }
}

// Returns { name, keys, layers, width, height, active } or null when the
// file is not a usable keymap. `active` lists the layers that define at
// least one key, base first.
function parse(raw) {
  var data
  try {
    data = JSON.parse(raw)
  } catch (e) {
    return null
  }
  if (!data || !Array.isArray(data.keys) || !Array.isArray(data.layers)) return null
  if (data.keys.length === 0 || data.keys.length > MAX_KEYS) return null

  var keys = []
  var width = 0
  var height = 0
  for (var i = 0; i < data.keys.length; i++) {
    var k = data.keys[i] || {}
    var key = {
      x: size(k.x, 0, MAX_SPAN), y: size(k.y, 0, MAX_SPAN),
      w: size(k.w, 1, MAX_SPAN) || 1, h: size(k.h, 1, MAX_SPAN) || 1
    }
    keys.push(key)
    width = Math.max(width, key.x + key.w)
    height = Math.max(height, key.y + key.h)
  }

  var layers = []
  var active = []
  var count = Math.min(data.layers.length, MAX_LAYERS)
  for (var n = 0; n < count; n++) {
    var source = data.layers[n] || {}
    var legends = []
    var used = false
    for (var j = 0; j < keys.length; j++) {
      var item = legend(Array.isArray(source.keys) ? source.keys[j] : null)
      if (item) used = true
      legends.push(item)
    }
    layers.push({ name: text(source.name) || (n === 0 ? "Base" : "Layer " + n), keys: legends })
    if (used || n === 0) active.push(n)
  }
  if (layers.length === 0) return null

  return { name: typeof data.name === "string" ? data.name.slice(0, 60) : "", keys: keys, layers: layers,
           width: width, height: height, active: active }
}

function legendAt(keymap, layer, index) {
  var entry = keymap && keymap.layers[layer]
  return (entry && entry.keys[index]) || null
}

// Plain letters are the keys nobody needs reminding of.
function isLetter(item) {
  return !!item && item.h === "" && item.l < 0 && /^[A-Za-z]$/.test(item.t)
}

// The view after `view` in the cycle All (-1), then each active layer.
function step(keymap, view, delta) {
  var order = [-1].concat(keymap ? keymap.active : [0])
  var at = order.indexOf(view)
  if (at < 0) at = 0
  return order[(at + delta + order.length) % order.length]
}

// Layer colours from an Omarchy theme's colors.toml, most distinct first.
// Each slot takes the semantic key (Omarchy 4) or the terminal colour that
// older themes use for it. Returns [] when the theme defines none of them.
var PALETTE_KEYS = [["yellow", "color3"], ["cyan", "color6"], ["magenta", "color5"], ["green", "color2"],
                    ["blue", "color4"], ["orange", "color11"], ["red", "color1"]]

function palette(raw) {
  var found = {}
  var lines = String(raw || "").slice(0, 20000).split("\n")
  for (var i = 0; i < lines.length; i++) {
    var match = lines[i].match(/^\s*([A-Za-z0-9_-]+)\s*=\s*["']?(#[0-9A-Fa-f]{6})\b/)
    if (match && !(match[1] in found)) found[match[1]] = match[2].toLowerCase()
  }
  var out = []
  for (var k = 0; k < PALETTE_KEYS.length; k++) {
    var value = found[PALETTE_KEYS[k][0]] || found[PALETTE_KEYS[k][1]]
    if (value && value !== found.background && out.indexOf(value) < 0) out.push(value)
  }
  return out
}
