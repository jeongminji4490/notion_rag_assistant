from paths import CHROMA_DIR
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma

def create_vector_store(chunks):

    embeddings = OllamaEmbeddings(
        model="qwen3-embedding:4b"
    )

    batch_size = 16

    # 첫 번째 Batch로 ChromaDB 생성
    first_batch = chunks[:batch_size]

    vectorstore = Chroma.from_documents(
        documents=first_batch,
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
        collection_name="notion_knowledge"
    )

    print(f"Embedding progress: {len(first_batch)}/{len(chunks)}")

    # 나머지 Chunk를 Batch 단위로 추가
    for i in range(batch_size, len(chunks), batch_size):

        batch = chunks[i:i + batch_size]

        vectorstore.add_documents(batch)

        processed = min(i + batch_size, len(chunks))

        print(f"Embedding progress: {processed}/{len(chunks)}")

    return vectorstore
