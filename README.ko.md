# Notion RAG Assistant

[English](README.md)

Notion 데이터베이스의 페이지를 수집하고, 로컬 벡터 검색과 Ollama 언어 모델을 이용해 질문에 답하는 RAG(Retrieval-Augmented Generation) 프로젝트입니다. Ragas를 사용해 검색 결과와 생성 답변의 품질도 평가합니다.

## ✨ 주요 기능

- Notion 데이터베이스 및 하위 블록 수집
- 페이지 내용을 문서와 청크로 변환해 ChromaDB에 저장
- 관련 문서를 검색해 Ollama 모델로 한국어 답변 생성
- Ragas 지표와 기준 페이지 적중 여부를 이용한 평가

## 🛠 기술 스택

| Layer | Stacks |
| :--- | :--- |
| **Language** | Python 3.12 |
| **Data ingestion** | Notion API, LangChain |
| **Embedding & Vector Store** | Ollama Embeddings(Qwen3-Embedding:4b), ChromaDB |
| **Answer Generation** | Ollama, LangChain (ChatOllama), Gemma3:12b |
| **Evaluation** | RAGAS, Qwen3:8b (Judge LLM), Hugging Face BGE-M3 |

## 프로젝트 구조

```text
.
├── data/                          # Notion 수집 파일, 평가 데이터, 평가 결과
├── chroma_db/                     # Chroma 벡터 데이터베이스
├── src/
│   ├── evaluation/
│   │   └── evaluate_rag.py        # Ragas 평가 실행
│   ├── generation/
│   │   └── rag_chain.py           # 검색 문맥 기반 답변 생성
│   ├── ingestion/
│   │   ├── notion_crawler.py      # Notion API 크롤러
│   │   ├── document_loader.py     # JSON을 LangChain 문서로 변환
│   │   ├── text_splitter.py       # 문서를 청크로 분할
│   │   └── vector_store.py        # 임베딩 및 Chroma 저장
│   ├── retrieval/
│   │   └── retriever.py           # 유사도 검색
│   ├── main.py                    # 대화형 CLI
│   └── paths.py                   # 프로젝트 루트 및 데이터 경로
├── .env                           # 로컬 환경 변수 (직접 생성, Git 제외)
└── requirements.txt
```

`data/`와 `chroma_db/`는 생성·개인 데이터가 저장되는 위치이며 Git에서 제외됩니다. 필요한 데이터 파일은 각자 준비해야 합니다.

## 사전 준비

- Python 3.12 권장
- [Ollama](https://ollama.com/) 설치 및 실행
- Notion Integration 토큰과 접근 권한이 부여된 데이터베이스

### 가상 환경 및 패키지 설치

저장소 루트에서 실행합니다.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`requirements.txt`에는 RAG 실행과 평가에 필요한 직접 의존성이 포함되어 있습니다.

### Ollama 모델 준비

프로젝트에서 사용하는 모델을 내려받습니다.

```bash
ollama pull gemma3:12b
ollama pull qwen3-embedding:4b
ollama pull qwen3:14b
ollama pull qwen3:8b
```

대화형 앱은 `gemma3:12b`, 임베딩은 `qwen3-embedding:4b`를 사용합니다. 평가는 `qwen3:14b`와 `gemma3:12b`를 답변 모델로 비교하고, `qwen3:8b`를 평가 모델로 사용합니다. 평가에 필요한 Hugging Face 임베딩 모델 `BAAI/bge-m3`는 처음 실행할 때 다운로드됩니다.

## 환경 변수

저장소 루트에 `.env` 파일을 만들고 Notion 자격 정보를 설정합니다.

## 실행 흐름

명령은 `src/` 디렉터리를 현재 작업 디렉터리로 하여 실행합니다. 모듈 실행 방식을 사용하면 `paths`, `ingestion`, `retrieval` import 경로가 일관되게 유지됩니다.

### 1. Notion 데이터 수집

저장소 루트에서:

```bash
cd src
python -m ingestion.notion_crawler
```

크롤러는 다음 파일을 저장합니다.

- `data/notion_pages.json`: 페이지 메타데이터
- `data/notion_blocks.json`: 페이지와 블록 내용

### 2. 문서 인덱싱

기존 main 함수를 주석처리하고, 기존에 주석처리 된 코드를 주석 해제해서 실행하세요.

문서는 페이지별로 로드되고, 청크 크기 800자와 오버랩 120자로 분할됩니다. 임베딩과 ChromaDB 데이터는 저장소 루트의 `chroma_db/`에 저장됩니다.

### 3. 대화형 질의

인덱싱을 마친 뒤 `src/` 디렉터리에서 실행합니다.

```bash
python main.py
```

질문을 입력하면 상위 4개 문서를 검색해 답변을 생성합니다. 종료하려면 `exit` 또는 `quit`을 입력합니다.

### 4. Ragas 평가

`data/evaluation_dataset.json`을 준비한 뒤 `src/` 디렉터리에서 실행합니다.

```bash
python -m evaluation.evaluate_rag
```

평가 결과는 `data/ragas_results.csv`에 저장됩니다. 현재 평가 항목은 다음과 같습니다.

- `context_precision`, `context_recall`: 검색 문맥의 관련성과 기준 답변 정보 포함 여부
- `page_id_hit`: 기준 페이지가 검색 결과에 포함됐는지 여부
- `faithfulness`: 답변이 검색 문맥에 근거하는 정도
- `answer_relevancy`: 답변이 질문과 관련 있는 정도

`page_id_hit`은 보조 지표이며, 기준 페이지 외에도 정답 근거가 있을 수 있으므로 단독으로 검색 품질을 판단하지 마세요.

평가 데이터의 필수 필드는 `question`, `reference`입니다. `page_id`와 `contexts`는 선택 필드입니다.
`contexts`는 현재 평가 스크립트에서 점수 계산에 사용되지 않고, 기준 문맥 수를 출력·기록하는 용도로만 사용됩니다.

```json
[
  {
    "page_id": "notion-page-id",
    "question": "문서에서 설명하는 절차는 무엇인가요?",
    "contexts": ["기준이 되는 문맥 또는 핵심 근거"],
    "reference": "질문에 대한 기준 답변"
  }
]
```

## 🛠️ Troubleshooting

### RAGAS Evaluation: `max_tokens length limit`

RAGAS 평가 과정에서 Judge LLM이 평가 결과를 JSON 형식으로 반환하지 못하고 다음 오류가 발생:

```text
IncompleteOutputException(last_completion=response)
instructor.v2.core.errors.IncompleteOutputException:
The output is incomplete due to a max_tokens length limit.
```

### Cause

- 평가용 모델인 `qwen3:8b`의 Thinking 기능이 기본적으로 활성화되어 있음
- 모델이 최종 평가 결과를 생성하기 전에 내부 추론(Thinking)에 토큰을 사용하면서, 제한된 출력 토큰 내에 JSON 응답을 완성하지 못할 가능성이 있음

Ollama에서 모델의 Thinking 지원 및 기본 설정 확인:

```bash
ollama show qwen3:8b
```

```text
Capabilities
  completion
  tools
  thinking
    levels     false, true
    default    true
```

### Solution

- `llm_factory()`의 `reasoning_effort` 파라미터를 `"none"`으로 설정하여 명시적인 Thinking 출력을 비활성화

```python
evaluator_llm = llm_factory(
    JUDGE_MODEL,
    provider="openai",
    client=ollama_client,
    temperature=0,
    max_tokens=8192,
    mode=instructor.Mode.MD_JSON,
    reasoning_effort="none"
)
```

## 경로 및 실행 관련 참고

- `src/paths.py`에서 저장소 루트 기준의 `DATA_DIR`, `CHROMA_DIR`를 관리합니다.
- 스크립트 실행 시 `src/`를 기준으로 모듈 실행을 사용하세요. 예: `python -m evaluation.evaluate_rag`
- 채팅 앱 실행 전 `chroma_db/`에 인덱스가 있어야 합니다.
- `.env`, `data/`, `chroma_db/`는 개인 정보나 생성 데이터를 포함할 수 있으므로 공유 전에 내용을 확인하세요.
