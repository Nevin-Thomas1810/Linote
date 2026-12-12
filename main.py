#!/usr/bin/env python3
"""Linote — a calm, translucent, minimal notepad for Linux.

GTK4 / PyGObject, no extra dependencies required for the core app.
Images need Pillow (optional, only for the image converter).
"""
import json
import os
import random
import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

import converter as conv  # noqa: E402

APP_ID = "io.github.Linote.Linote"
CONFIG_DIR = Path(GLib.get_user_config_dir()) / "linote"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_FILE = CONFIG_DIR / "config.json"
SESSION_FILE = CONFIG_DIR / "session.json"

WORDS = ("the of and a to in is you that it he was for on are as with his they i at "
         "be this have from or one had by word but not what all were we when your can "
         "said there use an each which she do how their if will up other about out many "
         "then them these so some her would make like him into time has look two more "
         "write go see number no way could people my than first water been call who oil "
         "its now find long down day did get come made may part over new sound take only "
         "little work know place year live me back give most very after thing our just "
         "name good sentence man think say great where help through much before line right "
         "too mean old any same tell boy follow came want show also around form three small "
         "set put end does another large must big even such because turn here why ask went "
         "men read need land different home us move try kind hand picture again change off "
         "play spell air away animal house point page letter mother answer found study still "
         "learn should world high every near add food between own below country plant last "
         "school father keep tree never start city earth eye light thought head under story "
         "saw left few while along might close something seem next hard open example begin "
         "life always those both paper together got group often run").split()

THEMES = {
    "midnight": {
        "label": "🌙 Midnight", "dark": True,
        "bg1": "rgba(30,32,52,0.90)", "bg2": "rgba(14,15,26,0.94)",
        "sidebar": "rgba(8,9,16,0.42)", "editor": "rgba(255,255,255,0.045)",
        "text": "#eef0ff", "muted": "#9aa0b8", "faint": "#6b718c",
        "border": "rgba(255,255,255,0.10)", "btn": "rgba(255,255,255,0.065)",
        "btn_hover": "rgba(255,255,255,0.13)", "accent": "#8b7bff",
        "accent2": "#ff9a7a", "good": "#7ee2a8", "bad": "#ff7a7a",
        "sel": "rgba(139,123,255,0.38)", "entry": "rgba(255,255,255,0.08)",
    },
    "sakura": {
        "label": "🌸 Sakura", "dark": False,
        "bg1": "rgba(255,238,244,0.88)", "bg2": "rgba(255,228,238,0.92)",
        "sidebar": "rgba(255,255,255,0.38)", "editor": "rgba(255,255,255,0.55)",
        "text": "#4a2438", "muted": "#9c6a80", "faint": "#c39ba9",
        "border": "rgba(180,80,120,0.16)", "btn": "rgba(255,255,255,0.45)",
        "btn_hover": "rgba(255,255,255,0.75)", "accent": "#ff6f9d",
        "accent2": "#ffab6e", "good": "#3da36a", "bad": "#e04636",
        "sel": "rgba(255,111,157,0.28)", "entry": "rgba(255,255,255,0.6)",
    },
    "matcha": {
        "label": "🍵 Matcha", "dark": False,
        "bg1": "rgba(232,245,234,0.88)", "bg2": "rgba(214,238,219,0.92)",
        "sidebar": "rgba(255,255,255,0.36)", "editor": "rgba(255,255,255,0.55)",
        "text": "#20402c", "muted": "#6d8a74", "faint": "#9db8a4",
        "border": "rgba(60,120,80,0.16)", "btn": "rgba(255,255,255,0.45)",
        "btn_hover": "rgba(255,255,255,0.75)", "accent": "#3da36a",
        "accent2": "#8bc34a", "good": "#2e7d4f", "bad": "#e04636",
        "sel": "rgba(61,163,106,0.26)", "entry": "rgba(255,255,255,0.6)",
    },
    "porcelain": {
        "label": "🤍 Porcelain", "dark": False,
        "bg1": "rgba(248,248,250,0.90)", "bg2": "rgba(238,239,244,0.94)",
        "sidebar": "rgba(255,255,255,0.42)", "editor": "rgba(255,255,255,0.62)",
        "text": "#23262e", "muted": "#7a7f8c", "faint": "#a8adb9",
        "border": "rgba(30,30,40,0.10)", "btn": "rgba(30,30,40,0.05)",
        "btn_hover": "rgba(30,30,40,0.10)", "accent": "#5b8cff",
        "accent2": "#8b7bff", "good": "#3da36a", "bad": "#e04636",
        "sel": "rgba(91,140,255,0.26)", "entry": "rgba(255,255,255,0.7)",
    },
}

WELCOME = """Welcome to Linote ✍️

A calm little notepad that lives in the frosted glass.

Try it out
•  Ctrl+N  new note · Ctrl+O open · Ctrl+S save
•  Ctrl+F  find · Ctrl+H  find & replace
•  F11  zen focus mode · Ctrl+B  hide the sidebar
•  Double-click a tab (or F2) to rename its file
•  The sidebar's Converter turns txt / md / html / pdf / docx
  (and images, with Pillow) into each other — plus handy text tools.
•  Psst… there's a typing test hidden in here somewhere.
  The Typing test button in the sidebar's Tools section is a good place to start.
  (Or press Ctrl+Shift+T.)

Your tabs and unsaved notes come back next time you open Linote.
Happy writing! ☕
"""


def _load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def _save_json(path, data):
    try:
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def set_css(widget, name, on):
    """Gtk4 widgets have add/remove_css_class but no toggle."""
    if on:
        widget.add_css_class(name)
    else:
        widget.remove_css_class(name)


class NoteTab:
    _next = 0

    def __init__(self, win, path=None, text=""):
        NoteTab._next += 1
        self.id = NoteTab._next
        self.path = path  # str or None (untitled)
        self.view = Gtk.TextView()
        self.view.set_hexpand(True)
        self.view.set_vexpand(True)
        self.view.set_left_margin(22)
        self.view.set_right_margin(22)
        self.view.set_top_margin(14)
        self.view.set_bottom_margin(14)
        self.view.add_css_class("editor")
        self.buffer = self.view.get_buffer()
        self.buffer.set_text(text)
        self.buffer.set_modified(False)
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.set_child(self.view)
        self.scroll.add_css_class("editor-scroll")
        # Tab pill: a plain container box holding TWO SIBLING buttons
        # (switch + close). The close button must NOT be nested inside the
        # switch button: GTK4 buttons use capture-phase gestures, so an
        # outer button claims clicks on a nested inner button and the ✕
        # never fires (clicking it just re-selected the tab).
        self.tab_btn = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self.tab_btn.add_css_class("tab")
        self.label = Gtk.Label(label=self.display_name())
        self.label.set_ellipsize(Pango.EllipsizeMode.END)
        self.label.set_max_width_chars(18)
        self.dot = Gtk.Label(label="•")
        self.dot.set_visible(False)
        self.dot.add_css_class("tab-dot")
        label_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        label_box.append(self.label); label_box.append(self.dot)
        switch_btn = Gtk.Button()
        switch_btn.add_css_class("tab-main")
        switch_btn.set_child(label_box)
        switch_btn.connect("clicked", lambda *_: win.switch_to_tab(self))
        dbl = Gtk.GestureClick.new()
        dbl.set_button(1)
        dbl.connect("pressed", lambda _g, n, _x, _y: win.rename_tab(self) if n == 2 else None)
        switch_btn.add_controller(dbl)
        close = Gtk.Button(label="✕")
        close.add_css_class("tab-close")
        close.set_focusable(False)
        close.set_tooltip_text("Close tab")
        close.connect("clicked", lambda *_, t=self: win.close_tab(t))
        self.tab_btn.append(switch_btn)
        self.tab_btn.append(close)
        self._win = win
        self.buffer.connect("modified-changed", self._on_modified)
        self.buffer.connect("insert-text", lambda *_: win.refresh_status())
        self.buffer.connect("delete-range", lambda *_: win.refresh_status())
        self.buffer.connect("notify::cursor-position",
                             lambda *_: win.refresh_status())

    def display_name(self):
        return Path(self.path).name if self.path else "Untitled"

    def get_text(self):
        b = self.buffer.get_bounds()
        return self.buffer.get_text(b[0], b[1], False)

    def set_text(self, text):
        self.buffer.set_text(text)

    def _on_modified(self, *_):
        self.dot.set_visible(self.buffer.get_modified())
        set_css(self.tab_btn, "dirty", self.buffer.get_modified())
        self._win.refresh_status()
        self._win.schedule_session_save()

    def focus(self):
        self.view.grab_focus()


class LinoteWindow(Gtk.Window):
    def __init__(self, app):
        super().__init__(application=app, title="Linote")
        self.set_default_size(1100, 700)
        self.tabs = []
        self.active = None
        self.zen = False
        self.config = _load_json(CONFIG_FILE, {})
        self.theme_name = self.config.get("theme", "midnight")
        if self.theme_name not in THEMES:
            self.theme_name = "midnight"
        self.font_family = self.config.get("font_family", "Sans")
        self.font_size = float(self.config.get("font_size", 12.5))
        self.wrap = bool(self.config.get("wrap", True))
        self.recent = self.config.get("recent", [])
        self.pb = self.config.get("typing_pb", {})
        self._session_timer = None
        self._toast_timer = None
        self._active_chooser = None
        self._logo_clicks = 0
        self._logo_last = 0.0
        # converter state
        self.conv_source_file = None
        self.conv_payload = None       # bytes
        self.conv_suggested = None
        # typing state
        self.tt_reset_state()

        self._build_css()
        self._build_ui()
        self._restore_session()
        self._rebuild_recent()
        self._apply_wrap()
        self.connect("close-request", self._on_close_request)
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)

    # ------------------------------------------------------------------ CSS
    def _build_css(self):
        self.css = Gtk.CssProvider()
        disp = Gdk.Display.get_default()
        if disp:
            Gtk.StyleContext.add_provider_for_display(
                disp, self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._refresh_css()

    def _refresh_css(self):
        t = THEMES[self.theme_name]
        css = f"""
        window {{ background: transparent; }}
        .root {{
            background: linear-gradient(135deg, {t['bg1']}, {t['bg2']});
            border: 1px solid {t['border']}; border-radius: 0 0 20px 20px;
            box-shadow: 0 18px 60px rgba(0,0,0,0.45);
        }}
        headerbar {{
            background: linear-gradient(90deg, {t['bg1']}, {t['bg2']});
            border: 1px solid {t['border']}; border-bottom: none;
            border-radius: 20px 20px 0 0; box-shadow: none; min-height: 46px;
        }}
        headerbar entry, headerbar button {{ }}
        .sidebar {{ background: {t['sidebar']}; border-right: 1px solid {t['border']}; }}
        .logo {{ font-size: 20px; font-weight: 800; color: {t['text']}; }}
        .side-btn {{
            background: {t['btn']}; color: {t['text']}; border: 1px solid {t['border']};
            border-radius: 11px; padding: 7px 10px; font-weight: 600;
        }}
        .side-btn:hover {{ background: {t['btn_hover']}; }}
        .accent-btn {{
            background: linear-gradient(90deg, {t['accent']}, {t['accent2']});
            color: white; border: none; border-radius: 11px; padding: 7px 10px; font-weight: 700;
        }}
        .accent-btn:hover {{ opacity: 0.9; }}
        .section-label {{ color: {t['muted']}; font-size: 10.5px; font-weight: 800; letter-spacing: 1.2px; }}
        .recent-btn {{
            background: transparent; color: {t['muted']}; border: none; border-radius: 8px;
            padding: 4px 8px; font-size: 12px;
        }}
        .recent-btn:hover {{ background: {t['btn_hover']}; color: {t['text']}; }}
        .theme-dot {{ border-radius: 999px; min-width: 24px; min-height: 24px; padding: 0;
                      border: 2px solid transparent; }}
        .theme-dot.active {{ border-color: {t['text']}; }}
        .tabbar {{ background: transparent; padding: 6px 8px 2px 8px; }}
        .tab {{
            background: transparent; color: {t['muted']}; border: 1px solid transparent;
            border-radius: 999px; padding: 2px 4px 2px 8px; font-size: 12.5px; font-weight: 600;
        }}
        .tab:hover {{ background: {t['btn_hover']}; }}
        .tab.active {{
            background: {t['editor']}; color: {t['text']}; border-color: {t['border']};
        }}
        .tab-main {{
            background: transparent; border: none; box-shadow: none;
            padding: 2px 3px; min-width: 0; min-height: 0; color: inherit;
        }}
        .tab-main:hover {{ background: transparent; }}
        .tab-close {{ background: transparent; border: none; box-shadow: none; color: {t['muted']};
                      min-width: 22px; min-height: 22px; padding: 0; font-size: 11px; border-radius: 999px; }}
        .tab-close:hover {{ color: {t['text']}; background: {t['btn_hover']}; }}
        .tab-dot {{ color: {t['accent2']}; font-weight: 800; }}
        .editor-scroll {{ background: {t['editor']}; }}
        /* Font must go on the textview itself: GTK4's GtkTextView takes
           its Pango font from its own style context, so font-* on the
           inner `text` child node is silently ignored (background/color
           there still work). */
        textview.editor {{
            background: transparent; color: {t['text']};
            font-family: "{self.font_family}", Sans; font-size: {self.font_size}pt;
        }}
        textview.editor text {{ background: transparent; color: {t['text']}; }}
        textview.editor selection {{ background: {t['sel']}; }}
        .statusbar {{ color: {t['muted']}; font-size: 11.5px; padding: 4px 12px;
                      border-top: 1px solid {t['border']}; }}
        .findbar {{ background: {t['sidebar']}; border-bottom: 1px solid {t['border']}; padding: 6px 10px; }}
        entry, searchentry {{
            background: {t['entry']}; color: {t['text']}; border: 1px solid {t['border']};
            border-radius: 9px; padding: 5px 9px;
        }}
        dropdown {{ background: {t['btn']}; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 9px; }}
        .pill {{ background: {t['btn']}; color: {t['text']}; border: 1px solid {t['border']};
                 border-radius: 999px; padding: 5px 14px; font-weight: 600; }}
        .pill:hover {{ background: {t['btn_hover']}; }}
        .pill.active {{ background: linear-gradient(90deg, {t['accent']}, {t['accent2']}); color: white; border: none; }}
        .tool-btn {{ background: {t['btn']}; color: {t['text']}; border: 1px solid {t['border']};
                     border-radius: 999px; padding: 5px 12px; font-size: 12px; font-weight: 600; }}
        .tool-btn:hover {{ background: {t['btn_hover']}; }}
        .card {{ background: {t['editor']}; border: 1px solid {t['border']}; border-radius: 16px; padding: 16px; }}
        .title-big {{ font-size: 24px; font-weight: 800; color: {t['text']}; }}
        .subtitle {{ color: {t['muted']}; font-size: 12.5px; }}
        .tt-text {{ color: {t['text']}; font-size: 21px; font-weight: 600; }}
        .hidden-entry {{ opacity: 0; min-height: 2px; padding: 0; border: none;
                         background: transparent; color: transparent; caret-color: transparent; }}
        .toast {{
            background: {t['text']}; color: {t['bg2']}; border-radius: 999px;
            padding: 8px 18px; font-weight: 700; font-size: 12.5px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.35);
        }}
        .ghost {{ background: transparent; border: none; color: {t['muted']}; }}
        .ghost:hover {{ color: {t['text']}; }}
        .dot-midnight {{ color: #8b7bff; }}
        .dot-sakura {{ color: #ff6f9d; }}
        .dot-matcha {{ color: #3da36a; }}
        .dot-porcelain {{ color: #5b8cff; }}
        switch {{ }}
        progressbar {{ }}
        """
        self.css.load_from_string(css)
        # _refresh_css runs before the sidebar exists (from _build_css in
        # __init__), so guard; afterwards this keeps the readout in sync
        # for the A-/A+ buttons, Ctrl +/-/0 and the family dropdown alike.
        lbl = getattr(self, "font_size_label", None)
        if lbl is not None:
            lbl.set_text(f"{self.font_size:g} pt")

    # ------------------------------------------------------------------- UI
    def _side_button(self, icon, label, handler, accent=False):
        btn = Gtk.Button()
        btn.add_css_class("accent-btn" if accent else "side-btn")
        h = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        img = Gtk.Image.new_from_icon_name(icon)
        img.set_pixel_size(15)
        h.append(img); h.append(Gtk.Label(label=label))
        btn.set_child(h)
        btn.connect("clicked", handler)
        return btn

    def _build_ui(self):
        overlay = Gtk.Overlay()
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.add_css_class("root")
        overlay.set_child(root)
        self.set_child(overlay)
        self._overlay = overlay
        self._root = root

        # header bar
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        self.title_label = Gtk.Label(label="Linote")
        self.title_label.add_css_class("logo")
        header.set_title_widget(self.title_label)
        self.side_toggle = Gtk.Button(icon_name="view-sidebar-symbolic")
        self.side_toggle.add_css_class("ghost")
        self.side_toggle.set_tooltip_text("Toggle sidebar (Ctrl+B)")
        self.side_toggle.connect("clicked", lambda *_: self._toggle_sidebar())
        header.pack_start(self.side_toggle)
        for icon, tip, fn in [
            ("go-down-symbolic", "Find (Ctrl+F)", lambda *_: self._toggle_find(replace=False)),
            ("folder-open-symbolic", "Converter", lambda *_: self.show_view("converter")),
            ("input-keyboard-symbolic", "Typing test (Ctrl+Shift+T)", lambda *_: self.start_typing_test()),
        ]:
            b = Gtk.Button(icon_name=icon)
            b.add_css_class("ghost"); b.set_tooltip_text(tip)
            b.connect("clicked", fn)
            header.pack_end(b)
        # Explicit titlebar: otherwise GTK draws its own default one above ours.
        self.set_titlebar(header)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        root.append(body)
        self._body = body
        body.append(self._build_sidebar())

        # main stack: editor / converter / typing
        self.main_stack = Gtk.Stack()
        self.main_stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.main_stack.set_transition_duration(180)
        self.main_stack.set_hexpand(True)
        body.append(self.main_stack)
        self.main_stack.add_named(self._build_editor_page(), "editor")
        self.main_stack.add_named(self._build_converter_page(), "converter")
        self.main_stack.add_named(self._build_typing_page(), "typing")

        # status bar
        self.status = Gtk.Label(label="")
        self.status.add_css_class("statusbar")
        self.status.set_xalign(0)
        root.append(self.status)

        # toast — IMPORTANT: as an overlay child this revealer is allocated
        # over the WHOLE window, so it must never be a click target or it
        # swallows every mouse click (buttons would look dead while
        # keyboard shortcuts still worked).
        self.toast_revealer = Gtk.Revealer()
        self.toast_revealer.set_can_target(False)
        self.toast_revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_UP)
        self.toast_label = Gtk.Label(label="")
        self.toast_label.add_css_class("toast")
        toast_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        toast_box.set_halign(Gtk.Align.CENTER)
        toast_box.set_valign(Gtk.Align.END)
        toast_box.set_margin_bottom(18)
        toast_box.append(self.toast_label)
        self.toast_revealer.set_child(toast_box)
        overlay.add_overlay(self.toast_revealer)

    def _build_sidebar(self):
        # Outer fixed-width panel; the inner content lives in a scroller so
        # it can never force a tall minimum window height (762px before —
        # that stopped the window maximizing on shorter screens).
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer.add_css_class("sidebar")
        outer.set_size_request(228, -1)
        self.sidebar = outer
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        # NOTE: no hexpand here — it made the parent box stretch the whole
        # sidebar to ~590px. Width comes from outer's size request (228px);
        # only the height should expand.
        scroller.set_vexpand(True)
        outer.append(scroller)
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        side.set_margin_top(10); side.set_margin_bottom(10)
        side.set_margin_start(10); side.set_margin_end(10)
        scroller.set_child(side)

        logo_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        logo = Gtk.Label(label="✎ Linote")
        logo.add_css_class("logo")
        logo.set_xalign(0)
        # triple-click the logo = the other secret way in
        logo_btn = Gtk.Button()
        logo_btn.add_css_class("ghost"); logo_btn.set_child(logo)
        logo_btn.set_halign(Gtk.Align.START)
        logo_btn.connect("clicked", self._on_logo_click)
        logo_row.append(logo_btn)
        new_btn = Gtk.Button(icon_name="document-new-symbolic")
        new_btn.add_css_class("ghost")
        new_btn.set_tooltip_text("New note (Ctrl+N)")
        new_btn.connect("clicked", lambda *_: self.new_tab())
        logo_row.append(new_btn)
        side.append(logo_row)

        side.append(self._side_button("document-new-symbolic", "New note", lambda *_: self.new_tab()))
        side.append(self._side_button("document-open-symbolic", "Open…  Ctrl+O", lambda *_: self.open_file()))
        side.append(self._side_button("document-save-symbolic", "Save  Ctrl+S", lambda *_: self.save_active()))
        side.append(self._side_button("document-save-as-symbolic", "Save as…", lambda *_: self.save_active(force=True)))
        side.append(self._side_button("document-edit-symbolic", "Rename file…  F2", lambda *_: self.rename_tab()))

        side.append(self._section("RECENT"))
        self.recent_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        side.append(self.recent_box)

        side.append(self._section("TOOLS"))
        side.append(self._side_button("emblem-system-symbolic", "File converter", lambda *_: self.show_view("converter")))
        side.append(self._side_button("edit-find-symbolic", "Find & replace", lambda *_: (self.show_view("editor"), self._toggle_find(replace=True))))
        side.append(self._side_button("view-restyle-symbolic", "Zen focus  F11", lambda *_: self._toggle_zen()))
        # Typing test lives in TOOLS (always visible) rather than pinned to
        # the bottom, where short windows would scroll it out of sight.
        side.append(self._side_button("input-keyboard-symbolic", "Typing test", lambda *_: self.start_typing_test()))
        hint = Gtk.Label(label="Ctrl+Shift+T works too…")
        hint.add_css_class("subtitle"); hint.set_xalign(0)
        side.append(hint)

        side.append(self._section("APPEARANCE"))
        dots = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        midway = {"midnight": "#8b7bff", "sakura": "#ff6f9d", "matcha": "#3da36a", "porcelain": "#5b8cff"}
        for name, colour in midway.items():
            d = Gtk.Button()
            d.add_css_class("theme-dot")
            d.set_tooltip_text(THEMES[name]["label"])
            d.set_css_classes(["theme-dot"] + (["active"] if name == self.theme_name else []))
            sw = Gtk.Label(label="●")
            sw.add_css_class(f"dot-{name}")
            d.set_child(sw)
            d.connect("clicked", lambda *_, n=name: self.set_theme(n))
            dots.append(d)
            setattr(self, f"_dot_{name}", d)
        side.append(dots)
        # font row
        font_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        font_row.append(Gtk.Label(label="Font size"))
        for lbl, delta in [("A−", -1), ("A+", 1)]:
            b = Gtk.Button(label=lbl); b.add_css_class("pill")
            b.connect("clicked", lambda *_, d=delta: self._change_font_size(d))
            font_row.append(b)
        self.font_size_label = Gtk.Label(label=f"{self.font_size:g} pt")
        self.font_size_label.add_css_class("subtitle")
        font_row.append(self.font_size_label)
        side.append(font_row)
        fonts = Gtk.DropDown.new(Gtk.StringList.new(["Sans", "Serif", "Monospace", "Cursive"]), None)
        idx = ["Sans", "Serif", "Monospace", "Cursive"].index(self.font_family) if self.font_family in ["Sans", "Serif", "Monospace", "Cursive"] else 0
        fonts.set_selected(idx)
        fonts.connect("notify::selected", self._on_font_changed)
        side.append(fonts)
        wrap_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        wrap_row.append(Gtk.Label(label="Word wrap"))
        self.wrap_switch = Gtk.Switch(state=self.wrap)
        self.wrap_switch.connect("state-set", self._on_wrap_toggled)
        wrap_row.append(self.wrap_switch)
        side.append(wrap_row)

        side.append(Gtk.Separator())
        spacer = Gtk.Label()
        spacer.set_vexpand(True)
        side.append(spacer)
        return outer

    def _section(self, text):
        lbl = Gtk.Label(label=text)
        lbl.add_css_class("section-label")
        lbl.set_xalign(0)
        lbl.set_margin_top(8)
        return lbl

    def _build_editor_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        # tab bar
        tab_scroll = Gtk.ScrolledWindow()
        tab_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        tab_scroll.add_css_class("tabbar")
        self.tab_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        tab_scroll.set_child(self.tab_box)
        page.append(tab_scroll)
        # find bar (hidden)
        self.find_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.find_bar.add_css_class("findbar")
        self.find_entry = Gtk.SearchEntry(placeholder_text="Find…")
        self.find_entry.set_hexpand(True)
        self.replace_entry = Gtk.Entry(placeholder_text="Replace with…")
        self.replace_entry.set_hexpand(True)
        self.replace_entry.set_visible(False)
        for lbl, fn in [("↑", lambda *_: self._find(direction=-1)),
                        ("↓", lambda *_: self._find(direction=1)),
                        ("Replace", lambda *_: self._replace_one()),
                        ("All", lambda *_: self._replace_all()),
                        ("✕", lambda *_: self._toggle_find(force=False))]:
            b = Gtk.Button(label=lbl); b.add_css_class("pill")
            b.connect("clicked", fn)
            self.find_bar.append(b)
        self.find_bar.prepend(self.find_entry)
        self.find_bar.append(self.replace_entry)
        # order: find, replace, buttons — rebuild politely
        self.find_bar.reorder_child_after(self.replace_entry, self.find_entry)
        self.find_bar.set_visible(False)
        page.append(self.find_bar)
        self.find_entry.connect("activate", lambda *_: self._find(1))
        self.replace_entry.connect("activate", lambda *_: self._replace_one())
        # editor stack (one page per tab)
        self.editor_stack = Gtk.Stack()
        self.editor_stack.set_hexpand(True); self.editor_stack.set_vexpand(True)
        page.append(self.editor_stack)
        return page

    # ------------------------------------------------------------ converter
    def _build_converter_page(self):
        outer = Gtk.ScrolledWindow()
        outer.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        page.set_margin_top(22); page.set_margin_bottom(22)
        page.set_margin_start(26); page.set_margin_end(26)
        outer.set_child(page)

        title = Gtk.Label(label="File converter 🪄")
        title.add_css_class("title-big"); title.set_xalign(0)
        sub = Gtk.Label(label="Turn notes into other things — text ⇄ docs, images too.")
        sub.add_css_class("subtitle"); sub.set_xalign(0)
        page.append(title); page.append(sub)

        src_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        src_card.add_css_class("card")
        src_card.append(Gtk.Label(label="SOURCE"))
        self.conv_src_label = Gtk.Label(label="Current note")
        self.conv_src_label.set_xalign(0)
        src_card.append(self.conv_src_label)
        pick = Gtk.Button(label="Choose a file instead…")
        pick.add_css_class("pill")
        pick.connect("clicked", lambda *_: self._conv_pick_file())
        src_card.append(pick)
        use_current = Gtk.Button(label="Use current note")
        use_current.add_css_class("pill")
        use_current.connect("clicked", lambda *_: self._conv_use_current())
        src_card.append(use_current)
        page.append(src_card)

        opts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        opts.add_css_class("card")
        opts.append(Gtk.Label(label="TEXT / DOCUMENT OUTPUT"))
        self.conv_text_opts = Gtk.Grid(column_spacing=10, row_spacing=6)
        self.conv_text_opts.attach(Gtk.Label(label="Convert to"), 0, 0, 1, 1)
        self.conv_dst = Gtk.DropDown.new(
            Gtk.StringList.new([".txt", ".md", ".html", ".pdf", ".docx", ".json"]), None)
        self.conv_dst.set_selected(0)
        self.conv_text_opts.attach(self.conv_dst, 1, 0, 1, 1)
        opts.append(self.conv_text_opts)
        img_grid = Gtk.Grid(column_spacing=10, row_spacing=6)
        img_grid.attach(Gtk.Label(label="Image format"), 0, 0, 1, 1)
        self.conv_img_fmt = Gtk.DropDown.new(
            Gtk.StringList.new([".png", ".jpg", ".webp", ".bmp", ".gif"]), None)
        img_grid.attach(self.conv_img_fmt, 1, 0, 1, 1)
        img_grid.attach(Gtk.Label(label="Image tweak"), 0, 1, 1, 1)
        self.conv_img_mode = Gtk.DropDown.new(
            Gtk.StringList.new(["Keep as-is", "Black & white (grey)", "Invert colours", "Thumbnail (≤800px)"]), None)
        img_grid.attach(self.conv_img_mode, 1, 1, 1, 1)
        self.conv_img_box = img_grid
        self.conv_img_box.set_visible(False)
        opts.append(self.conv_img_box)
        page.append(opts)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        convert_btn = Gtk.Button(label="✨ Convert")
        convert_btn.add_css_class("accent-btn")
        convert_btn.connect("clicked", lambda *_: self._conv_convert())
        btn_row.append(convert_btn)
        save_btn = Gtk.Button(label="Save output…")
        save_btn.add_css_class("pill")
        save_btn.connect("clicked", lambda *_: self._conv_save())
        btn_row.append(save_btn)
        back = Gtk.Button(label="← Back to note")
        back.add_css_class("pill")
        back.connect("clicked", lambda *_: self.show_view("editor"))
        btn_row.append(back)
        page.append(btn_row)

        self.conv_msg = Gtk.Label(label="")
        self.conv_msg.add_css_class("subtitle"); self.conv_msg.set_xalign(0)
        self.conv_msg.set_wrap(True)
        page.append(self.conv_msg)

        self.conv_preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.conv_preview_box.set_visible(False)
        prev_lbl = Gtk.Label(label="PREVIEW  (you can tweak text before saving)")
        prev_lbl.add_css_class("section-label"); prev_lbl.set_xalign(0)
        self.conv_preview_box.append(prev_lbl)
        self.conv_preview = Gtk.TextView()
        self.conv_preview.add_css_class("editor")
        self.conv_preview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.conv_preview.set_size_request(-1, 180)
        self.conv_preview.set_left_margin(14); self.conv_preview.set_right_margin(14)
        prev_scroll = Gtk.ScrolledWindow()
        prev_scroll.set_child(self.conv_preview)
        prev_scroll.set_size_request(-1, 190)
        prev_scroll.add_css_class("editor-scroll")
        self.conv_preview_box.append(prev_scroll)
        self.conv_picture = Gtk.Picture()
        self.conv_picture.set_visible(False)
        self.conv_picture.set_size_request(-1, 200)
        self.conv_picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.conv_preview_box.append(self.conv_picture)
        page.append(self.conv_preview_box)

        # transforms on the current note
        tcard = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        tcard.add_css_class("card")
        tcard.append(Gtk.Label(label="TEXT TOOLS — apply to current note (or selected text)"))
        flow = Gtk.FlowBox()
        flow.set_max_children_per_line(4)
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_column_spacing(6); flow.set_row_spacing(6)
        tools = [
            ("UPPERCASE", "upper"), ("lowercase", "lower"), ("Title Case", "title"),
            ("Sentence case", "sentence"), ("camelCase", "camel"), ("snake_case", "snake"),
            ("Sort A→Z", "sort"), ("Sort Z→A", "sort_desc"), ("Remove duplicate lines", "dedupe"),
            ("Reverse lines", "reverse_lines"), ("Trim trailing space", "trim"),
            ("Add line numbers", "number"), ("Remove line numbers", "unnumber"),
            ("JSON pretty", "json_pretty"), ("JSON minify", "json_min"),
            ("Base64 encode", "b64enc"), ("Base64 decode", "b64dec"),
        ]
        for label, kind in tools:
            b = Gtk.Button(label=label); b.add_css_class("tool-btn")
            b.connect("clicked", lambda *_, k=kind: self._apply_transform(k))
            item = Gtk.FlowBoxChild(); item.set_child(b)
            flow.append(item)
        tcard.append(flow)
        note = Gtk.Label(label="Tip: select some text first to transform just that part.")
        note.add_css_class("subtitle"); note.set_xalign(0)
        tcard.append(note)
        page.append(tcard)
        return outer

    # ------------------------------------------------------------ typing test
    def tt_reset_state(self):
        self.tt_duration = 30
        self.tt_words = []
        self.tt_committed = []      # list of (word, typed_word)
        self.tt_current = ""
        self.tt_started_at = None
        self.tt_timer = None
        self.tt_remaining = 30
        self.tt_finished = False

    def _build_typing_page(self):
        # Wrapped in a scroller so this page doesn't force a large
        # minimum window size (it was the second-largest contributor).
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_margin_top(26); page.set_margin_bottom(26)
        page.set_margin_start(40); page.set_margin_end(40)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        title = Gtk.Label(label="Typing test")
        title.add_css_class("title-big"); title.set_xalign(0)
        head.append(title)
        head.append(Gtk.Label())  # spacer-ish (hexpand below)
        head.get_last_child().set_hexpand(True)
        back = Gtk.Button(label="← Back to note")
        back.add_css_class("pill")
        back.connect("clicked", lambda *_: (self._tt_stop_timer(), self.show_view("editor")))
        head.append(back)
        page.append(head)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.tt_dur_buttons = {}
        for secs in (15, 30, 60):
            b = Gtk.Button(label=f"{secs}s")
            b.add_css_class("pill" + (" active" if secs == self.tt_duration else ""))
            b.connect("clicked", lambda *_, s=secs: self._tt_set_duration(s))
            controls.append(b)
            self.tt_dur_buttons[secs] = b
        restart = Gtk.Button(label="↻ Restart (F5)")
        restart.add_css_class("pill")
        restart.connect("clicked", lambda *_: self._tt_new_round())
        controls.append(restart)
        self.tt_clock = Gtk.Label(label="30s")
        self.tt_clock.add_css_class("title-big")
        controls.append(self.tt_clock)
        self.tt_live = Gtk.Label(label="")
        self.tt_live.add_css_class("subtitle")
        controls.append(self.tt_live)
        page.append(controls)

        self.tt_progress = Gtk.ProgressBar()
        self.tt_progress.set_fraction(1.0)
        page.append(self.tt_progress)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card.add_css_class("card")
        self.tt_label = Gtk.Label(label="")
        self.tt_label.set_wrap(True)
        self.tt_label.set_justify(Gtk.Justification.LEFT)
        self.tt_label.add_css_class("tt-text")
        self.tt_label.set_xalign(0)
        card.append(self.tt_label)
        self.tt_entry = Gtk.Entry()
        self.tt_entry.add_css_class("hidden-entry")
        self.tt_entry.set_placeholder_text("")
        self.tt_entry.connect("changed", self._tt_on_changed)
        card.append(self.tt_entry)
        hint = Gtk.Label(label="Just start typing — it begins on your first key. Space moves to the next word. Esc goes back.")
        hint.add_css_class("subtitle"); hint.set_xalign(0)
        card.append(hint)
        page.append(card)

        self.tt_results = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.tt_results.set_visible(False)
        self.tt_result_title = Gtk.Label(label="")
        self.tt_result_title.add_css_class("title-big")
        self.tt_result_title.set_xalign(0)
        self.tt_results.append(self.tt_result_title)
        self.tt_result_detail = Gtk.Label(label="")
        self.tt_result_detail.add_css_class("subtitle")
        self.tt_result_detail.set_xalign(0)
        self.tt_results.append(self.tt_result_detail)
        again = Gtk.Button(label="↻ Go again")
        again.add_css_class("accent-btn"); again.set_halign(Gtk.Align.START)
        again.connect("clicked", lambda *_: self._tt_new_round())
        self.tt_results.append(again)
        page.append(self.tt_results)
        scroller.set_child(page)
        return scroller

    # --------------------------------------------------------------- helpers
    def show_toast(self, msg):
        self.toast_label.set_text(msg)
        self.toast_revealer.set_reveal_child(True)
        if self._toast_timer:
            GLib.source_remove(self._toast_timer)
        self._toast_timer = GLib.timeout_add(
            2400, lambda: (self.toast_revealer.set_reveal_child(False), False)[1])

    def show_view(self, name):
        self.main_stack.set_visible_child_name(name)
        if name == "editor" and self.active:
            self.active.focus()
        elif name == "converter":
            self._conv_refresh_source_label()
        elif name == "typing":
            self.tt_entry.grab_focus()

    def _toggle_sidebar(self):
        self.sidebar.set_visible(not self.sidebar.get_visible())

    def _toggle_zen(self):
        self.zen = not self.zen
        self.sidebar.set_visible(not self.zen)
        self.status.set_visible(not self.zen)
        self.side_toggle.set_visible(not self.zen)
        self.show_toast("Zen mode 🌿  (F11 or Esc to leave)" if self.zen else "Welcome back 👋")

    def _confirm(self, title, message, buttons, callback):
        """buttons: list of (label, response_id). callback(response_id)."""
        dlg = Gtk.Dialog(title=title, transient_for=self, modal=True)
        dlg.set_default_size(420, -1)
        area = dlg.get_content_area()
        lbl = Gtk.Label(label=message)
        lbl.set_wrap(True); lbl.set_margin_start(18); lbl.set_margin_end(18)
        lbl.set_margin_top(18); lbl.set_margin_bottom(18)
        lbl.set_xalign(0)
        area.append(lbl)
        for label, resp in buttons:
            dlg.add_button(label, resp)
        def on_resp(_d, response):
            dlg.destroy()
            callback(response)
        dlg.connect("response", on_resp)
        dlg.present()

    # ----------------------------------------------------------------- tabs
    def new_tab(self, path=None, text="", activate=True):
        tab = NoteTab(self, path=path, text=text)
        tab.view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR if self.wrap else Gtk.WrapMode.NONE)
        self.tabs.append(tab)
        self.editor_stack.add_named(tab.scroll, f"tab{tab.id}")
        self.tab_box.append(tab.tab_btn)
        if activate:
            self.switch_to_tab(tab)
        else:
            self._refresh_tab_styles()
        self.refresh_status()
        self.schedule_session_save()
        return tab

    def switch_to_tab(self, tab):
        self.active = tab
        self.editor_stack.set_visible_child_name(f"tab{tab.id}")
        self._refresh_tab_styles()
        self.title_label.set_text(
            "Linote — " + tab.display_name() + (" •" if tab.buffer.get_modified() else ""))
        self.refresh_status()
        tab.focus()

    def _refresh_tab_styles(self):
        for t in self.tabs:
            set_css(t.tab_btn, "active", t is self.active)

    def close_tab(self, tab):
        if tab.buffer.get_modified():
            self._confirm("Unsaved changes",
                          f"“{tab.display_name()}” has unsaved changes. Close anyway?\n"
                          "(Reopened drafts are kept in your session, just in case.)",
                          [("Keep writing", Gtk.ResponseType.CANCEL),
                           ("Close anyway", Gtk.ResponseType.ACCEPT)],
                          lambda r, t=tab: self._close_tab_now(t) if r == Gtk.ResponseType.ACCEPT else None)
        else:
            self._close_tab_now(tab)

    def _close_tab_now(self, tab):
        self.tabs.remove(tab)
        self.editor_stack.remove(tab.scroll)
        self.tab_box.remove(tab.tab_btn)
        if not self.tabs:
            # Closing the last tab quits the app (like Windows Notepad /
            # GNOME Text Editor). Session is saved on close, so reopening
            # restores whatever was open before the *previous* close.
            self.close()
            return
        if self.active is tab:
            self.switch_to_tab(self.tabs[-1])
        else:
            self._refresh_tab_styles()
        self.schedule_session_save()

    def _apply_wrap(self):
        mode = Gtk.WrapMode.WORD_CHAR if self.wrap else Gtk.WrapMode.NONE
        for t in self.tabs:
            t.view.set_wrap_mode(mode)

    # ------------------------------------------------------------ status bar
    def refresh_status(self):
        tab = self.active
        if not tab or self.main_stack.get_visible_child_name() != "editor":
            if self.main_stack.get_visible_child_name() == "typing":
                return
        if not tab:
            return
        text = tab.get_text()
        words = len(text.split()) if text.strip() else 0
        lines = text.count("\n") + 1 if text else 0
        it = tab.buffer.get_iter_at_mark(tab.buffer.get_insert())
        cursor = f"Ln {it.get_line() + 1}, Col {it.get_line_offset() + 1}"
        saved = "● unsaved" if tab.buffer.get_modified() else "saved"
        self.status.set_text(
            f"{tab.display_name()}   ·   {words} words · {len(text)} chars · {lines} lines"
            f"   ·   {cursor}   ·   {saved}   ·   UTF-8")
        self.title_label.set_text(
            "Linote — " + tab.display_name() + (" •" if tab.buffer.get_modified() else ""))

    # --------------------------------------------------------------- saving
    def _save_config(self):
        self.config.update({
            "theme": self.theme_name, "font_family": self.font_family,
            "font_size": self.font_size, "wrap": self.wrap,
            "recent": self.recent, "typing_pb": self.pb,
        })
        _save_json(CONFIG_FILE, self.config)

    def schedule_session_save(self):
        if self._session_timer:
            GLib.source_remove(self._session_timer)
        self._session_timer = GLib.timeout_add(600, self._save_session)

    def _save_session(self):
        self._session_timer = None
        data = {"active": self.tabs.index(self.active) if self.active in self.tabs else 0,
                "tabs": []}
        for t in self.tabs:
            entry = {"path": t.path}
            if t.buffer.get_modified() or not t.path:
                entry["text"] = t.get_text()
            data["tabs"].append(entry)
        _save_json(SESSION_FILE, data)
        return False

    def _restore_session(self):
        data = _load_json(SESSION_FILE, {})
        tabs = data.get("tabs", []) if isinstance(data, dict) else []
        # skip empty auto-created untitled tabs from a previous pristine run
        usable = [t for t in tabs if t.get("path") or t.get("text", "").strip()]
        if usable:
            for entry in usable:
                path = entry.get("path")
                text = entry.get("text")
                if text is None and path and Path(path).exists():
                    try:
                        text = Path(path).read_text(encoding="utf-8", errors="replace")
                    except Exception:
                        text = ""
                tab = self.new_tab(path=path, text=text or "", activate=False)
                if entry.get("text") is not None:
                    tab.buffer.set_modified(True)
            idx = data.get("active", 0)
            self.switch_to_tab(self.tabs[min(idx, len(self.tabs) - 1)])
        else:
            self.new_tab(text=WELCOME)

    def _on_close_request(self, *_):
        self._save_session()
        self._save_config()
        return False  # allow close Gtk

    # ------------------------------------------------------------- file ops
    def _chooser(self, title, action, accept_label, suggested=None):
        chooser = Gtk.FileChooserNative(
            title=title, transient_for=self, action=action, accept_label=accept_label)
        if suggested and action == Gtk.FileChooserAction.SAVE:
            chooser.set_current_name(suggested)
        return chooser

    def _run_chooser(self, chooser, on_accept):
        """Show a chooser and call on_accept(path) if accepted.

        Keeps a strong reference on self while the (async, portal-based)
        dialog is open, so it can't be garbage-collected mid-flight.
        """
        self._active_chooser = chooser
        def on_resp(_c, response):
            self._active_chooser = None
            if response == Gtk.ResponseType.ACCEPT:
                p = self._path_from_file(chooser.get_file())
                if p:
                    on_accept(p)
        chooser.connect("response", on_resp)
        chooser.show()

    def _path_from_file(self, gfile):
        if gfile is None:
            return None
        p = gfile.get_path()
        if p:
            return p
        uri = gfile.get_uri()
        if uri and uri.startswith("file://"):
            return GLib.uri_unescape(uri[len("file://"):].split("?")[0], None)
        return uri

    def open_file(self, path=None):
        if path:
            self._open_path(path)
            return
        chooser = self._chooser("Open file", Gtk.FileChooserAction.OPEN, "Open")
        self._run_chooser(chooser, lambda p: self._open_path(p))

    def _open_path(self, path):
        # already open?
        for t in self.tabs:
            if t.path == path:
                self.show_view("editor"); self.switch_to_tab(t)
                return
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            self.show_toast(f"Couldn't open: {e}")
            return
        self.show_view("editor")
        tab = self.new_tab(path=path, text=text)
        tab.buffer.set_modified(False)
        self._add_recent(path)
        self.show_toast(f"Opened {Path(path).name}")

    def _add_recent(self, path):
        if path in self.recent:
            self.recent.remove(path)
        self.recent.insert(0, path)
        self.recent = self.recent[:8]
        self._save_config()
        self._rebuild_recent()

    def _rebuild_recent(self):
        child = self.recent_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.recent_box.remove(child)
            child = nxt
        if not self.recent:
            lbl = Gtk.Label(label="(nothing yet)")
            lbl.add_css_class("subtitle"); lbl.set_xalign(0)
            self.recent_box.append(lbl)
            return
        for p in self.recent:
            b = Gtk.Button(label="📄 " + Path(p).name)
            b.add_css_class("recent-btn"); b.set_halign(Gtk.Align.START)
            b.set_tooltip_text(p)
            b.connect("clicked", lambda *_, pp=p: self.open_file(pp))
            self.recent_box.append(b)

    def save_active(self, force=False):
        tab = self.active
        if not tab:
            return
        if tab.path and not force:
            self._write_tab(tab, tab.path)
            return
        suggested = Path(tab.path).name if tab.path else "Untitled.txt"
        chooser = self._chooser("Save as", Gtk.FileChooserAction.SAVE, "Save", suggested)
        def after(p):
            if not Path(p).suffix:
                p += ".txt"
            self._write_tab(tab, p)
        self._run_chooser(chooser, after)

    def _write_tab(self, tab, path):
        try:
            Path(path).write_text(tab.get_text(), encoding="utf-8")
            tab.path = path
            tab.label.set_text(tab.display_name())
            tab.buffer.set_modified(False)
            self._add_recent(path)
            self.refresh_status()
            self.schedule_session_save()
            self.show_toast(f"Saved {Path(path).name} ✓")
        except Exception as e:
            self.show_toast(f"Couldn't save: {e}")

    # ----------------------------------------------------------------- rename
    def rename_tab(self, tab=None):
        """Rename the file behind a tab (sidebar button, F2, or tab double-click)."""
        tab = tab or self.active
        if not tab:
            self.show_toast("Open a note first")
            return
        self.switch_to_tab(tab)
        if not tab.path:
            self.show_toast("This note has no file yet — saving it first…")
            self.save_active(force=True)
            return
        old_path = Path(tab.path)
        dlg = Gtk.Dialog(title="Rename file", transient_for=self, modal=True)
        dlg.set_default_size(440, -1)
        area = dlg.get_content_area()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_start(18); box.set_margin_end(18)
        box.set_margin_top(18); box.set_margin_bottom(18)
        where = Gtk.Label(label=f"Renaming in {old_path.parent}")
        where.add_css_class("subtitle"); where.set_xalign(0)
        entry = Gtk.Entry()
        entry.set_text(old_path.name)
        entry.set_hexpand(True)
        box.append(where); box.append(entry)
        area.append(box)
        dlg.add_button("Cancel", Gtk.ResponseType.CANCEL)
        rename_btn = dlg.add_button("Rename", Gtk.ResponseType.ACCEPT)
        rename_btn.add_css_class("accent-btn")
        entry.connect("activate", lambda *_: dlg.response(Gtk.ResponseType.ACCEPT))
        entry.grab_focus()
        entry.select_region(0, len(old_path.stem))

        def on_response(_d, response):
            new_name = entry.get_text().strip()
            dlg.destroy()
            if response != Gtk.ResponseType.ACCEPT:
                return
            self._do_rename(tab, old_path, new_name)

        dlg.connect("response", on_response)
        dlg.present()

    def _do_rename(self, tab, old_path, new_name):
        if not new_name:
            self.show_toast("File name can't be empty")
            return
        if "/" in new_name or "\\" in new_name:
            self.show_toast("File names can't contain /")
            return
        if new_name == old_path.name:
            self.show_toast("No change")
            return
        new_path = old_path.parent / new_name
        for other in self.tabs:
            if other is not tab and other.path and Path(other.path) == new_path:
                self.show_toast(f"“{new_name}” is already open in another tab")
                return
        if new_path.exists():
            self._confirm("File already exists",
                          f"“{new_name}” already exists in this folder.\nReplace it? The old file will be overwritten.",
                          [("Cancel", Gtk.ResponseType.CANCEL),
                           ("Replace", Gtk.ResponseType.ACCEPT)],
                          lambda r: self._apply_rename(tab, old_path, new_path, overwrite=True)
                          if r == Gtk.ResponseType.ACCEPT else None)
        else:
            self._apply_rename(tab, old_path, new_path, overwrite=False)

    def _apply_rename(self, tab, old_path, new_path, overwrite=False):
        try:
            if overwrite:
                old_path.replace(new_path)  # rename, overwriting the target
            else:
                old_path.rename(new_path)
        except Exception as e:
            self.show_toast(f"Couldn't rename: {e}")
            return
        tab.path = str(new_path)
        tab.label.set_text(tab.display_name())
        # keep Recent pointing at the new name, in the same position
        self.recent = [str(new_path) if r == str(old_path) else r for r in self.recent]
        self._save_config()
        self._rebuild_recent()
        self.refresh_status()
        self.schedule_session_save()
        self.show_toast(f"Renamed to {new_path.name} ✓")

    # ------------------------------------------------------------- find/replace
    def _toggle_find(self, replace=False, force=None):
        visible = self.find_bar.get_visible() if force is None else force
        show = (not visible) if force is None else force
        if force is None and visible and not replace:
            show = False
        self.find_bar.set_visible(show)
        self.replace_entry.set_visible(replace or self.replace_entry.get_visible())
        if show:
            (self.replace_entry if replace else self.find_entry).grab_focus()
            self.find_entry.select_region(0, -1) if replace else None

    def _find(self, direction=1):
        tab = self.active
        if not tab:
            return
        needle = self.find_entry.get_text()
        if not needle:
            return
        text = tab.get_text()
        buf = tab.buffer
        start = buf.get_iter_at_mark(buf.get_insert()).get_offset()
        idx = -1
        if direction > 0:
            idx = text.find(needle, start)
            if idx < 0:
                idx = text.find(needle, 0, start)
        else:
            idx = text.rfind(needle, 0, start)
            if idx < 0:
                idx = text.rfind(needle, start)
        if idx >= 0:
            a = buf.get_iter_at_offset(idx)
            b = buf.get_iter_at_offset(idx + len(needle))
            buf.select_range(a, b)
            tab.view.scroll_to_iter(a, 0.15, False, 0.0, 0.0)
        else:
            self.show_toast(f"“{needle}” not found")

    def _replace_one(self):
        tab = self.active
        if not tab:
            return
        needle = self.find_entry.get_text()
        repl = self.replace_entry.get_text()
        bounds = tab.buffer.get_selection_bounds()
        if bounds and tab.buffer.get_text(bounds[0], bounds[1], False) == needle:
            tab.buffer.delete_selection(False, True)
            tab.buffer.insert_at_cursor(repl)
        self._find(1)

    def _replace_all(self):
        tab = self.active
        if not tab:
            return
        needle = self.find_entry.get_text()
        if needle:
            n = tab.get_text().count(needle)
            tab.set_text(tab.get_text().replace(needle, self.replace_entry.get_text()))
            self.show_toast(f"Replaced {n} occurrence(s) ✓")

    # ---------------------------------------------------------------- themes
    def set_theme(self, name):
        self.theme_name = name
        self._refresh_css()
        for n in THEMES:
            btn = getattr(self, f"_dot_{n}", None)
            if btn:
                btn.set_css_classes(["theme-dot"] + (["active"] if n == name else []))
        self._save_config()
        self.show_toast(f"Theme: {THEMES[name]['label']}")

    def _change_font_size(self, delta):
        self.font_size = max(9.0, min(22.0, self.font_size + delta))
        self._refresh_css(); self._save_config()

    def _on_font_changed(self, drop, _):
        idx = drop.get_selected()
        self.font_family = ["Sans", "Serif", "Monospace", "Cursive"][idx]
        self._refresh_css(); self._save_config()

    def _on_wrap_toggled(self, _sw, state):
        self.wrap = bool(state)
        self._apply_wrap(); self._save_config()
        return False

    # ------------------------------------------------------------------ keys
    def _on_key(self, _ctrl, keyval, _code, state):
        mods = state & Gtk.accelerator_get_default_mod_mask()
        ctrl = bool(mods & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(mods & Gdk.ModifierType.SHIFT_MASK)
        view = self.main_stack.get_visible_child_name()
        key = Gdk.keyval_to_lower(keyval)

        if keyval == Gdk.KEY_Escape:
            if view == "typing":
                self._tt_stop_timer(); self.show_view("editor"); return True
            if self.zen:
                self._toggle_zen(); return True
            if self.find_bar.get_visible():
                self._toggle_find(force=False); return True
            return False
        if view == "typing":
            if keyval == Gdk.KEY_F5:
                self._tt_new_round(); return True
            return False  # let the hidden entry have the keys

        if keyval == Gdk.KEY_F11:
            self._toggle_zen(); return True
        if keyval == Gdk.KEY_F2:
            self.rename_tab(); return True
        if keyval == Gdk.KEY_F5 and view == "typing":
            self._tt_new_round(); return True
        if not ctrl:
            return False
        if shift and key == Gdk.KEY_t:
            self.start_typing_test(); return True
        if key == Gdk.KEY_n:
            self.new_tab(); return True
        if key == Gdk.KEY_o:
            self.open_file(); return True
        if key == Gdk.KEY_s:
            self.save_active(force=shift); return True
        if key == Gdk.KEY_f:
            self.show_view("editor"); self._toggle_find(replace=False); return True
        if key == Gdk.KEY_h:
            self.show_view("editor"); self._toggle_find(replace=True); return True
        if key == Gdk.KEY_b:
            self._toggle_sidebar(); return True
        if key == Gdk.KEY_q:
            self.close(); return True
        if key in (Gdk.KEY_plus, Gdk.KEY_equal):
            self._change_font_size(1); return True
        if key == Gdk.KEY_minus:
            self._change_font_size(-1); return True
        if key == Gdk.KEY_0:
            self.font_size = 12.5; self._refresh_css(); self._save_config(); return True
        if key == Gdk.KEY_semicolon and self.active:
            self.active.buffer.insert_at_cursor(time.strftime("%Y-%m-%d %H:%M"))
            return True
        if key == Gdk.KEY_t and shift:
            self.start_typing_test(); return True
        return False

    # ------------------------------------------------------------------ logo
    def _on_logo_click(self, *_):
        now = time.time()
        if now - self._logo_last > 1.2:
            self._logo_clicks = 0
        self._logo_clicks += 1
        self._logo_last = now
        if self._logo_clicks >= 3:
            self._logo_clicks = 0
            self.start_typing_test()

    # -------------------------------------------------------------- converter
    def _conv_use_current(self):
        self.conv_source_file = None
        self._conv_refresh_source_label()
        self.conv_msg.set_text("Source: current note.")

    def _conv_pick_file(self):
        chooser = self._chooser("Pick a file to convert", Gtk.FileChooserAction.OPEN, "Choose")
        def after(p):
            self.conv_source_file = p
            self._conv_refresh_source_label()
            self.conv_msg.set_text(f"Source: {Path(p).name}")
        self._run_chooser(chooser, after)

    def _conv_refresh_source_label(self):
        if self.conv_source_file:
            self.conv_src_label.set_text("📁 " + Path(self.conv_source_file).name)
            ext = Path(self.conv_source_file).suffix.lower()
        elif self.active:
            self.conv_src_label.set_text("📝 " + self.active.display_name())
            ext = Path(self.active.path).suffix.lower() if self.active.path else ".txt"
        else:
            self.conv_src_label.set_text("No note open")
            ext = ".txt"
        self.conv_img_box.set_visible(ext in conv.IMAGE_EXTS)
        self.conv_text_opts.set_visible(ext not in conv.IMAGE_EXTS)

    def _conv_convert(self):
        try:
            self._conv_convert_inner()
        except Exception as e:
            self.conv_msg.set_text(f"⚠️ {e}")
            self.show_toast("Conversion failed — see message")

    def _conv_convert_inner(self):
        self.conv_payload = None
        self.conv_preview_box.set_visible(False)
        self.conv_picture.set_visible(False)

        if self.conv_source_file:
            src_path = Path(self.conv_source_file)
            src_ext = src_path.suffix.lower()
            data = src_path.read_bytes()
            src_text = None
            if src_ext in conv.TEXT_EXTS or src_ext in (".md", ".markdown"):
                src_text = data.decode("utf-8", "replace")
        elif self.active:
            src_ext = Path(self.active.path).suffix.lower() if self.active.path else ".txt"
            src_text = self.active.get_text()
            data = src_text.encode()
            src_path = Path(self.active.path) if self.active.path else Path("Untitled.txt")
        else:
            self.conv_msg.set_text("Open a note first, or pick a file.")
            return

        stem = src_path.stem or "output"

        if src_ext in conv.IMAGE_EXTS:
            dst = [".png", ".jpg", ".webp", ".bmp", ".gif"][self.conv_img_fmt.get_selected()]
            mode = ["keep", "grey", "invert", "thumb"][self.conv_img_mode.get_selected()]
            out = conv.convert_image(data, src_ext, dst, mode)
            self.conv_payload = out
            self.conv_suggested = f"{stem}{dst}"
            tex = Gdk.Texture.new_from_bytes(GLib.Bytes.new(out))
            self.conv_picture.set_paintable(tex)
            self.conv_picture.set_visible(True)
            self.conv_preview_box.set_visible(True)
            self.conv_msg.set_text(f"✅ Converted image → {dst} ({len(out)//1024} KB). Hit “Save output…”.")
            return

        if src_ext == ".docx":
            text = conv.docx_to_text(data)
            self.conv_payload = text.encode()
            self.conv_suggested = f"{stem}.txt"
            self._conv_show_text_preview(text)
            self.conv_msg.set_text("✅ DOCX → TXT. Hit “Save output…”.")
            return

        if src_text is None:
            src_text = data.decode("utf-8", "replace")

        dst = [".txt", ".md", ".html", ".pdf", ".docx", ".json"][self.conv_dst.get_selected()]
        plain = conv.convert_text(src_text, src_ext, ".txt", stem) if src_ext in (".html", ".htm", ".md") else src_text

        if dst == ".pdf":
            out = conv.text_to_pdf(plain, stem)
            self.conv_payload = out
            self.conv_suggested = f"{stem}.pdf"
            self.conv_preview_box.set_visible(True)
            self.conv_msg.set_text(f"✅ PDF ready ({len(out)//1024} KB). Hit “Save output…”.")
            return
        if dst == ".docx":
            out = conv.text_to_docx(plain)
            self.conv_payload = out
            self.conv_suggested = f"{stem}.docx"
            self.conv_preview_box.set_visible(True)
            self.conv_msg.set_text("✅ Word document ready. Hit “Save output…”.")
            return
        text = conv.convert_text(src_text, src_ext, dst, stem)
        self.conv_payload = text.encode()
        self.conv_suggested = f"{stem}{dst}"
        self._conv_show_text_preview(text)
        self.conv_msg.set_text(f"✅ Converted to {dst}. Hit “Save output…”, or tweak the preview first.")

    def _conv_show_text_preview(self, text):
        self.conv_preview.get_buffer().set_text(text)
        self.conv_preview_box.set_visible(True)

    def _conv_save(self):
        if self.conv_payload is None:
            # allow saving a tweaked preview
            txt = self.conv_preview.get_buffer().get_text(
                *self.conv_preview.get_buffer().get_bounds(), False)
            if txt.strip():
                self.conv_payload = txt.encode()
                self.conv_suggested = self.conv_suggested or "output.txt"
            else:
                self.show_toast("Convert something first ✨")
                return
        elif self.conv_preview_box.get_visible() and not self.conv_picture.get_visible():
            # if user tweaked the text preview, prefer the tweaked text
            try:
                tweaked = self.conv_preview.get_buffer().get_text(
                    *self.conv_preview.get_buffer().get_bounds(), False)
                if tweaked:
                    self.conv_payload = tweaked.encode()
            except Exception:
                pass
        chooser = self._chooser("Save converted file", Gtk.FileChooserAction.SAVE, "Save",
                                 self.conv_suggested or "output.txt")
        def after(p):
            if not Path(p).suffix and self.conv_suggested:
                p += Path(self.conv_suggested).suffix
            Path(p).write_bytes(self.conv_payload)
            self._add_recent(p)
            self.conv_msg.set_text(f"💾 Saved to {p}")
            self.show_toast(f"Saved {Path(p).name} ✓")
        self._run_chooser(chooser, after)

    def _apply_transform(self, kind):
        tab = self.active
        if not tab:
            self.show_toast("Open a note first")
            return
        buf = tab.buffer
        bounds = buf.get_selection_bounds()
        try:
            if bounds:
                original = buf.get_text(bounds[0], bounds[1], False)
                out = conv.transform(original, kind)
                start_off = bounds[0].get_offset()
                buf.delete(bounds[0], bounds[1])
                buf.insert(buf.get_iter_at_offset(start_off), out)
            else:
                out = conv.transform(tab.get_text(), kind)
                tab.set_text(out)
        except Exception as e:
            self.show_toast(f"⚠️ {e}")
            return
        self.show_view("editor")
        self.show_toast("Transformed ✓  (select text next time to transform only that)")

    # ------------------------------------------------------------ typing test
    def start_typing_test(self):
        self.show_view("typing")
        if not self.tt_words or self.tt_finished:
            self._tt_new_round()
        self.tt_entry.grab_focus()

    def _tt_set_duration(self, secs):
        self.tt_duration = secs
        for s, b in self.tt_dur_buttons.items():
            set_css(b, "active", s == secs)
        self._tt_new_round()

    def _tt_new_round(self):
        self._tt_stop_timer()
        self.tt_reset_state_duration()
        self.tt_words = [random.choice(WORDS) for _ in range(70)]
        self.tt_committed = []
        self.tt_current = ""
        self.tt_started_at = None
        self.tt_remaining = self.tt_duration
        self.tt_finished = False
        self.tt_entry.set_text("")
        self.tt_results.set_visible(False)
        self.tt_clock.set_text(f"{self.tt_duration}s")
        self.tt_live.set_text("")
        self.tt_progress.set_fraction(1.0)
        self._tt_render()
        self.show_view("typing")

    def tt_reset_state_duration(self):
        # keep tt_duration set by pill; tt_reset_state() would reset it to 30
        dur = self.tt_duration
        self.tt_reset_state()
        self.tt_duration = dur

    def _tt_stop_timer(self):
        if self.tt_timer:
            GLib.source_remove(self.tt_timer)
            self.tt_timer = None

    def _tt_on_changed(self, entry):
        if self.tt_finished:
            return
        raw = entry.get_text()
        if self.main_stack.get_visible_child_name() != "typing":
            return
        # space finalises words (possibly several if pasted)
        while " " in raw:
            word, raw = raw.split(" ", 1)
            idx = len(self.tt_committed)
            if idx >= len(self.tt_words):
                break
            self.tt_committed.append((self.tt_words[idx], word))
            if self.tt_started_at is None:
                self.tt_started_at = time.time()
                self._tt_start_timer()
        self.tt_current = raw
        entry.set_text(raw) if entry.get_text() != raw else None
        if self.tt_started_at is None and raw:
            self.tt_started_at = time.time()
            self._tt_start_timer()
        self._tt_render()
        if len(self.tt_committed) >= len(self.tt_words):
            self._tt_finish()

    def _tt_start_timer(self):
        self._tt_stop_timer()
        self.tt_timer = GLib.timeout_add(100, self._tt_tick)

    def _tt_tick(self):
        if self.tt_started_at is None:
            return True
        elapsed = time.time() - self.tt_started_at
        self.tt_remaining = max(0, self.tt_duration - elapsed)
        self.tt_clock.set_text(f"{int(self.tt_remaining + 0.999)}s")
        self.tt_progress.set_fraction(self.tt_remaining / self.tt_duration)
        correct, total = self._tt_stats()
        mins = elapsed / 60.0
        wpm = (correct / 5) / mins if mins > 0 else 0
        acc = (correct / total * 100) if total else 100
        self.tt_live.set_text(f"  {wpm:.0f} WPM · {acc:.0f}% acc")
        if self.tt_remaining <= 0:
            self.tt_timer = None
            self._tt_finish()
            return False
        return True

    def _tt_stats(self):
        correct = total = 0
        for target, typed in self.tt_committed:
            total += len(typed) + 1  # +1 for the space
            for i, ch in enumerate(typed):
                if i < len(target) and ch == target[i]:
                    correct += 1
            if typed == target:
                correct += 1  # the space
        # current partial word
        idx = len(self.tt_committed)
        if idx < len(self.tt_words):
            target = self.tt_words[idx]
            total += len(self.tt_current)
            for i, ch in enumerate(self.tt_current):
                if i < len(target) and ch == target[i]:
                    correct += 1
        return correct, total

    def _tt_render(self):
        t = THEMES[self.theme_name]
        parts = []
        idx = len(self.tt_committed)
        for wi, word in enumerate(self.tt_words):
            if wi < idx:
                typed = self.tt_committed[wi][1]
                word_html = ""
                for ci, ch in enumerate(word):
                    col = t["good"] if ci < len(typed) and typed[ci] == ch else t["bad"]
                    word_html += f'<span foreground="{col}">{esc(ch)}</span>'
                if len(typed) > len(word):
                    for ch in typed[len(word):]:
                        word_html += f'<span foreground="{t["bad"]}">{esc(ch)}</span>'
                parts.append(word_html)
            elif wi == idx:
                word_html = ""
                for ci, ch in enumerate(word):
                    if ci < len(self.tt_current):
                        col = t["good"] if self.tt_current[ci] == ch else t["bad"]
                        word_html += f'<span foreground="{col}">{esc(ch)}</span>'
                    elif ci == len(self.tt_current):
                        word_html += (f'<span background="{t["accent"]}" foreground="white" '
                                      f'underline="single">{esc(ch)}</span>')
                    else:
                        word_html += f'<span alpha="55%">{esc(ch)}</span>'
                if len(self.tt_current) > len(word):
                    for ch in self.tt_current[len(word):]:
                        word_html += f'<span foreground="{t["bad"]}">{esc(ch)}</span>'
                parts.append(word_html)
            else:
                parts.append(f'<span alpha="55%">{esc(word)}</span>')
        self.tt_label.set_markup(" ".join(parts))

    def _tt_finish(self):
        if self.tt_finished:
            return
        self.tt_finished = True
        self._tt_stop_timer()
        correct, total = self._tt_stats()
        # committed words only count for final if timer ended mid-word: include current as typed above
        elapsed = self.tt_duration if self.tt_started_at else 1
        if len(self.tt_committed) >= len(self.tt_words) and self.tt_started_at:
            elapsed = max(1.0, time.time() - self.tt_started_at)
        mins = elapsed / 60.0
        wpm = (correct / 5) / mins if mins else 0
        acc = (correct / total * 100) if total else 100
        if wpm < 10:
            rank = "Sleepy Turtle 🐢"
        elif wpm < 25:
            rank = "Cozy Typist ☕"
        elif wpm < 40:
            rank = "Smooth Operator 🌊"
        elif wpm < 60:
            rank = "Keyboard Wizard 🪄"
        elif wpm < 80:
            rank = "Lightning Fingers ⚡"
        else:
            rank = "Unreal Speedster 🚀"
        key = str(self.tt_duration)
        is_pb = wpm > float(self.pb.get(key, 0))
        if is_pb and wpm > 0:
            self.pb[key] = round(wpm, 1)
            self._save_config()
        self.tt_result_title.set_text(
            f"{wpm:.0f} WPM · {acc:.0f}% accuracy" + ("  🏆 NEW PB!" if is_pb and wpm > 0 else ""))
        pb_line = f"Personal best ({self.tt_duration}s): {self.pb.get(key, 0)} WPM"
        self.tt_result_detail.set_markup(
            f"Rank: <b>{esc(rank)}</b> &nbsp;·&nbsp; {esc(pb_line)} &nbsp;·&nbsp; "
            f"{correct} correct chars")
        self.tt_results.set_visible(True)
        self.tt_clock.set_text("⏱ done")
        self._tt_render()


class LinoteApp(Gtk.Application):
    def do_activate(self):
        win = self.get_active_window()
        if win is None:
            win = LinoteWindow(self)
        win.present()


def main():
    app = LinoteApp(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    app.run(None)


if __name__ == "__main__":
    main()
