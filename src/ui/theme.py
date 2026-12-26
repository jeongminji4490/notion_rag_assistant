from pathlib import Path
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

STYLES_DIR = Path(__file__).resolve().parent / "styles"

def load_notion_theme(app: QApplication) -> None:
    qss_path = STYLES_DIR / "notion_light.qss"
    qss = qss_path.read_text(encoding="utf-8")

    font = QFont()
    font.setPointSize(13)
    app.setFont(font)
    app.setStyleSheet(qss)