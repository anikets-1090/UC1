"""RAG over the documents in backend/data/knowledge, built with LangChain.

Pipeline: DirectoryLoader/TextLoader -> MarkdownHeaderTextSplitter +
RecursiveCharacterTextSplitter -> FastEmbed embeddings -> InMemoryVectorStore.
The index is built lazily on first search. The embedding model runs locally
(ONNX) and is downloaded once on first use.
"""
from pathlib import Path

from langchain.tools import tool
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.embeddings import FastEmbedEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
TOP_K = 4

_HEADERS = [("#", "title"), ("##", "section")]


def load_documents(directory: Path = KNOWLEDGE_DIR):
    """Load .md/.txt files and split them into chunks that keep their headings."""
    if not directory.is_dir():
        return []

    header_splitter = MarkdownHeaderTextSplitter(_HEADERS, strip_headers=False)
    size_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )

    chunks = []
    for pattern in ("**/*.md", "**/*.txt"):
        loader = DirectoryLoader(
            str(directory),
            glob=pattern,
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
        )
        for doc in loader.load():
            source = Path(doc.metadata["source"]).name
            for section in header_splitter.split_text(doc.page_content):
                section.metadata["source"] = source
                chunks.extend(size_splitter.split_documents([section]))
    return chunks


_store: InMemoryVectorStore | None = None


def get_vector_store() -> InMemoryVectorStore:
    global _store
    if _store is None:
        _store = InMemoryVectorStore(FastEmbedEmbeddings(model_name=EMBEDDING_MODEL))
        chunks = load_documents()
        if chunks:
            _store.add_documents(chunks)
    return _store


@tool
def search_knowledge_base(query: str) -> str:
    """Search the pharmacy knowledge base (storage, expiry, reorder, billing
    and dispensing policies, SOPs) and return the most relevant passages."""
    results = get_vector_store().similarity_search(query, k=TOP_K)
    if not results:
        return "No relevant information found in the knowledge base."
    return "\n\n".join(
        f"[Source: {d.metadata.get('source', 'unknown')} > "
        f"{d.metadata.get('section') or d.metadata.get('title', '')}]\n{d.page_content}"
        for d in results
    )
