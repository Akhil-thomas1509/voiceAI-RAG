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

def retrieve_context(query: str, top_k: int = 5) -> str:
    # Embed the query
    emb = client.embeddings.create(
        model="text-embedding-3-small",
        input=query
    ).data[0].embedding

    # Query Pinecone
    res = index.query(
        vector=emb,
        top_k=top_k,
        include_metadata=True
    )

    # Collect chunk texts
    chunks = []
    for match in res.matches:
        text = match.metadata.get("text")
        if text:
            chunks.append(text)

    # Join into context block
    return "\n\n".join(chunks)