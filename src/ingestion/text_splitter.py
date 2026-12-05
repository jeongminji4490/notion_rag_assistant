from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(documents):
    """Document를 작은 Chunk 단위로 분할한다."""

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=120
    )

    chunks = text_splitter.split_documents(documents)

    return chunks
