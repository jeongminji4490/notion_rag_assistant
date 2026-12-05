
# document_loader.py

import json
from pathlib import Path

from langchain_core.documents import Document


def extract_text_from_blocks(blocks):
    """Block 목록에서 텍스트를 재귀적으로 추출한다."""

    texts = []

    for block in blocks:
        text = block.get("text", "")

        if text:
            texts.append(text)

        # 중첩된 블록이 있다면 재귀적으로 추출
        children = block.get("children", [])

        if children:
            texts.append(extract_text_from_blocks(children))

    return "\n".join(texts)


def load_documents(json_path):
    """Notion JSON을 LangChain Document 목록으로 변환한다."""

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # JSON 최상위 구조에 따라 pages 목록을 가져온다.
    pages = data["pages"] if isinstance(data, dict) else data

    documents = []

    for page in pages:
        title = page.get("title", "Untitled")
        content = extract_text_from_blocks(
            page.get("blocks", [])
        )

        if not content.strip():
            continue

        documents.append(
            Document(
                page_content=f"# {title}\n\n{content}",
                metadata={
                    "title": title,
                    "page_id": page.get("id", ""),
                    "url": page.get("url", "")
                }
            )
        )

    return documents
