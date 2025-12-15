from app.vectorstore import index

# dummy vector (1536 dims)
vec = [0.001] * 1536

index.upsert(
    vectors=[
        {
            "id": "smoke-test",
            "values": vec,
            "metadata": {"source": "test"}
        }
    ]
)

res = index.query(
    vector=vec,
    top_k=1,
    include_metadata=True
)

print(res)