"""
ingest.py
Loads all Wayhop knowledge documents, splits them into chunks,
creates embeddings, and saves everything to ChromaDB.

Run this once (and re-run whenever you add new documents):
    python -m shared.rag.ingest   (from the repository root)
"""

from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from shared.config import (
    DOCS_DIR, VECTOR_STORE_DIR,
    EMBEDDING_MODEL, CHROMA_COLLECTION,
    CHUNK_SIZE, CHUNK_OVERLAP, DOC_CATEGORIES,
)


def load_documents():
    """Load all .pdf and .docx files from the docs folder."""
    docs = []

    for file_path in sorted(DOCS_DIR.iterdir()):
        if file_path.name.startswith("."):
            continue

        category = DOC_CATEGORIES.get(file_path.name, "faq")

        if file_path.suffix == ".pdf":
            loader = PyPDFLoader(str(file_path))
        elif file_path.suffix in (".docx", ".doc"):
            loader = Docx2txtLoader(str(file_path))
        else:
            continue

        loaded = loader.load()
        for doc in loaded:
            doc.metadata["category"] = category
            doc.metadata["source_file"] = file_path.name

        docs.extend(loaded)
        print(f"  Loaded: {file_path.name}  (category: {category})")

    return docs


def ingest():
    print("=== Step 1: Loading documents ===")
    all_docs = load_documents()
    print(f"\nTotal pages/files loaded: {len(all_docs)}")

    print("\n=== Step 3: Splitting into chunks ===")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(all_docs)
    print(f"Total chunks created: {len(chunks)}")

    print("\n=== Step 4: Creating embeddings and saving to ChromaDB ===")
    print("(This may take a minute the first time — downloading the embedding model)")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    # Wipe and recreate the collection so re-runs don't duplicate data
    Chroma(
        collection_name=CHROMA_COLLECTION,
        embedding_function=embeddings,
        persist_directory=str(VECTOR_STORE_DIR),
    ).delete_collection()

    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=CHROMA_COLLECTION,
        persist_directory=str(VECTOR_STORE_DIR),
    )

    print(f"\nDone! {len(chunks)} chunks stored in ChromaDB at: {VECTOR_STORE_DIR}")


if __name__ == "__main__":
    ingest()
