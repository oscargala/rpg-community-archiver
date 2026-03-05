import os
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import traceback
from llama_index.core import load_index_from_storage, StorageContext
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables
load_dotenv()

app = FastAPI()

# Define request model with temperature
class QueryRequest(BaseModel):
    query: str
    temperature: float = 0.7  # Default temperature

# Load the OpenAI API client
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# Load the LlamaIndex
def load_index():
    print("🛠️ Preloading the LlamaIndex...")
    storage_context = StorageContext.from_defaults(persist_dir=os.getenv("LLAMA_INDEX_PERSIST_DIR", "llama_index_storage"))
    index = load_index_from_storage(storage_context)
    print("✅ LlamaIndex successfully loaded!")
    return index.as_query_engine(similarity_top_k=4)

query_engine = load_index()

# Generate GPT-4 response with adjustable temperature
def generate_response_with_gpt4(context, user_query, temperature=0.7):
    prompt = f"Context:\n{context}\n\nQuestion: {user_query}\nAnswer:"
    try:
        response = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": os.getenv("SYSTEM_PROMPT", "You are a knowledgeable assistant that answers questions based on the provided context.")},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=temperature
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Error: {str(e)}"

@app.post("/query")
def handle_query(request: QueryRequest):
    query = request.query.strip()
    temperature = request.temperature

    if query_engine is None:
        raise HTTPException(status_code=500, detail="Index not loaded.")

    # Retrieve relevant context from the index
    retrieved_docs = query_engine.query(query)
    context = "\n".join([doc.text for doc in retrieved_docs.source_nodes])

    # Generate response with the specified temperature
    response = generate_response_with_gpt4(context, query, temperature)
    return {"response": response}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
