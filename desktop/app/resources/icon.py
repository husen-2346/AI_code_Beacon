"""Programmatic icon generation for the AI Agent Beacon tray and windows."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap


def create_beacon_icon(connected: bool = False) -> QIcon:
    """Create a 64x64 beacon icon reflecting connection status."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Dark rounded background
    painter.setBrush(QColor("#18181B"))
    painter.setPen(QPen(QColor("#3F3F46"), 2))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)

    # Beacon ring & center dot
    accent = QColor("#22C55E") if connected else QColor("#F59E0B")
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(accent, 4))
    painter.drawEllipse(16, 16, 32, 32)

    painter.setBrush(accent)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(25, 25, 14, 14)

    painter.end()
    return QIcon(pixmap)
