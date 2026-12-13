# ==========================================
# RAGAS: RAG 시스템의 답변과 검색 품질 평가
# ==========================================

import json
import csv

import instructor
from paths import DATA_DIR

from openai import OpenAI
from langchain_ollama import ChatOllama

from retrieval.retriever import search_documents

from ragas.llms import llm_factory
from ragas.embeddings import HuggingFaceEmbeddings

from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall
)

# ==========================================
# 1. 평가 설정
# ==========================================

MODELS = [
    "qwen3:14b",
    "gemma3:12b"
]

# 평가 전용 LLM
JUDGE_MODEL = "qwen3:8b"

# 검색할 문서 개수
TOP_K = 4

DATASET_PATH = DATA_DIR / "evaluation_dataset.json"
RESULT_PATH = DATA_DIR / "ragas_results.csv"

PROMPT_TEMPLATE = """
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


# ==========================================
# 2. 평가 모델 초기화
# ==========================================

# Ollama OpenAI-compatible API
# 실제 요청은 로컬 Ollama 서버로 전달됨
ollama_client = OpenAI(
    api_key="ollama",
    base_url="http://localhost:11434/v1"
)

# 평가 전용 LLM
evaluator_llm = llm_factory(
    JUDGE_MODEL,
    provider="openai",
    client=ollama_client,
    temperature=0,
    max_tokens=8192,
    mode=instructor.Mode.MD_JSON,
    reasoning_effort="none"
)

# 평가용 Embedding
# Hugging Face의 BGE-M3 모델을 로컬에서 실행
evaluator_embeddings = HuggingFaceEmbeddings(
    model="BAAI/bge-m3"
)

# ==========================================
# 3. RAGAS Metric 초기화
# ==========================================

metrics = {
    "faithfulness": Faithfulness(
        llm=evaluator_llm
    ),

    "answer_relevancy": AnswerRelevancy(
        llm=evaluator_llm,
        embeddings=evaluator_embeddings
    ),

    "context_precision": ContextPrecision(
        llm=evaluator_llm
    ),

    "context_recall": ContextRecall(
        llm=evaluator_llm
    )
}


# ==========================================
# 4. 평가 데이터 로드
# ==========================================

def load_dataset():
    """평가 데이터셋을 JSON 파일에서 불러온다."""

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ==========================================
# 5. RAG 답변 생성
# ==========================================

def generate_answer(model_name, query, retrieved_contexts):
    """검색된 문맥을 기반으로 LLM 답변을 생성한다."""

    llm = ChatOllama(
        model=model_name,
        temperature=0
    )

    context = "\n\n".join(retrieved_contexts)

    prompt = PROMPT_TEMPLATE.format(
        context=context,
        query=query
    )

    response = llm.invoke(prompt)

    return response.content


# ==========================================
# 6. 검색 결과 평가
# ==========================================

def evaluate_retrieval(
    query,
    reference,
    retrieved_contexts
):
    """검색된 문맥의 품질을 평가한다."""

    results = {}

    # ----------------------------------
    # Context Precision
    # 검색된 문맥 중 관련 있는 문맥이
    # 상위 순위에 배치되었는지 평가
    # ----------------------------------

    precision_result = metrics["context_precision"].score(
        user_input=query,
        retrieved_contexts=retrieved_contexts,
        reference=reference
    )

    results["context_precision"] = precision_result.value

    # ----------------------------------
    # Context Recall
    # 정답에 포함된 주요 정보가
    # 검색된 문맥에 포함되어 있는지 평가
    # ----------------------------------

    recall_result = metrics["context_recall"].score(
        user_input=query,
        retrieved_contexts=retrieved_contexts,
        reference=reference
    )

    results["context_recall"] = recall_result.value

    return results


# ==========================================
# 7. 검색 출처 평가
# ==========================================

def evaluate_page_id(
    reference_page_id,
    retrieved_page_ids
):
    """
    검색 결과에 정답 기준 페이지가 포함되어 있는지 확인한다.

    주의:
    - 기준 페이지가 검색되었는지 확인하는 보조 지표다.
    - 다른 페이지에도 정답 근거가 존재할 수 있으므로
      이 점수만으로 검색의 정확성을 판단하면 안 된다.
    """

    if not reference_page_id:
        return None

    return int(reference_page_id in retrieved_page_ids)


# ==========================================
# 8. 생성된 답변 평가
# ==========================================

def evaluate_answer(
    query,
    retrieved_contexts,
    answer
):
    """생성된 답변의 품질을 평가한다."""

    results = {}

    # ----------------------------------
    # Faithfulness
    # 답변이 검색된 문맥에 근거하는지 평가
    # ----------------------------------

    faithfulness_result = metrics["faithfulness"].score(
        user_input=query,
        response=answer,
        retrieved_contexts=retrieved_contexts
    )

    results["faithfulness"] = faithfulness_result.value

    # ----------------------------------
    # Answer Relevancy
    # 생성된 답변이 질문과 관련 있는지 평가
    # ----------------------------------

    relevancy_result = metrics["answer_relevancy"].score(
        user_input=query,
        response=answer
    )

    results["answer_relevancy"] = relevancy_result.value

    return results


# ==========================================
# 9. 전체 모델 평가
# ==========================================

def main():

    dataset = load_dataset()

    all_results = []

    for index, item in enumerate(dataset, start=1):

        page_id = item.get("page_id", "")
        query = item["question"]
        reference_contexts = item.get("contexts", [])
        reference = item["reference"]

        print(f"\n{'=' * 60}")
        print(f"[{index}/{len(dataset)}] 질문: {query}")
        print(f"기준 Page ID: {page_id}")
        print(f"{'=' * 60}")

        # ----------------------------------
        # 1) 검색
        # ----------------------------------

        documents = search_documents(query, k=TOP_K)

        retrieved_contexts = [
            doc.page_content for doc in documents
        ]

        retrieved_page_ids = [
            doc.metadata.get("page_id", "")
            for doc in documents
        ]

        if not retrieved_contexts:
            print("검색된 문서가 없습니다. 해당 질문을 건너뜁니다.")
            continue

        print(f"\n검색된 문서 수: {len(retrieved_contexts)}")
        print(f"정답 근거 문맥 수: {len(reference_contexts)}")

        # ----------------------------------
        # 2) 검색 출처 평가
        # ----------------------------------

        page_id_hit = evaluate_page_id(
            page_id,
            retrieved_page_ids
        )

        print(f"\n[Page ID Hit@{TOP_K}] {page_id_hit}")

        # ----------------------------------
        # 3) 검색 품질 평가
        # ----------------------------------

        print("\n[Retrieval 평가 중...]")

        retrieval_scores = evaluate_retrieval(
            query,
            reference,
            retrieved_contexts
        )

        print(f"[Retrieval 평가 결과] {retrieval_scores}")

        # ----------------------------------
        # 4) 모델별 답변 생성 및 평가
        # ----------------------------------

        for model_name in MODELS:

            print(f"\n[{model_name}] 답변 생성 중...")

            answer = generate_answer(
                model_name,
                query,
                retrieved_contexts
            )

            print(f"\n[답변]\n{answer}")

            print(f"\n[{model_name}] 답변 평가 중...")

            answer_scores = evaluate_answer(
                query,
                retrieved_contexts,
                answer
            )

            # ----------------------------------
            # 5) 평가 결과 통합
            # ----------------------------------

            result = {
                "page_id": page_id,
                "model": model_name,
                "question": query,
                "reference_context_count": len(reference_contexts),
                "retrieved_page_ids": ", ".join(retrieved_page_ids),
                "page_id_hit": page_id_hit,
                **retrieval_scores,
                **answer_scores
            }

            all_results.append(result)

            print(f"\n[평가 결과] {result}")

    # ======================================
    # 10. CSV 저장
    # ======================================

    if all_results:

        RESULT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            RESULT_PATH,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as f:

            fieldnames = [
                "page_id",
                "model",
                "question",
                "reference_context_count",
                "retrieved_page_ids",
                "page_id_hit",
                "context_precision",
                "context_recall",
                "faithfulness",
                "answer_relevancy"
            ]

            writer = csv.DictWriter(
                f,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(all_results)

        print(f"\n평가 결과 저장 완료: {RESULT_PATH}")

    else:
        print("\n평가할 결과가 없습니다.")


if __name__ == "__main__":
    main()


# import json
# import csv
# from pathlib import Path

# from openai import OpenAI
# from langchain_ollama import ChatOllama

# from retrieval.retriever import search_documents

# from ragas.llms import llm_factory
# from ragas.embeddings import HuggingFaceEmbeddings

# from ragas.metrics.collections import (
#     Faithfulness,
#     AnswerRelevancy,
#     ContextPrecision,
#     ContextRecall
# )


# # ==========================================
# # 1. 평가 설정
# # ==========================================

# MODELS = [
#     "qwen3:14b",
#     "gemma3:12b"
# ]

# # 평가 전용 LLM
# JUDGE_MODEL = "qwen3:8b"

# # 프로젝트 루트 디렉터리
# BASE_DIR = Path(__file__).resolve().parents[2]

# DATASET_PATH = BASE_DIR / "data" / "evaluation_dataset.json"
# RESULT_PATH = BASE_DIR / "data" / "ragas_results.csv"

# PROMPT_TEMPLATE = """
# 너는 사용자의 Notion 데이터를 기반으로 질문에 답변하는 AI 어시스턴트야.

# 아래 제공된 Context를 참고해서 질문에 답변해 줘.

# 규칙:
# - Context에 있는 정보를 우선적으로 활용해.
# - Context에 없는 내용은 임의로 만들어내지 마.
# - 답변을 찾을 수 없다면 모른다고 답변해.
# - 한국어로 답변해.

# [Context]
# {context}

# [Question]
# {query}

# [Answer]
# """


# # ==========================================
# # 2. 평가 모델 초기화
# # ==========================================

# # Ollama OpenAI-compatible API
# ollama_client = OpenAI(
#     api_key="ollama",
#     base_url="http://localhost:11434/v1"
# )

# # 평가 전용 LLM
# # RAGAS와 평가용 LLM을 연결
# evaluator_llm = llm_factory(
#     JUDGE_MODEL,
#     provider="openai",
#     client=ollama_client,
#     temperature=0,
#     max_tokens=4096
# )

# # 평가용 Embedding
# # BGE-M3를 Hugging Face 기반으로 로컬 실행
# evaluator_embeddings = HuggingFaceEmbeddings(
#     model="BAAI/bge-m3"
# )


# # ==========================================
# # 3. RAGAS Metric 초기화
# # ==========================================

# metrics = {
#     "faithfulness": Faithfulness(
#         llm=evaluator_llm
#     ),

#     "answer_relevancy": AnswerRelevancy(
#         llm=evaluator_llm,
#         embeddings=evaluator_embeddings
#     ),

#     "context_precision": ContextPrecision(
#         llm=evaluator_llm
#     ),

#     "context_recall": ContextRecall(
#         llm=evaluator_llm
#     )
# }


# # ==========================================
# # 4. 평가 데이터 로드
# # ==========================================

# def load_dataset():

#     with open(DATASET_PATH, "r", encoding="utf-8") as f:
#         return json.load(f)


# # ==========================================
# # 5. RAG 답변 생성
# # ==========================================

# def generate_answer(model_name, query, context):

#     llm = ChatOllama(
#         model=model_name,
#         temperature=0
#     )

#     prompt = PROMPT_TEMPLATE.format(
#         context=context,
#         query=query
#     )

#     response = llm.invoke(prompt)

#     return response.content


# # ==========================================
# # 6. 검색 결과 평가
# # ==========================================

# def evaluate_retrieval(query, reference, contexts):

#     results = {}

#     # Context Precision
#     precision_result = metrics["context_precision"].score(
#         user_input=query,
#         retrieved_contexts=contexts,
#         reference=reference
#     )

#     results["context_precision"] = precision_result.value

#     # Context Recall
#     recall_result = metrics["context_recall"].score(
#         user_input=query,
#         retrieved_contexts=contexts,
#         reference=reference
#     )

#     results["context_recall"] = recall_result.value

#     return results


# # ==========================================
# # 7. 생성된 답변 평가
# # ==========================================

# def evaluate_answer(query, contexts, answer):

#     results = {}

#     # Faithfulness
#     faithfulness_result = metrics["faithfulness"].score(
#         user_input=query,
#         response=answer,
#         retrieved_contexts=contexts
#     )

#     results["faithfulness"] = faithfulness_result.value

#     # Answer Relevancy
#     relevancy_result = metrics["answer_relevancy"].score(
#         user_input=query,
#         response=answer
#     )

#     results["answer_relevancy"] = relevancy_result.value

#     return results


# # ==========================================
# # 8. 전체 모델 평가
# # ==========================================

# def main():

#     dataset = load_dataset()

#     all_results = []

#     for item in dataset:

#         query = item["question"]
#         reference = item["reference"]

#         print(f"\n{'=' * 60}")
#         print(f"질문: {query}")
#         print(f"{'=' * 60}")

#         # ----------------------------------
#         # 1) 동일한 검색 결과를 두 모델에 사용
#         # ----------------------------------

#         documents = search_documents(query, k=4)

#         contexts = [
#             doc.page_content for doc in documents
#         ]

#         if not contexts:
#             print("검색된 문서가 없습니다. 해당 질문을 건너뜁니다.")
#             continue

#         context = "\n\n".join(contexts)

#         # ----------------------------------
#         # 2) 검색 품질 평가
#         # ----------------------------------

#         print("\n[Retrieval 평가 중...]")

#         retrieval_scores = evaluate_retrieval(
#             query,
#             reference,
#             contexts
#         )

#         print(f"[Retrieval 평가 결과] {retrieval_scores}")

#         # ----------------------------------
#         # 3) 모델별 답변 생성 및 평가
#         # ----------------------------------

#         for model_name in MODELS:

#             print(f"\n[{model_name}] 답변 생성 중...")

#             answer = generate_answer(
#                 model_name,
#                 query,
#                 context
#             )

#             print(f"\n[답변]\n{answer}")

#             print(f"\n[{model_name}] 답변 평가 중...")

#             answer_scores = evaluate_answer(
#                 query,
#                 contexts,
#                 answer
#             )

#             # 검색 품질 + 답변 품질 통합
#             result = {
#                 "model": model_name,
#                 "question": query,
#                 **retrieval_scores,
#                 **answer_scores
#             }

#             all_results.append(result)

#             print(f"[평가 결과] {result}")

#     # ======================================
#     # 4) CSV 저장
#     # ======================================

#     if all_results:

#         with open(
#             RESULT_PATH,
#             "w",
#             encoding="utf-8-sig",
#             newline=""
#         ) as f:

#             fieldnames = [
#                 "model",
#                 "question",
#                 "context_precision",
#                 "context_recall",
#                 "faithfulness",
#                 "answer_relevancy"
#             ]

#             writer = csv.DictWriter(
#                 f,
#                 fieldnames=fieldnames
#             )

#             writer.writeheader()
#             writer.writerows(all_results)

#         print(f"\n평가 결과 저장 완료: {RESULT_PATH}")

#     else:
#         print("\n평가할 결과가 없습니다.")


# if __name__ == "__main__":
#     main()
