from __future__ import annotations

import math
import sys

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

TRAY_ICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><radialGradient id="g"><stop offset="0" stop-color="#fff"/>
<stop offset=".18" stop-color="#ffb3b3"/><stop offset=".48" stop-color="#f44336"/>
<stop offset="1" stop-color="#8b0000" stop-opacity=".25"/></radialGradient></defs>
<circle cx="32" cy="32" r="27" fill="url(#g)"/><circle cx="32" cy="32" r="8" fill="#fff"/>
</svg>"""

# macOS menu bar icons must be monochrome template images: only the alpha
# channel matters and the system tints them for light/dark menu bars.
TEMPLATE_ICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<circle cx="32" cy="32" r="24" fill="none" stroke="#000" stroke-width="6"/>
<circle cx="32" cy="32" r="9" fill="#000"/>
</svg>"""


def tray_icon(template: bool | None = None) -> QIcon:
    if template is None:
        template = sys.platform == "darwin"
    renderer = QSvgRenderer(QByteArray(TEMPLATE_ICON_SVG if template else TRAY_ICON_SVG))
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill("transparent")
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        icon.addPixmap(pixmap)
    icon.setIsMask(template)
    return icon


def _squircle(rect: QRectF, exponent: float = 5.0) -> QPainterPath:
    """Apple-style superellipse used by macOS application icons."""
    path = QPainterPath()
    cx, cy = rect.center().x(), rect.center().y()
    half_w, half_h = rect.width() / 2, rect.height() / 2
    steps = 720
    for index in range(steps):
        angle = 2 * math.pi * index / steps
        cos, sin = math.cos(angle), math.sin(angle)
        x = math.copysign(abs(cos) ** (2 / exponent), cos)
        y = math.copysign(abs(sin) ** (2 / exponent), sin)
        point = QPointF(cx + x * half_w, cy + y * half_h)
        if index == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


def macos_app_icon_image(size: int = 1024) -> QImage:
    """App icon on its own macOS-template squircle.

    macOS adds a gray backing plate to icons without their own squircle and
    shows full-bleed icons larger than system apps. The squircle therefore
    occupies 824 of 1024 px, leaving room for the shadow like Finder or Maps.
    """
    canvas = 1024
    plate = 824
    margin = (canvas - plate) / 2
    image = QImage(canvas, canvas, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    rect = QRectF(margin, margin, plate, plate)
    shape = _squircle(rect)
    # Soft drop shadow: stacked translucent layers, widest first.
    painter.setPen(Qt.PenStyle.NoPen)
    for spread in range(24, 0, -1):
        painter.setBrush(QColor(0, 0, 0, 2))
        painter.drawPath(_squircle(rect.adjusted(-spread, -spread + 10, spread, spread + 10)))
    gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    gradient.setColorAt(0, QColor(250, 252, 254))
    gradient.setColorAt(1, QColor(214, 224, 234))
    painter.setBrush(gradient)
    painter.drawPath(shape)
    glyph = plate * 0.74
    renderer = QSvgRenderer(QByteArray(TRAY_ICON_SVG))
    # The artwork's circle spans 54 of the SVG's 64 units; scale it to the glyph size.
    full = glyph * 64 / 54
    renderer.render(
        painter,
        QRectF((canvas - full) / 2, (canvas - full) / 2 + 6, full, full),
    )
    painter.end()
    if size != canvas:
        return image.scaled(
            size,
            size,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    return image


def app_icon() -> QIcon:
    """Icon for the Dock/window: identical to the bundle icon on macOS."""
    if sys.platform == "darwin":
        return QIcon(QPixmap.fromImage(macos_app_icon_image(1024)))
    return tray_icon(template=False)


def language_icon(mode: str) -> QIcon:
    pixmap = QPixmap(32, 32)
    pixmap.fill("transparent")
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#202124"), 2))
    if mode == "system":
        painter.drawEllipse(3, 3, 26, 26)
        painter.drawEllipse(10, 3, 12, 26)
        painter.drawLine(4, 16, 28, 16)
        painter.drawLine(7, 9, 25, 9)
        painter.drawLine(7, 23, 25, 23)
    else:
        font = QFont("Arial", 19 if mode == "zh" else 15)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), 0x84, "中" if mode == "zh" else "En")
    painter.end()
    return QIcon(pixmap)
