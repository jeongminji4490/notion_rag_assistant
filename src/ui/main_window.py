from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.widgets import ChatInput, MessageCard
from ui.workers import RagWorker

MAX_BUBBLE_WIDTH = 560

class NotionRAGWindow(QMainWindow):

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Notion AI Assistant")
        self.resize(780, 680)
        self.setMinimumSize(560, 480)

        self._worker: RagWorker | None = None
        self._init_ui()

        self._add_message(
            "Assistant",
            "안녕하세요! Notion 페이지에 기록된 내용에 대해 무엇이든 물어보세요.",
            is_user=False,
        )

    def _init_ui(self) -> None:
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_header())
        root_layout.addWidget(self._build_chat_area(), 1)
        root_layout.addWidget(self._build_input_area())

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")

        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 16, 24, 16)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        title = QLabel("Notion AI Assistant")
        title.setObjectName("title")

        subtitle = QLabel("Notion에 저장된 문서에서 관련 내용을 찾아 답변해 드립니다.")
        subtitle.setObjectName("subtitle")

        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        layout.addLayout(title_col)
        layout.addStretch()
        return header

    def _build_chat_area(self) -> QScrollArea:
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.chat_container = QWidget()
        self.chat_container.setObjectName("chatContainer")

        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(24, 20, 24, 20)
        self.chat_layout.setSpacing(12)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        return self.scroll_area

    def _build_input_area(self) -> QFrame:
        container = QFrame()
        container.setObjectName("inputContainer")

        outer_layout = QVBoxLayout(container)
        outer_layout.setContentsMargins(24, 12, 24, 18)
        outer_layout.setSpacing(8)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        outer_layout.addWidget(self.status_label)

        input_box = QFrame()
        input_box.setObjectName("inputBox")

        box_layout = QHBoxLayout(input_box)
        box_layout.setContentsMargins(12, 8, 8, 8)
        box_layout.setSpacing(8)

        self.input_field = ChatInput()
        self.input_field.setObjectName("queryInput")
        self.input_field.setPlaceholderText(
            "질문을 입력하세요... (Enter 전송, Shift+Enter 줄바꿈)"
        )
        self.input_field.setFixedHeight(56)
        self.input_field.submit.connect(self._on_send)

        self.send_btn = QPushButton("전송")
        self.send_btn.setObjectName("sendBtn")
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.clicked.connect(self._on_send)

        box_layout.addWidget(self.input_field, 1)
        box_layout.addWidget(self.send_btn, 0, Qt.AlignBottom)

        outer_layout.addWidget(input_box)
        return container

    def _calc_bubble_max_width(self) -> int:
        viewport_width = self.scroll_area.viewport().width() or self.width()
        available = max(240, viewport_width - 48)  # chat_layout 좌우 여백(24 * 2)
        return min(MAX_BUBBLE_WIDTH, available)

    def _add_message(self, role: str, text: str, *, is_user: bool) -> None:
        row = QWidget(self.chat_container)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(0)

        card = MessageCard(
            role,
            text,
            is_user=is_user,
            max_width=self._calc_bubble_max_width(),
            parent=row,
        )

        if is_user:
            row_layout.addStretch(1)
            row_layout.addWidget(card, 0)
        else:
            row_layout.addWidget(card, 0)
            row_layout.addStretch(1)

        self.chat_layout.insertWidget(self.chat_layout.count() - 1, row)
        self._scroll_to_bottom()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        max_width = self._calc_bubble_max_width()

        for i in range(self.chat_layout.count() - 1):
            item = self.chat_layout.itemAt(i)
            row = item.widget() if item else None
            if not row:
                continue
            for card in row.findChildren(MessageCard):
                card.setMaximumWidth(max_width)

    def _scroll_to_bottom(self) -> None:
        QApplication.processEvents()
        scroll_bar = self.scroll_area.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.maximum())

    def _set_loading(self, loading: bool) -> None:
        self.send_btn.setDisabled(loading)
        self.input_field.setDisabled(loading)
        if loading:
            self.status_label.setText("답변을 생성하는 중...")
        else:
            self.status_label.setText("")
            self.input_field.setFocus()

    def _on_send(self) -> None:
        query = self.input_field.toPlainText().strip()
        if not query or (self._worker is not None and self._worker.isRunning()):
            return

        self.input_field.clear()
        self._add_message("You", query, is_user=True)
        self._set_loading(True)

        worker = RagWorker(query, parent=self)
        worker.finished.connect(self._on_answer_ready)
        worker.error.connect(self._on_error)
        worker.finished.connect(worker.deleteLater)
        worker.error.connect(worker.deleteLater)
        worker.finished.connect(self._clear_worker_ref)
        worker.error.connect(self._clear_worker_ref)

        self._worker = worker
        worker.start()

    def _clear_worker_ref(self) -> None:
        self._worker = None

    def _on_answer_ready(self, answer: str) -> None:
        self._set_loading(False)
        self._add_message("Assistant", answer, is_user=False)

    def _on_error(self, error_message: str) -> None:
        self._set_loading(False)
        self._add_message("System Error", f"오류 발생: {error_message}", is_user=False)

    def closeEvent(self, event) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.wait(2000)
        super().closeEvent(event)