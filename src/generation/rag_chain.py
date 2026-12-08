
from langchain_ollama import ChatOllama
from retrieval.retriever import search_documents


# Qwen3 LLM 초기화
llm = ChatOllama(
    model="qwen3:14b",  # ollama list에서 확인한 모델명으로 변경
    temperature=0
)


def generate_answer(query):
    # 1. 질문과 관련된 문서 검색
    documents = search_documents(query, k=4)

    # 2. 검색된 문서의 내용을 하나로 합치기
    context = "\n\n".join(
        doc.page_content for doc in documents
    )

    # 3. LLM에게 전달할 프롬프트 작성
    prompt = f"""
너는 사용자의 Notion 데이터를 기반으로 질문에 답변하는 AI 어시스턴트야.

아래 제공된 Context를 참고해서 질문에 답변해 줘.

규칙:
- Context에 있는 정보를 우선적으로 활용해.
- Context에 없는 내용은 임의로 만들어내지 마.
- 답변을 찾을 수 없다면 모른다고 답변해.
- 한국어로 답변해.

[Context]
{context}

[Question]
{query}

[Answer]
"""

    # 4. Qwen3를 통해 답변 생성
    response = llm.invoke(prompt)

    return response.content
