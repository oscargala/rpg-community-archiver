import streamlit as st
import requests

st.title("RAG Chat Interface")

# Initialize session state for chat history
if "history" not in st.session_state:
    st.session_state.history = []

# Slider to adjust the temperature
temperature = st.slider("Adjust model temperature (Lower = more deterministic, higher = more creative):", min_value=0.0, max_value=1.0, value=0.7, step=0.1)

# User query input
user_query = st.text_input("Ask a question about the indexed content:")

# Function to send a query to the FastAPI backend
def get_response_from_backend(query, temperature):
    try:
        response = requests.post(
            "http://localhost:8000/query",
            json={"query": query, "temperature": temperature}
        )
        response.raise_for_status()
        return response.json()["response"]
    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")
        return None

# Handle the query and display the response
if st.button("Submit") and user_query:
    with st.spinner("Generating response..."):
        response = get_response_from_backend(user_query, temperature)
        if response:
            st.session_state.history.append({"user": user_query, "bot": response})

# Display chat history
st.write("### Conversation History")
for chat in reversed(st.session_state.history):
    st.write(f"**You**: {chat['user']}")
    st.write(f"**Bot**: {chat['bot']}")
