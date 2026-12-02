import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import QtQuick
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "Model.js" as Model

// Layer Peek: a reminder card for a programmable keyboard's layers.
//
// It never takes keyboard focus, so it can stay up while you type. The
// keymap is plain data (keymap.json, see tools/import-vial.py); nothing is
// read from the keyboard itself.
Item {
  id: root

  property var shell: null
  property var manifest: null

  property bool opened: false
  // -1 shows every layer at once; otherwise the index of the layer shown.
  property int view: -1

  readonly property string userPath: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/layerpeek/keymap.json"
  readonly property string bundledPath: Qt.resolvedUrl("keymap.json").toString().replace(/^file:\/\//, "")
  property var userKeymap: null
  property var bundledKeymap: null
  readonly property var keymap: userKeymap || bundledKeymap
  // Layers other than base that get a corner legend in the All view.
  readonly property var corners: keymap ? keymap.active.filter(function(n) { return n !== 0 }).slice(0, 3) : []

  property color background: Commons.Color.menu.background
  property color foreground: Commons.Color.menu.text
  property color border: Commons.Color.menu.border
  property var borderSpec: Border.surfaceSpec("menu", "border", border, Math.max(1, Style.space(2)))
  readonly property int cornerRadius: Style.cornerRadius
  property string fontFamily: Style.font.menuFamily
  property int contentMargin: Style.spacing.panelPadding
  property int contentSpacing: Style.spacing.md

  readonly property real unitsWide: keymap ? keymap.width : 12
  readonly property real unitsHigh: keymap ? keymap.height : 4
  readonly property int availableWidth: (panel.screen ? panel.screen.width : 1920) - Style.gapsOut * 4 - contentMargin * 2
  readonly property int unit: Math.max(Style.space(30), Math.min(Style.space(60), Math.floor(availableWidth / unitsWide)))
  readonly property int keyGap: Math.max(2, Math.round(unit * 0.07))
  readonly property int boardWidth: Math.round(unit * unitsWide)
  readonly property int boardHeight: Math.round(unit * unitsHigh)
  readonly property int headerHeight: Style.spacing.controlHeight

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  // Layer colours come from the current theme: its accent for the first
  // layer, then the theme's own palette. Generated hues only fill in when a
  // theme defines no palette, or has fewer colours than there are layers.
  property var themePalette: []
  readonly property var hues: [0.08, 0.53, 0.83, 0.36, 0.15, 0.66, 0.97, 0.45]
  function layerColor(layer) {
    if (layer <= 0) return root.foreground
    if (layer === 1) return Commons.Color.accent
    var accent = String(Commons.Color.accent).toLowerCase()
    var colors = root.themePalette.filter(function(c) { return c !== accent })
    if (layer - 2 < colors.length) return colors[layer - 2]
    return Qt.hsla(hues[(layer - 2 - colors.length) % hues.length], 0.75, root.background.hslLightness < 0.5 ? 0.7 : 0.36, 1)
  }

  function focusedScreen() {
    var monitor = Hyprland.focusedMonitor
    var screens = Quickshell.screens
    for (var i = 0; monitor && i < screens.length; i++)
      if (screens[i].name === monitor.name) return screens[i]
    return screens.length > 0 ? screens[0] : null
  }

  function setView(next) {
    if (next === -1 || (root.keymap && root.keymap.layers[next])) root.view = next
  }

  function cycle(delta) {
    root.view = Model.step(root.keymap, root.view, delta)
  }

  // Payload: {} shows the card as it was left; {"layer": 1} or
  // {"layer": "all"} picks a view; {"cycle": 1} steps to the next view when
  // the card is already up, so one key can both show it and flip through it.
  function open(payloadJson) {
    var payload = ({})
    try { payload = JSON.parse(payloadJson || "{}") || ({}) } catch (e) {}

    if (payload.layer === "all") root.setView(-1)
    else if (typeof payload.layer === "number") root.setView(Math.floor(payload.layer))
    else if (root.opened && typeof payload.cycle === "number") root.cycle(payload.cycle < 0 ? -1 : 1)

    if (!root.opened) {
      // A file that did not exist when the shell started is not watched.
      userFile.reload()
      // The theme folder is swapped on a theme change, which a watch misses.
      themeFile.reload()
      panel.screen = root.focusedScreen()
      root.opened = true
    }
  }

  function close() {
    root.opened = false
  }

  function dismiss() {
    root.opened = false
    if (root.shell && typeof root.shell.hide === "function")
      root.shell.hide((root.manifest && root.manifest.id) || "layerpeek.overlay")
  }

  function toggle() {
    if (root.opened) root.dismiss()
    else root.open("{}")
  }

  FileView {
    id: themeFile
    path: Commons.Color.currentThemePath + "/colors.toml"
    printErrors: false
    onLoaded: root.themePalette = Model.palette(text())
    onLoadFailed: root.themePalette = []
  }

  FileView {
    id: userFile
    path: root.userPath
    watchChanges: true
    printErrors: false
    onLoaded: root.userKeymap = Model.parse(text())
    onLoadFailed: root.userKeymap = null
    onFileChanged: reload()
  }

  FileView {
    path: root.bundledPath
    watchChanges: true
    printErrors: false
    onLoaded: root.bundledKeymap = Model.parse(text())
    onLoadFailed: root.bundledKeymap = null
    onFileChanged: reload()
  }

  // omarchy-shell layerpeek next|prev|all|layer <n>, live once the overlay
  // has been summoned for the first time.
  ShellIpc {
    target: "layerpeek"

    function next(): string { root.cycle(1); return "ok" }
    function prev(): string { root.cycle(-1); return "ok" }
    function all(): string { root.setView(-1); return "ok" }
    function layer(index: string): string {
      var n = parseInt(index, 10)
      if (isNaN(n) || !root.keymap || !root.keymap.layers[n]) return "unknown"
      root.setView(n)
      return "ok"
    }
  }

  PanelWindow {
    id: panel
    visible: root.opened
    anchors.bottom: true
    margins.bottom: Style.gapsOut * 2
    implicitWidth: card.width
    implicitHeight: card.height
    color: "transparent"
    WlrLayershell.namespace: "omarchy-layerpeek"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore

    BorderSurface {
      id: card
      width: root.boardWidth + root.contentMargin * 2
      height: root.headerHeight + root.contentSpacing + root.boardHeight + root.contentMargin * 2
      radius: root.cornerRadius
      color: root.background
      borderSpec: root.borderSpec
      padding: root.contentMargin

      // Anywhere that is not a layer chip closes the card.
      MouseArea { anchors.fill: parent; onClicked: root.dismiss() }

      Column {
        anchors.fill: parent
        anchors.topMargin: card.contentTopInset
        anchors.rightMargin: card.contentRightInset
        anchors.bottomMargin: card.contentBottomInset
        anchors.leftMargin: card.contentLeftInset
        spacing: root.contentSpacing

        Item {
          width: parent.width
          height: root.headerHeight

          Text {
            textFormat: Text.PlainText
            anchors.left: parent.left
            anchors.right: chips.left
            anchors.rightMargin: Style.spacing.md
            anchors.verticalCenter: parent.verticalCenter
            text: root.keymap ? root.keymap.name : strings.t("empty")
            color: root.foreground
            opacity: root.keymap ? 1 : 0.6
            font.family: root.fontFamily
            font.pixelSize: Style.font.heading
            elide: Text.ElideRight
          }

          // Layer chips: the colour key for the legends, and the view switch.
          Row {
            id: chips
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.spacing.sm

            Repeater {
              model: root.keymap ? [-1].concat(root.keymap.active) : []
              delegate: Rectangle {
                id: chip
                required property int modelData
                readonly property bool current: root.view === modelData
                readonly property color tint: root.layerColor(modelData)

                width: chipText.implicitWidth + Style.spacing.controlPaddingX * 2
                height: root.headerHeight
                radius: root.cornerRadius
                color: Util.alpha(tint, current ? 0.28 : 0.06)
                border.width: 1
                border.color: Util.alpha(tint, current ? 1 : 0.45)

                Text {
                  id: chipText
                  textFormat: Text.PlainText
                  anchors.centerIn: parent
                  text: chip.modelData < 0 ? strings.t("view.all") : root.keymap.layers[chip.modelData].name
                  color: chip.tint
                  font.family: root.fontFamily
                  font.pixelSize: Style.font.bodySmall
                  font.bold: chip.current
                }

                MouseArea {
                  anchors.fill: parent
                  cursorShape: Qt.PointingHandCursor
                  onClicked: root.setView(chip.modelData)
                }
              }
            }
          }
        }

        Item {
          width: root.boardWidth
          height: root.boardHeight

          Repeater {
            model: root.keymap ? root.keymap.keys : []
            delegate: Rectangle {
              id: cap
              required property var modelData
              required property int index

              readonly property var base: Model.legendAt(root.keymap, 0, index)
              readonly property var own: root.view > 0 ? Model.legendAt(root.keymap, root.view, index) : null
              // Shown large: this layer's legend, or base showing through.
              readonly property var shown: own || base
              readonly property bool through: root.view > 0 && !own
              readonly property int target: shown ? shown.l : -1
              readonly property bool quiet: through || Model.isLetter(shown) || !shown || shown.t === ""
              readonly property color tint: target > 0 ? root.layerColor(target)
                                          : own ? root.layerColor(root.view) : root.foreground
              readonly property bool tinted: target > 0 || own !== null
              readonly property int inset: Math.max(3, Math.round(root.unit * 0.09))

              x: Math.round(modelData.x * root.unit) + root.keyGap / 2
              y: Math.round(modelData.y * root.unit) + root.keyGap / 2
              width: Math.round(modelData.w * root.unit) - root.keyGap
              height: Math.round(modelData.h * root.unit) - root.keyGap
              radius: Math.max(2, Math.round(root.cornerRadius * 0.6))
              color: Util.alpha(tint, tinted ? 0.16 : quiet ? 0.03 : 0.09)
              border.width: 1
              border.color: Util.alpha(tint, tinted ? 0.8 : quiet ? 0.12 : 0.32)

              Text {
                id: mainText
                textFormat: Text.PlainText
                anchors.left: parent.left
                anchors.top: parent.top
                anchors.right: legends.visible ? legends.left : parent.right
                anchors.leftMargin: cap.inset
                anchors.topMargin: cap.inset - 1
                anchors.rightMargin: 2
                text: cap.shown ? cap.shown.t : ""
                color: cap.tint
                opacity: cap.target > 0 ? 1 : cap.through ? 0.3 : Model.isLetter(cap.shown) ? 0.5 : 1
                font.family: root.fontFamily
                font.pixelSize: Style.font.body
                font.bold: cap.tinted
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Style.font.caption - 2
                elide: Text.ElideRight
              }

              // Hold action of a tap-hold key.
              Text {
                textFormat: Text.PlainText
                anchors.left: parent.left
                anchors.bottom: parent.bottom
                anchors.right: legends.visible ? legends.left : parent.right
                anchors.leftMargin: cap.inset
                anchors.bottomMargin: cap.inset - 1
                anchors.rightMargin: 2
                visible: text.length > 0
                text: cap.shown && !cap.through ? cap.shown.h : ""
                color: cap.tint
                opacity: 0.75
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
                fontSizeMode: Text.HorizontalFit
                minimumPixelSize: Style.font.caption - 3
                elide: Text.ElideRight
              }

              // All view: what the other layers put on this key.
              Column {
                id: legends
                visible: root.view === -1
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.rightMargin: cap.inset
                anchors.topMargin: cap.inset - 1
                spacing: 0

                Repeater {
                  model: legends.visible ? root.corners : []
                  delegate: Text {
                    required property int modelData
                    readonly property var item: Model.legendAt(root.keymap, modelData, cap.index)
                    textFormat: Text.PlainText
                    anchors.right: parent.right
                    width: Math.min(implicitWidth, cap.width * 0.62)
                    horizontalAlignment: Text.AlignRight
                    text: item ? item.t : ""
                    color: root.layerColor(modelData)
                    font.family: root.fontFamily
                    font.pixelSize: Style.font.caption
                    font.bold: true
                    elide: Text.ElideRight
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
