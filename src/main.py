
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