# pdf_fonts.py
"""Registers real TTF fonts with reportlab so xhtml2pdf can actually use them.

xhtml2pdf's own @font-face CSS loader is broken on Windows: it writes the font
to a NamedTemporaryFile and then reportlab tries to reopen that file by name
while xhtml2pdf's own handle still has it locked, so it silently fails (or
raises) and rendering falls back to core PDF fonts (Helvetica/Times) without
any obvious error. Fonts are registered here directly with reportlab instead
(a plain open(), no tempfile round-trip) and injected into xhtml2pdf's default
font-name table so CSS `font-family: SegoeUI` / `font-family: GeorgiaBold`
resolve correctly.
"""

import os
from reportlab.pdfbase.pdfmetrics import registerFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from xhtml2pdf import default as _x2p_default

_FONTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts"
)

_registered = False


def register_fonts():
    """Idempotent — safe to call on every PDF generation."""
    global _registered
    if _registered:
        return

    def _reg(face_name, filename):
        registerFont(TTFont(face_name, os.path.join(_FONTS_DIR, filename)))

    # Segoe UI — body sans, all three weights we actually use
    _reg("segoeui_00", "segoeui.ttf")
    _reg("segoeui_10", "segoeuib.ttf")
    _reg("segoeui_01", "segoeuii.ttf")
    _reg("segoeui_11", "segoeuib.ttf")  # no bold-italic face on hand; fall back to bold
    addMapping("segoeui", 0, 0, "segoeui_00")
    addMapping("segoeui", 1, 0, "segoeui_10")
    addMapping("segoeui", 0, 1, "segoeui_01")
    addMapping("segoeui", 1, 1, "segoeui_11")

    # Georgia — only ever used bold, for headers/name
    _reg("georgiabold_00", "georgiab.ttf")
    for bold in (0, 1):
        for italic in (0, 1):
            addMapping("georgiabold", bold, italic, "georgiabold_00")

    _x2p_default.DEFAULT_FONT["segoeui"] = "segoeui"
    _x2p_default.DEFAULT_FONT["georgiabold"] = "georgiabold"

    _registered = True
