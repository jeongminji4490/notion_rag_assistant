from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from paths import CHROMA_DIR

def load_vector_store():
    embeddings = OllamaEmbeddings(model="qwen3-embedding:4b")

    vectorstore = Chroma(
        collection_name="notion_knowledge",
        persist_directory=str(CHROMA_DIR),
        embedding_function=embeddings
    )

    return vectorstore


def search_documents(query, k=4):
    vectorstore = load_vector_store()

    results = vectorstore.similarity_search(
        query,
        k=k
    )

    return results