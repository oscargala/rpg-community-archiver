import os
import traceback
import streamlit as st
from langchain_openai import ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain_community.embeddings import SentenceTransformerEmbeddings
from dotenv import load_dotenv

load_dotenv()

# Step 1: Load or create FAISS index

wiki_index = os.getenv("WIKI_FAISS_INDEX", "wiki_faiss_index")
posts_index = os.getenv("POSTS_FAISS_INDEX", "posts_faiss_index")

# Initialize the SentenceTransformer embeddings model
embeddings = SentenceTransformerEmbeddings(model_name='all-MiniLM-L6-v2')

faiss_store = FAISS.load_local(
    wiki_index, embeddings, allow_dangerous_deserialization=True
)
print("Loaded Wiki FAISS index from file.")

faiss_store_posts = FAISS.load_local(
    posts_index, embeddings, allow_dangerous_deserialization=True
)
print("Loaded Posts FAISS index from file.")

faiss_store.merge_from(faiss_store_posts)

# Extract unique metadata values for dropdowns
def get_unique_metadata_values(faiss_store, field):
    """Extract unique metadata values from the FAISS index."""
    unique_values = set()

    # Access documents using the docstore's keys
    for doc_id in faiss_store.docstore._dict.keys():
        doc = faiss_store.docstore.search(doc_id)
        if doc and field in doc.metadata:
            unique_values.add(doc.metadata[field])
    
    return sorted(unique_values)

# Get unique usernames and categories
unique_usernames = get_unique_metadata_values(faiss_store, "post_username")
unique_categories = get_unique_metadata_values(faiss_store, "category")
unique_forums = get_unique_metadata_values(faiss_store, "forum")

# Step 2: Set up the LangChain RetrievalQA chain
llm = ChatOpenAI(api_key=os.getenv("OPENAI_API_KEY"), model=os.getenv("OPENAI_MODEL", "gpt-4o-mini-2024-07-18"))
retriever = faiss_store.as_retriever()
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",
    retriever=faiss_store.as_retriever()
)

# Step 3: Create a Streamlit Chat UI
st.title("FAISS-Enhanced Chatbot")
st.write("Ask questions based on your indexed content.")

# Initialize session state to store chat history
if "history" not in st.session_state:
    st.session_state.history = []

# Add Streamlit select boxes for metadata filters
with st.expander("Filter Options"):
    selected_username = st.selectbox("Select Username", ["All"] + unique_usernames)
    selected_forum = st.selectbox("Select Forum", ["All"] + unique_forums)
    selected_category = st.selectbox("Select Sub-forum", ["All"] + unique_categories)

# Define metadata filters based on user input
metadata_filters = {}
if selected_username != "All":
    metadata_filters["post_username"] = selected_username
if selected_category != "All":
    metadata_filters["category"] = selected_category


# Chat input box
user_input = st.text_input("You:", "")

if user_input:
    try:
        # Update the retriever to use metadata filters
        retriever.search_kwargs = {"metadata": metadata_filters}
        # Generate answer using the RetrievalQA chain
        answer = qa_chain.run(user_input)
        st.session_state.history.append({"user": user_input, "bot": answer})
    except Exception as e:
        # Log the full traceback to understand the error
        st.error(f"Error: {str(e)}")
        st.write("Full Error Traceback:")
        st.write(traceback.format_exc())

# Display chat history
for chat in st.session_state.history:
    st.write(f"**You**: {chat['user']}")
    st.write(f"**Bot**: {chat['bot']}")
