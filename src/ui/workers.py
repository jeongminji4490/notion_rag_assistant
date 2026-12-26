from PySide6.QtCore import QThread, Signal

from generation.rag_chain import generate_answer

class RagWorker(QThread):

    finished = Signal(str)
    error = Signal(str)

    def __init__(self, query: str, parent=None) -> None:
        super().__init__(parent)
        self.query = query

    def run(self) -> None:
        try:
            answer = generate_answer(self.query)
            self.finished.emit(str(answer))
        except Exception as exc:  # noqa: BLE001
            self.error.emit(str(exc))