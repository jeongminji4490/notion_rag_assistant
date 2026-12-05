from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma


def load_vector_store():
    embeddings = OllamaEmbeddings(model="bge-m3")

    vectorstore = Chroma(
        collection_name="notion_knowledge",
        persist_directory="./chroma_db",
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