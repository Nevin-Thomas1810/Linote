# ✎ Linote

A calm, translucent, minimal notepad for Linux — inspired by the modern
Windows Notepad app, but native GTK4 and a lot less boring than most
Linux text editors.

## Install (recommended) — Flatpak, one download

Download **`Linote.flatpak`** from the
[latest GitHub release](https://github.com/Nevin-Thomas1810/Linote/releases/latest),
then:

```bash
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user ./Linote.flatpak
```

That's it — the bundle carries Python, GTK 4, PyGObject **and Pillow**, so there is
no `pip install` and no system package hunting. (The first install also downloads
the GNOME 49 runtime from Flathub; later updates are just a new bundle.)
Linote then appears in your app grid / **Activities** like any other app.

To remove it: `flatpak uninstall --user io.github.Linote.Linote`.

## Run it (from source)

```bash
cd ~/Documents/Linote
./run.sh          # or: python3 main.py
```

Only for running from source: you need Python 3 + GTK 4 (`python3-gi`,
`gir1.2-gtk-4.0` — already installed on most GNOME-family distros) and,
for image conversion, Pillow (`pip install Pillow` or `sudo apt install python3-pil`).

## Features

- **Frosted translucent window** — rounded corners, soft gradient, themes:
  🌙 Midnight (dark, default) · 🌸 Sakura · 🍵 Matcha · 🤍 Porcelain
- **Tabs** like Windows 11 Notepad, with unsaved-dot indicators
- **Sidebar**: New / Open / Save / Save As / Rename (also `F2` or double-click a tab), Recent files, Find & Replace,
  appearance (theme dots, font size/family, word wrap), Zen focus mode
- **Session restore** — tabs and unsaved drafts come back next launch
- **Find & Replace** (`Ctrl+F` / `Ctrl+H`), insert timestamp (`Ctrl+;`)

### 🪄 Sidebar converter (`converter.py`, no deps for text/docs)

| From | To |
|---|---|
| `.txt` / `.md` / `.html` | each other, `.json` (pretty), `.pdf`, `.docx` |
| `.html` | plain text |
| `.docx` | `.txt` |
| `.png` / `.jpg` / `.webp` / `.bmp` / `.gif` | each other (+ grey / invert / thumbnail, needs Pillow) |

Plus one-click text tools on the current note (or just the selection):
case tools (UPPER/lower/Title/Sentence/camelCase/snake_case), sort lines,
dedupe, reverse, trim, line numbers, JSON pretty/minify, Base64.

### ⌨ Typing test (the easter egg)

Hidden in the sidebar's keyboard button — also `Ctrl+Shift+T`, or
triple-click the **Linote** logo in the sidebar.

15/30/60-second rounds, live WPM + accuracy, colour-coded letters,
personal best per duration, and ranks from *Sleepy Turtle 🐢* to
*Unreal Speedster 🚀*. Press `F5` to restart, `Esc` to bail out.

## Shortcuts

| Key | Action |
|---|---|
| `Ctrl+N` / `Ctrl+O` / `Ctrl+S` / `Ctrl+Shift+S` | New / Open / Save / Save As |
| `Ctrl+F` / `Ctrl+H` | Find / Find & replace |
| `Ctrl+B` | Toggle sidebar |
| `Ctrl+Shift+T` | Typing test |
| `Ctrl+;` | Insert date & time |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | Font bigger / smaller / reset |
| `F11` / `Esc` | Zen focus / exit |
| `F2` / double-click tab | Rename the current file |
| `Ctrl+Q` | Quit (session is saved) |

## Files

- `main.py` — the whole app (GTK4 UI, tabs, themes, typing test)
- `converter.py` — conversion + text-tool engine (pure Python; Markdown↔HTML,
  a tiny PDF writer, minimal DOCX reader/writer, Pillow for images)
- `linote.desktop` — desktop entry (copy to `~/.local/share/applications/`
  and it shows up in your app grid)
- `run.sh` — launcher

Config/session live in `~/.config/linote/` (`config.json`, `session.json`).

## Notes on translucency

GNOME/Wayland composites windows without a blur-behind pass, so Linote uses
semi-transparent frosted panels over your wallpaper (the "glass" reads the
same). On compositors that support transparency this looks exactly as
intended; the editor stays readable everywhere.
