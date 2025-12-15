import uuid
from typing import List
from openai import OpenAI
from app.vectorstore import index
from dotenv import load_dotenv
from pathlib import Path
import os

env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Get API key from settings (which loads from .env) or environment variable
OPENAI_API_KEY =os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise RuntimeError(
        f"OPENAI_API_KEY is not set. Please set it in {env_path} or as an environment variable."
    )

client = OpenAI(api_key=OPENAI_API_KEY)
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> List[str]:
    chunks = []
    start = 0
    length = len(text)

    while start < length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap

    return chunks


def ingest_text(text: str, source: str):
    chunks = chunk_text(text)

    embeddings = client.embeddings.create(
        model="text-embedding-3-small",
        input=chunks
    )

    vectors = []
    for chunk, emb in zip(chunks, embeddings.data):
        vectors.append({
            "id": str(uuid.uuid4()),
            "values": emb.embedding,
            "metadata": {
                "source": source,
                "text": chunk
            }
        })

    index.upsert(vectors=vectors)
    return len(vectors)