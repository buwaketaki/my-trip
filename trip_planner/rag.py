import os
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

_DATA_DIR = Path(__file__).parent.parent / "trip-planner" / "Data"


def _build_retriever():
    """Load all PDFs and CSVs from the trip-planner Data folder,
    split into chunks, embed with all-MiniLM-L6-v2, and return a FAISS retriever."""
    raw_docs = []
    for fname in sorted(os.listdir(_DATA_DIR)):
        fpath = str(_DATA_DIR / fname)
        if fname.endswith(".pdf"):
            raw_docs.extend(PyPDFLoader(fpath).load())
        elif fname.endswith(".csv"):
            raw_docs.extend(CSVLoader(fpath).load())

    splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=30)
    chunks = splitter.split_documents(raw_docs)

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vectorstore = FAISS.from_documents(chunks, embeddings)
    return vectorstore.as_retriever(search_kwargs={"k": 2})


# Built once at import time; shared by all tools that need it
retriever = _build_retriever()
