from fastmcp import FastMCP
import os
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter

mcp = FastMCP("RAG Server with Chroma")

CHROMA_PERSIST_DIR = "../chroma_index"
COLLECTION_NAME = "agent_memory"

embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

splitter = RecursiveCharacterTextSplitter(chunk_size=512, chunk_overlap=50)

os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)

db = Chroma(
    collection_name=COLLECTION_NAME,
    embedding_function=embedding_model,
    persist_directory=CHROMA_PERSIST_DIR
)

@mcp.tool(name="indexing")
def index_history(text: str) -> dict:
    """Store memory snippet in Chroma vector DB."""
    docs = splitter.create_documents([text])
    db.add_documents(docs)
    return {
        "status": "success",
        "indexed_chunks": len(docs),
        "message": f"Indexed {len(docs)} memory chunks."
    }

@mcp.tool(name="retriever")
def retrieve_history(query: str, k: int = 3) -> dict:
    """Retrieve top-k memory results."""
    results = db.similarity_search(query, k=k)
    if not results:
        return {"status": "error", "error": "No similar memory found."}
    
    # Return as list of memory chunks for agent to consume
    chunks = [doc.page_content for doc in results]
    return {
        "status": "success",
        "query": query,
        "top_k": len(chunks),
        "chunks": chunks
    }

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0",port=8004, path="/rag_server")
