# Notion RAG Assistant

A retrieval-augmented generation (RAG) project that collects pages from a Notion database, searches them locally, and answers questions with Ollama language models. Ragas is used to evaluate retrieval and answer quality.

## ✨ Key Features

- Crawl Notion databases and child blocks
- Convert pages into documents and chunks, then store them in ChromaDB
- Retrieve relevant documents and generate Korean answers with Ollama
- Evaluate retrieval and answer quality with Ragas, including a reference-page hit check

## 🛠 Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3.12 |
| **Data ingestion** | Notion API, LangChain |
| **Embedding and vector store** | Ollama Embeddings (Qwen3-Embedding:4b), ChromaDB |
| **Answer generation** | Ollama, LangChain (`ChatOllama`), Gemma3:12b |
| **Evaluation** | Ragas, Qwen3:8b (judge LLM), Hugging Face BGE-M3 |

## Project Structure

```text
.
├── data/                          # Notion exports, evaluation dataset, and results
├── chroma_db/                     # Chroma vector database
├── src/
│   ├── evaluation/
│   │   └── evaluate_rag.py        # Run Ragas evaluations
│   ├── generation/
│   │   └── rag_chain.py           # Generate answers from retrieved context
│   ├── ingestion/
│   │   ├── notion_crawler.py      # Notion API crawler
│   │   ├── document_loader.py     # Convert JSON pages to LangChain documents
│   │   ├── text_splitter.py       # Split documents into chunks
│   │   └── vector_store.py        # Embed and store documents in Chroma
│   ├── retrieval/
│   │   └── retriever.py           # Similarity search
│   ├── main.py                    # Interactive CLI
│   └── paths.py                   # Project and data paths
├── .env                           # Local environment variables (create locally; ignored by Git)
└── requirements.txt
```

`data/` and `chroma_db/` contain generated or private data and are excluded from Git. Prepare the required data files locally.

## Prerequisites

- Python 3.12 recommended
- [Ollama](https://ollama.com/) installed and running
- A Notion integration token and access to the target database

### Create a virtual environment and install dependencies

Run these commands from the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Download Ollama models

Download the models used by the project:

```bash
ollama pull gemma3:12b
ollama pull qwen3-embedding:4b
ollama pull qwen3:14b
ollama pull qwen3:8b
```

The interactive app uses `gemma3:12b` for answer generation and `qwen3-embedding:4b` for embeddings. Evaluation compares `qwen3:14b` and `gemma3:12b`, using `qwen3:8b` as the judge model. The Hugging Face embedding model `BAAI/bge-m3` is downloaded on the first evaluation run.

## Environment Variables

Create a `.env` file in the repository root and set the Notion credentials:

## Workflow

Run commands from the `src/` directory. Using module execution keeps imports such as `paths`, `ingestion`, and `retrieval` consistent.

### 1. Crawl Notion data

From the repository root:

```bash
cd src
python -m ingestion.notion_crawler
```

The crawler writes:

- `data/notion_pages.json`: page metadata
- `data/notion_blocks.json`: pages and their block content

### 2. Build the document index

Temporarily comment out the interactive `main()` block and uncomment the ingestion/indexing code in `main.py`. Then run this from `src/`:

```bash
python main.py
```

Documents are loaded page by page and split into chunks of 800 characters with a 120-character overlap. Embeddings and the ChromaDB data are stored in the repository-root `chroma_db/` directory.

### 3. Ask questions

After building the index, run this from `src/`:

```bash
python main.py
```

Enter a question to retrieve the top four documents and generate an answer. Enter `exit` or `quit` to stop.

### 4. Evaluate with Ragas

Prepare `data/evaluation_dataset.json`, then run this from `src/`:

```bash
python -m evaluation.evaluate_rag
```

Results are saved to `data/ragas_results.csv`. The evaluation currently reports:

- `context_precision` and `context_recall`: relevance and coverage of the retrieved context against the reference answer
- `page_id_hit`: whether the reference page appeared in the retrieved results
- `faithfulness`: whether the answer is grounded in the retrieved context
- `answer_relevancy`: whether the answer is relevant to the question

`page_id_hit` is a supplementary metric. Other pages may contain evidence for the answer, so do not use this score alone to judge retrieval quality.

The required evaluation dataset fields are `question` and `reference`. `page_id` and `contexts` are optional.
The evaluation script currently does not use `contexts` to calculate scores; it only reports and records the number of reference contexts.

```json
[
  {
    "page_id": "notion-page-id",
    "question": "What process does the document describe?",
    "contexts": ["Reference context or key evidence"],
    "reference": "The reference answer to the question."
  }
]
```

## 🛠️ Troubleshooting

### RAGAS Evaluation: `max_tokens length limit`

During the RAGAS evaluation process, the Judge LLM failed to generate a complete JSON response, resulting in the following error:

```text
IncompleteOutputException(last_completion=response)
instructor.v2.core.errors.IncompleteOutputException:
The output is incomplete due to a max_tokens length limit.
```

### Cause

- The Thinking feature of the evaluation model (`qwen3:8b`) was enabled by default.
- The model may have consumed a significant portion of the output token budget during its internal reasoning process, leaving insufficient tokens to complete the final JSON response.

To check the model's Thinking capability and default settings:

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

- Set the `reasoning_effort` parameter to `"none"` in `llm_factory()` to disable explicit Thinking output.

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

## Paths and Execution Notes

- `src/paths.py` defines `DATA_DIR` and `CHROMA_DIR` relative to the repository root.
- Run scripts as modules from `src/`, for example: `python -m evaluation.evaluate_rag`.
- The interactive app requires an existing index in `chroma_db/`.
- `.env`, `data/`, and `chroma_db/` may contain credentials, private data, or generated files. Review their contents before sharing.

Read this in [Korean](README.ko.md).
