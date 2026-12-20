"""Иконка приложения → bestiptv/assets/icon.{svg,png,ico} (окна, exe, ярлыки, установщик) и картинки
мастера установки packaging/wizard.bmp, header.bmp.

С версии 1.6.13 иконка — готовые файлы из packaging/icon_source (белая, play и плашка LIVE):
best_iptv.ico (16–256 px, мелкие размеры нарисованы отдельно), best_iptv_icon_256.png / _512.png,
best_iptv_icon.svg. Они копируются в assets, картинки установщика делаются из PNG 512.
Если папки icon_source нет — иконка рисуется, как раньше (svg() умеет варианты 1–6 из макета).

Запуск (нужны PySide6 и Pillow): python packaging/make_icons.py"""
from __future__ import annotations

import io
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "bestiptv" / "assets"
STANDARD = 4                       # тёмный фон, play и точка эфира

RED, NAVY, WHITE = "#FF3B5C", "#1E2A4A", "#FFFFFF"
LIGHT_BG, DARK_BG = "#E4E6EA", "#3A3F47"
ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]


def live_text_path() -> str:
    """Надпись LIVE кривыми (Inter SemiBold 12 px, разрядка 1 px, по центру x=75, базовая линия y=92)."""
    from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QPainterPath
    fid = QFontDatabase.addApplicationFontFromData((ASSETS / "fonts" / "Inter-SemiBold.ttf").read_bytes())
    fam = QFontDatabase.applicationFontFamilies(fid)[0]
    f = QFont(fam)
    f.setPixelSize(12)
    f.setWeight(QFont.DemiBold)
    fm = QFontMetricsF(f)
    text, spacing = "LIVE", 1.0
    width = sum(fm.horizontalAdvance(ch) for ch in text) + spacing * (len(text) - 1)
    x = 75 - width / 2
    path = QPainterPath()
    for ch in text:
        path.addText(x, 92 - 0.5, f, ch)
        x += fm.horizontalAdvance(ch) + spacing
    d, i = [], 0
    n = path.elementCount()
    while i < n:
        e = path.elementAt(i)
        if e.isMoveTo():
            d.append(f"M{e.x:.2f} {e.y:.2f}")
            i += 1
        elif e.isLineTo():
            d.append(f"L{e.x:.2f} {e.y:.2f}")
            i += 1
        else:  # CurveTo + 2 CurveToData
            c1, c2 = path.elementAt(i + 1), path.elementAt(i + 2)
            d.append(f"C{e.x:.2f} {e.y:.2f} {c1.x:.2f} {c1.y:.2f} {c2.x:.2f} {c2.y:.2f}")
            i += 3
    return " ".join(d) + " Z"


def svg(variant: int, live: str) -> str:
    dark = variant >= 4
    kind = (variant - 1) % 3          # 0 — точка эфира, 1 — плашка LIVE, 2 — волны вещания
    bg = DARK_BG if dark else LIGHT_BG
    ink = WHITE if dark else NAVY     # правая скобка, точки, второстепенные элементы
    parts = [f'<rect width="150" height="150" rx="34" fill="{bg}"/>',
             f'<path d="M68 30 L38 30 Q24 30 24 44 L24 92 Q24 106 38 106 L68 106" fill="none" stroke="{RED}" '
             'stroke-width="9" stroke-linecap="round"/>',
             f'<path d="M82 30 L112 30 Q126 30 126 44 L126 92 Q126 106 112 106 L82 106" fill="none" stroke="{ink}" '
             'stroke-width="9" stroke-linecap="round"/>']
    if kind == 0:
        play = WHITE if dark else RED
        parts += [f'<polygon points="64,52 92,68 64,84" fill="{play}" stroke="{play}" stroke-width="7" '
                  'stroke-linejoin="round"/>',
                  f'<circle cx="108" cy="46" r="6" fill="{RED}"/>']
    elif kind == 1:
        parts += [f'<polygon points="67,46 89,59 67,72" fill="{ink}" stroke="{ink}" stroke-width="6" '
                  'stroke-linejoin="round"/>',
                  f'<rect x="53" y="79" width="44" height="17" rx="8.5" fill="{RED}"/>',
                  f'<path d="{live}" fill="#FFFFFF"/>']
    else:
        parts += [f'<polygon points="69,58 85,68 69,78" fill="{RED}" stroke="{RED}" stroke-width="6" '
                  'stroke-linejoin="round"/>',
                  f'<g fill="none" stroke="{ink}" stroke-width="5" stroke-linecap="round">'
                  '<path d="M93 56 A17 17 0 0 1 93 80"/><path d="M101 49 A27 27 0 0 1 101 87"/>'
                  '<path d="M57 56 A17 17 0 0 0 57 80"/><path d="M49 49 A27 27 0 0 0 49 87"/></g>']
    parts += [f'<circle cx="{x}" cy="125" r="4" fill="{ink}"/>' for x in (63, 75, 87)]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="150" height="150" viewBox="0 0 150 150">'
            + "".join(parts) + "</svg>\n")


def render(svg_text: str, size: int):
    from PySide6.QtCore import QByteArray, QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PIL import Image
    r = QSvgRenderer(QByteArray(svg_text.encode()))
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    r.render(p, QRectF(0, 0, size, size))
    p.end()
    buf = io.BytesIO()
    from PySide6.QtCore import QBuffer, QIODevice
    qb = QBuffer()
    qb.open(QIODevice.WriteOnly)
    img.save(qb, "PNG")
    buf.write(bytes(qb.data()))
    buf.seek(0)
    return Image.open(buf).convert("RGBA")


def save_ico(svg_text: str, path: Path):
    """ICO с отрисовкой каждого размера отдельно (мелкие размеры чётче, чем при уменьшении)."""
    imgs = [render(svg_text, s) for s in ICO_SIZES]
    imgs[-1].save(path, format="ICO", sizes=[(s, s) for s in ICO_SIZES], append_images=imgs[:-1])


def installer_bitmaps(icon_svg: str):
    from PIL import Image
    bg = (11, 15, 23)
    wiz = Image.new("RGB", (164, 314), bg)
    ic = render(icon_svg, 116)
    wiz.paste(ic, ((164 - 116) // 2, 82), ic)
    wiz.save(ROOT / "packaging" / "wizard.bmp")
    head = Image.new("RGB", (150, 57), (255, 255, 255))
    ic = render(icon_svg, 46)
    head.paste(ic, (150 - 46 - 6, 5), ic)
    head.save(ROOT / "packaging" / "header.bmp")


def from_source() -> bool:
    """Готовая иконка из packaging/icon_source: скопировать в assets и сделать картинки установщика."""
    import shutil
    from PIL import Image
    src = ROOT / "packaging" / "icon_source"
    if not (src / "best_iptv.ico").is_file():
        return False
    shutil.copyfile(src / "best_iptv.ico", ASSETS / "icon.ico")
    shutil.copyfile(src / "best_iptv_icon_256.png", ASSETS / "icon.png")
    shutil.copyfile(src / "best_iptv_icon.svg", ASSETS / "icon.svg")
    big = Image.open(src / "best_iptv_icon_512.png").convert("RGBA")
    wiz = Image.new("RGB", (164, 314), (11, 15, 23))
    ic = big.resize((116, 116), Image.LANCZOS)
    wiz.paste(ic, ((164 - 116) // 2, 82), ic)
    wiz.save(ROOT / "packaging" / "wizard.bmp")
    head = Image.new("RGB", (150, 57), (255, 255, 255))
    ic = big.resize((46, 46), Image.LANCZOS)
    head.paste(ic, (150 - 46 - 6, 5), ic)
    head.save(ROOT / "packaging" / "header.bmp")
    print("ok (icon_source): icon.svg, icon.png, icon.ico, wizard.bmp, header.bmp")
    return True


def main():
    if from_source():
        return
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841 — шрифты и SVG требуют приложения
    s = svg(STANDARD, live_text_path())
    (ASSETS / "icon.svg").write_text(s, "utf-8")
    render(s, 256).save(ASSETS / "icon.png")
    save_ico(s, ASSETS / "icon.ico")
    installer_bitmaps(s)
    print("ok: icon.svg, icon.png, icon.ico, wizard.bmp, header.bmp")


if __name__ == "__main__":
    main()
