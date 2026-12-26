from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QTextEdit, QVBoxLayout

class ChatInput(QTextEdit):
    submit = Signal()

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (
            event.modifiers() & Qt.ShiftModifier
        ):
            event.accept()
            self.submit.emit()
            return
        super().keyPressEvent(event)

class MessageCard(QFrame):
    
    def __init__(
        self,
        role: str,
        text: str,
        *,
        is_user: bool,
        max_width: int = 560,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("userBubble" if is_user else "aiBubble")
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)

        role_label = QLabel(role)
        role_label.setObjectName("roleLabel")
        if is_user:
            role_label.setAlignment(Qt.AlignRight)

        body_label = QLabel(text)
        body_label.setObjectName("messageText")
        body_label.setWordWrap(True)
        body_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        body_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

        layout.addWidget(role_label)
        layout.addWidget(body_label)

        self.ensurePolished()
        body_label.ensurePolished()
        role_label.ensurePolished()

        horizontal_padding = 32
        safety_margin = 20
        desired_inner_width = max(
            self._measure_text_width(body_label, text),
            self._measure_text_width(role_label, role),
        )
        desired_card_width = desired_inner_width + horizontal_padding + safety_margin

        final_width = min(max_width, max(120, desired_card_width))
        self.setMaximumWidth(final_width)

        if desired_card_width <= max_width:
            body_label.setMinimumWidth(desired_inner_width)

    @staticmethod
    def _measure_text_width(label: QLabel, text: str) -> int:
        metrics = QFontMetrics(label.font())
        lines = text.splitlines() or [""]
        return max(metrics.horizontalAdvance(line) for line in lines)