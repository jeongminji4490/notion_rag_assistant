from rich.console import Console
from rich.status import Status
from generation.rag_chain import generate_answer

console = Console()

def main():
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
                spinner="dots"
            ):
                answer = generate_answer(query)

            console.print("\n[bold cyan]--- AI 답변 ---[/bold cyan]")
            console.print(answer)

        except Exception as e:
            console.print(f"[bold red]오류 발생: {e}[/bold red]")


if __name__ == "__main__":
    main()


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
