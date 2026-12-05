#!/usr/bin/env bash
# ساخت بستهٔ .deb  —  استفاده:  packaging/build_deb.sh [نسخه]
# خروجی: dist/steganography_<نسخه>_all.deb
set -euo pipefail

VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"                      # برچسب v1.2.3 → 1.2.3
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PKG="steganography"
STAGE="$(mktemp -d)"
chmod 755 "$STAGE"
trap 'rm -rf "$STAGE"' EXIT

install -d "$STAGE/DEBIAN" \
           "$STAGE/usr/lib/$PKG/assets" \
           "$STAGE/usr/bin" \
           "$STAGE/usr/share/applications" \
           "$STAGE/usr/share/icons/hicolor/256x256/apps"

# برنامه
install -m 644 "$ROOT/gui.py" "$ROOT/stego.py" "$STAGE/usr/lib/$PKG/"
install -m 644 "$ROOT/assets/logo.png" "$ROOT/assets/logo.svg" "$STAGE/usr/lib/$PKG/assets/"

# آیکون ۲۵۶ پیکسلی برای منوی برنامه‌ها
python3 - "$ROOT/assets/logo.png" "$STAGE/usr/share/icons/hicolor/256x256/apps/$PKG.png" <<'PY'
import sys
from PIL import Image
Image.open(sys.argv[1]).convert("RGBA").resize((256, 256), Image.LANCZOS).save(sys.argv[2])
PY

# دستورهای اجرا
cat > "$STAGE/usr/bin/$PKG" <<'SH'
#!/bin/sh
exec python3 /usr/lib/steganography/gui.py "$@"
SH
cat > "$STAGE/usr/bin/$PKG-cli" <<'SH'
#!/bin/sh
exec python3 /usr/lib/steganography/stego.py "$@"
SH
chmod 755 "$STAGE/usr/bin/$PKG" "$STAGE/usr/bin/$PKG-cli"

# ورودی منوی برنامه‌ها
cat > "$STAGE/usr/share/applications/$PKG.desktop" <<EOT
[Desktop Entry]
Type=Application
Name=Steganography
Comment=Hide text or files inside an image
Exec=$PKG
Icon=$PKG
Terminal=false
Categories=Utility;Graphics;Security;
EOT

SIZE_KB="$(du -sk "$STAGE/usr" | cut -f1)"
cat > "$STAGE/DEBIAN/control" <<EOT
Package: $PKG
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-tk, python3-pil, python3-pil.imagetk
Installed-Size: $SIZE_KB
Maintainer: delayshah <noreply@example.com>
Description: Hide text or files inside images (LSB steganography)
 Hides text or any file inside a PNG image using least-significant-bit
 embedding, with optional password encryption. Includes a graphical
 interface (steganography) and a command-line tool (steganography-cli).
EOT

mkdir -p "$ROOT/dist"
OUT="$ROOT/dist/${PKG}_${VERSION}_all.deb"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT" >/dev/null
echo "$OUT"
