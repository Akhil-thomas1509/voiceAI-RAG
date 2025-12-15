from openai import OpenAI
from app.retrieve import retrieve_context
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

SYSTEM_PROMPT = """You are a helpful assistant.
Answer the user's question using ONLY the provided context.
If the answer is not in the context, say you do not know.
Do not hallucinate.
"""

def answer_with_context(query: str) -> str:
    context = retrieve_context(query)

    if not context.strip():
        return "I do not know."

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}
        ],
        temperature=0.2,
    )

    return response.choices[0].message.content.strip()