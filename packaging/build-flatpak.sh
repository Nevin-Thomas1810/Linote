#!/usr/bin/env bash
# Build Linote.flatpak — one downloadable file containing everything
# (Python, GTK 4, PyGObject from the GNOME runtime + bundled Pillow).
# Users install it with:  flatpak install --user ./Linote.flatpak
# then launch "Linote" from their app grid / Activities. No pip, ever.
set -euo pipefail
cd "$(dirname "$0")/.."

MANIFEST=io.github.Linote.Linote.yml
OUT=Linote.flatpak

if command -v flatpak-builder >/dev/null 2>&1; then
  rm -rf build-dir repo
  flatpak-builder --user --install-deps-from=flathub --force-clean --disable-rofiles-fuse \
    --repo=repo build-dir "$MANIFEST"
else
  # Flathub's Builder app (what works without sudo/apt).
  rm -rf build-dir repo
  flatpak run --user --filesystem=host --share=network \
    --talk-name=org.freedesktop.Flatpak org.flatpak.Builder \
    --user --install-deps-from=flathub --force-clean --disable-rofiles-fuse \
    --repo=repo build-dir "$MANIFEST"
fi

flatpak build-bundle repo "$OUT" io.github.Linote.Linote
echo "Built $OUT ($(du -h "$OUT" | cut -f1))"
echo "Install: flatpak install --user ./$OUT   then launch Linote from Activities"
