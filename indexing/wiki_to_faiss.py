import os
import json
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings
from dotenv import load_dotenv

load_dotenv()

texts_file_path = os.getenv("WIKI_TEXTS_JSON", "texts.json")

print("Loading wiki text")
# Load text data from the saved JSON file
with open(texts_file_path, 'r', encoding='utf-8') as f:
    texts = json.load(f)

# Initialize the SentenceTransformer embeddings model
embeddings = SentenceTransformerEmbeddings(model_name='all-MiniLM-L6-v2')

print("Creating FAISS store")
faiss_store = FAISS.from_texts(texts=texts, embedding=embeddings)

# Save the FAISS index
faiss_store.save_local(os.getenv("WIKI_FAISS_INDEX", "wiki_faiss_index"))
print("FAISS index files saved successfully!")
