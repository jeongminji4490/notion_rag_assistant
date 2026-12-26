import argparse
import sys
from pathlib import Path

from rich.console import Console

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from generation.rag_chain import generate_answer

console = Console()

def run_cli() -> None:
    console.print("[bold cyan]Notion AI Assistant[/bold cyan]")
    console.print("종료하려면 'exit' 또는 'quit'을 입력하세요.")

    while True:
        query = console.input("\n[bold green]질문을 입력하세요:[/bold green] ").strip()

        if query.lower() in ["exit", "quit"]:
            console.print("[yellow]프로그램을 종료합니다.[/yellow]")
            break

        if not query:
            continue

        try:
            with console.status(
                "[bold cyan]답변 생성 중...[/bold cyan]",
                spinner="dots",
            ):
                answer = generate_answer(query)

            console.print("\n[bold cyan]--- AI 답변 ---[/bold cyan]")
            console.print(answer)

        except Exception as e:
            console.print(f"[bold red]오류 발생: {e}[/bold red]")

def run_gui() -> int:
    try:
        from PySide6.QtWidgets import QApplication
        from ui.main_window import NotionRAGWindow
        from ui.theme import load_notion_theme
    except ImportError as e:
        console.print(
            f"[bold red]GUI 실행에 필요한 모듈을 불러올 수 없습니다: {e}[/bold red]"
        )
        console.print("`pip install PySide6` 및 `src/ui/` 구성을 확인하세요.")
        return 1

    app = QApplication(sys.argv)
    load_notion_theme(app)

    window = NotionRAGWindow()
    window = NotionRAGWindow()
    window.show()
    return app.exec()

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Notion AI Assistant (GUI / CLI)")
    parser.add_argument(
        "--cli",
        action="store_true",
        help="터미널 기반 CLI 모드로 실행합니다.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.cli:
        run_cli()
        return 0
    return run_gui()

if __name__ == "__main__":
    sys.exit(main())

# from ingestion.document_loader import load_documents
# from ingestion.text_splitter import split_documents
# from ingestion.vector_store import create_vector_store
# from paths import DATA_DIR

# def main():

#     # ==========================================
#     # 1. Notion JSON 로드 및 Document 변환
#     # ==========================================

#     json_path = DATA_DIR / "notion_blocks.json"

#     print("1. Loading Notion documents...")

#     documents = load_documents(json_path)

#     print(f"Documents: {len(documents)}")


#     # ==========================================
#     # 2. Document Chunking
#     # ==========================================

#     print("\n2. Splitting documents into chunks...")

#     chunks = split_documents(documents)

#     print(f"Chunks: {len(chunks)}")


#     # ==========================================
#     # 3. Embedding 및 Vector DB 저장
#     # ==========================================

#     print("\n3. Creating vector store...")

#     vectorstore = create_vector_store(chunks)

#     print("\nVector DB creation completed!")


# if __name__ == "__main__":
#     main()
