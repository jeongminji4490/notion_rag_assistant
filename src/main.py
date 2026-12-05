
from rich.console import Console
from rich.status import Status

from rag_chain import generate_answer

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


# def main():

#     # JSON → Document
#     documents = load_documents(
#         "data/notion_blocks.json"
#     )

#     print(f"Documents: {len(documents)}")

#     # Document → Chunk
#     chunks = split_documents(documents)

#     print(f"Chunks: {len(chunks)}")

#     # Chunk → Vector → ChromaDB
#     vectorstore = create_vector_store(chunks)

#     print("Vector database created successfully!")


# if __name__ == "__main__":
#     main()



# import os
# import json
# import time
# import requests

# from pathlib import Path
# from dotenv import load_dotenv


# # ==========================================
# # 1. Configuration
# # ==========================================

# BASE_DIR = Path(__file__).resolve().parent
# DATA_DIR = BASE_DIR / "data"

# DATA_DIR.mkdir(exist_ok=True)

# load_dotenv(BASE_DIR / ".env")

# API_TOKEN = os.getenv("NOTION_API_TOKEN")
# DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

# NOTION_VERSION = "2025-09-03"

# BASE_URL = "https://api.notion.com/v1"

# if not API_TOKEN or not DATABASE_ID:
#     raise ValueError("Notion API Token or Database ID is missing.")


# session = requests.Session()

# session.headers.update({
#     "Authorization": f"Bearer {API_TOKEN}",
#     "Notion-Version": NOTION_VERSION,
#     "Content-Type": "application/json"
# })


# # 중복 수집 방지
# collected_pages = {}
# visited_blocks = set()


# # ==========================================
# # 2. Common API Request
# # ==========================================

# def notion_request(method, endpoint, **kwargs):
#     url = f"{BASE_URL}{endpoint}"

#     for attempt in range(5):
#         response = session.request(
#             method,
#             url,
#             timeout=30,
#             **kwargs
#         )

#         # Rate Limit
#         if response.status_code == 429:
#             retry_after = float(
#                 response.headers.get("Retry-After", 1)
#             )
#             time.sleep(retry_after)
#             continue

#         # Temporary server errors
#         if response.status_code in (500, 502, 503, 504):
#             time.sleep(2 ** attempt)
#             continue

#         response.raise_for_status()

#         time.sleep(0.35)

#         return response.json()

#     raise RuntimeError(f"Notion API request failed: {endpoint}")


# # ==========================================
# # 3. Pagination
# # ==========================================

# def fetch_all(endpoint, method="GET", body=None):
#     results = []
#     next_cursor = None

#     while True:
#         if method == "GET":
#             params = {"page_size": 100}

#             if next_cursor:
#                 params["start_cursor"] = next_cursor

#             data = notion_request(
#                 "GET",
#                 endpoint,
#                 params=params
#             )

#         else:
#             payload = dict(body or {})
#             payload["page_size"] = 100

#             if next_cursor:
#                 payload["start_cursor"] = next_cursor

#             data = notion_request(
#                 "POST",
#                 endpoint,
#                 json=payload
#             )

#         results.extend(data["results"])

#         if not data.get("has_more"):
#             break

#         next_cursor = data["next_cursor"]

#     return results


# # ==========================================
# # 4. Database & Data Source
# # ==========================================

# def get_data_sources(database_id):
#     database = notion_request(
#         "GET",
#         f"/databases/{database_id}"
#     )

#     return database.get("data_sources", [])


# def get_database_pages(data_source_id):
#     return fetch_all(
#         f"/data_sources/{data_source_id}/query",
#         method="POST"
#     )


# # ==========================================
# # 5. Page Information
# # ==========================================

# def get_page_title(page):
#     properties = page.get("properties", {})

#     for property_value in properties.values():
#         if property_value.get("type") == "title":
#             return "".join(
#                 item.get("plain_text", "")
#                 for item in property_value.get("title", [])
#             )

#     return ""


# def get_page_info(page):
#     return {
#         "id": page["id"],
#         "title": get_page_title(page),
#         "url": page.get("url"),
#         "created_time": page.get("created_time"),
#         "last_edited_time": page.get("last_edited_time"),
#         "parent": page.get("parent"),
#         "properties": page.get("properties", {})
#     }


# # ==========================================
# # 6. Block Text Extraction
# # ==========================================

# def extract_block_text(block):
#     block_type = block["type"]

#     block_data = block.get(block_type, {})

#     # Rich text
#     rich_text = block_data.get("rich_text", [])

#     text = "".join(
#         item.get("plain_text", "")
#         for item in rich_text
#     )

#     # Title property
#     if block_type in ("child_page", "child_database"):
#         text = block_data.get("title", "")

#     # Table row
#     elif block_type == "table_row":
#         cells = block_data.get("cells", [])

#         text = " | ".join(
#             "".join(
#                 item.get("plain_text", "")
#                 for item in cell
#             )
#             for cell in cells
#         )

#     # Equation
#     elif block_type == "equation":
#         text = block_data.get("expression", "")

#     # Bookmark / Embed / Link preview
#     elif block_type in ("bookmark", "embed", "link_preview"):
#         text = block_data.get("url", "")

#     # Image / File
#     elif block_type in ("image", "file", "pdf"):
#         caption = block_data.get("caption", [])

#         caption_text = "".join(
#             item.get("plain_text", "")
#             for item in caption
#         )

#         text = caption_text or block_data.get("name", "")

#     return text


# # ==========================================
# # 7. Recursive Block Crawling
# # ==========================================

# def crawl_blocks(block_id, depth=0, max_depth=30):
#     if depth > max_depth:
#         print(f"Max depth reached: {block_id}")
#         return []

#     if block_id in visited_blocks:
#         return []

#     visited_blocks.add(block_id)

#     blocks = fetch_all(
#         f"/blocks/{block_id}/children"
#     )

#     block_results = []

#     for block in blocks:
#         block_type = block["type"]

#         block_result = {
#             "id": block["id"],
#             "type": block_type,
#             "text": extract_block_text(block),
#             "has_children": block.get("has_children", False),
#             "url": block.get("url"),
#             "raw": block
#         }

#         # Child Page
#         if block_type == "child_page":
#             child_page_id = block["id"]

#             print(
#                 "  " * depth +
#                 f"[Child Page] {block_result['text']}"
#             )

#             crawl_page(child_page_id, depth + 1)

#         # 일반 하위 Block
#         elif block.get("has_children", False):
#             block_result["children"] = crawl_blocks(
#                 block["id"],
#                 depth + 1,
#                 max_depth
#             )

#         block_results.append(block_result)

#     return block_results


# # ==========================================
# # 8. Recursive Page Crawling
# # ==========================================

# def crawl_page(page_id, depth=0):
#     if page_id in collected_pages:
#         return

#     print("  " * depth + f"Crawling Page: {page_id}")

#     page = notion_request(
#         "GET",
#         f"/pages/{page_id}"
#     )

#     page_info = get_page_info(page)

#     # 먼저 등록해서 중복 및 순환 참조 방지
#     collected_pages[page_id] = {
#         **page_info,
#         "blocks": []
#     }

#     print(
#         "  " * depth +
#         f"Title: {page_info['title']}"
#     )

#     # 본문 Block 수집
#     blocks = crawl_blocks(
#         page_id,
#         depth=depth
#     )

#     collected_pages[page_id]["blocks"] = blocks


# # ==========================================
# # 9. Main
# # ==========================================

# def main():

#     print("Starting Notion Crawler...")

#     # 1. Data Source 조회
#     data_sources = get_data_sources(DATABASE_ID)

#     if not data_sources:
#         raise ValueError("No Data Source found.")

#     print(f"Data Sources: {len(data_sources)}")

#     # 2. Database 내 모든 페이지 조회
#     root_pages = []

#     for data_source in data_sources:
#         data_source_id = data_source["id"]

#         pages = get_database_pages(data_source_id)

#         root_pages.extend(pages)

#     print(f"Root Pages: {len(root_pages)}")

#     # 3. 각 페이지와 하위 페이지 수집
#     for index, page in enumerate(root_pages, start=1):

#         print(
#             f"\n[{index}/{len(root_pages)}] "
#             f"Processing: {get_page_title(page)}"
#         )

#         crawl_page(page["id"])

#     # 4. JSON 저장
#     pages_data = list(collected_pages.values())

#     with open(
#         DATA_DIR / "notion_pages.json",
#         "w",
#         encoding="utf-8"
#     ) as f:
#         json.dump(
#             [
#                 {
#                     key: value
#                     for key, value in page.items()
#                     if key != "blocks"
#                 }
#                 for page in pages_data
#             ],
#             f,
#             ensure_ascii=False,
#             indent=2
#         )

#     with open(
#         DATA_DIR / "notion_blocks.json",
#         "w",
#         encoding="utf-8"
#     ) as f:
#         json.dump(
#             pages_data,
#             f,
#             ensure_ascii=False,
#             indent=2
#         )

#     print("\n========== Crawling Completed ==========")
#     print(f"Total Pages: {len(collected_pages)}")
#     print(f"Total Blocks: {len(visited_blocks)}")
#     print(f"Saved to: {DATA_DIR}")


# if __name__ == "__main__":
#     main()
