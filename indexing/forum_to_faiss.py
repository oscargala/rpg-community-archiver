import os
import pymysql
import re
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import SentenceTransformerEmbeddings
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

index_file_name = os.getenv("POSTS_FAISS_INDEX", "posts_faiss_index")

# Configure your forum sections here. Each entry needs:
#   forum_name:  A label for this section of the forum
#   parent_ids:  Comma-separated phpbb_forums.parent_id values that contain the sub-forums you want to index
# You can find these IDs by querying: SELECT forum_id, forum_name, parent_id FROM phpbb_forums
forums = [
    {"forum_name": "Example Section", "parent_ids": "1,2,3"},
]

def preprocess_text(text):
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Replace multiple spaces/newlines with a single space
    text = re.sub(r'\s+', ' ', text)
    # Remove special characters (optional)
    text = re.sub(r'[^\w\s,.!?]', '', text)
    # Normalize text to lowercase
    text = text.lower().strip()
    return text

def extract_forum_data_to_documents(documents,forum):

    forum_name = forum['forum_name']
    parent_ids = forum['parent_ids']

    # Connect to your database
    connection = pymysql.connect(
        host=os.getenv("PHPBB_DB_HOST", "localhost"),
        user=os.getenv("PHPBB_DB_USER", "root"),
        password=os.getenv("PHPBB_DB_PASSWORD"),
        db=os.getenv("PHPBB_DB_NAME", "board"),
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )
    try:
        with connection.cursor() as cursor:
            # Fetch all categories
            # Convert the list to a format suitable for the SQL query
            # Add forum_id exclusions if needed: AND forum_id NOT IN (...)
            cursor.execute("SELECT forum_id, forum_name FROM phpbb_forums WHERE parent_id IN (%s)",(parent_ids))
            categories = cursor.fetchall()

            for category in categories:
                # Fetch all threads in the current category
                cursor.execute("""
                    SELECT topic_id, topic_title FROM phpbb_topics WHERE forum_id = %s
                """, (category['forum_id'],))
                threads = cursor.fetchall()

                for thread in threads:  
                    forum_label = os.getenv('FORUM_NAME', 'Forum')
                    thread_content = f"Forum: {forum_label}\nCategory: {category['forum_name']}\nTopic: {thread['topic_title']}\n\n"
                    # Fetch all posts in the current thread
                    cursor.execute("""
                        SELECT post_id, post_text, post_time, post_username
                        FROM phpbb_posts 
                        WHERE topic_id = %s 
                        ORDER BY post_time
                    """, (thread['topic_id'],))
                    posts = cursor.fetchall()
            
                    for post in posts:
                        formatted_date = datetime.fromtimestamp(post['post_time']).strftime('%Y-%m-%d %H:%M:%S')
                        post_content = f"Posted by: {post['post_username']}\nPosted on: {formatted_date}\n\n"
                        document = Document(
                            page_content = f"{thread_content}{post_content}{preprocess_text(post['post_text'])}",
                            metadata={
                                "forum": forum_name,
                                "category": category['forum_name'],
                                "topic_title": thread['topic_title'],
                                "post_id": post['post_id'],
                                "post_time": post['post_time'],
                                "post_username": post['post_username']
                            }
                        )
                        documents.append(document)
                       


    finally:
        connection.close()

    return documents

# Usage
documents = []

for forum in forums:
    print(f"Processing {forum['forum_name']}")
    documents = extract_forum_data_to_documents(documents,forum)
    print(f"Extracted {len(documents)} documents!")

# Initialize the SentenceTransformer embeddings model
embeddings = SentenceTransformerEmbeddings(model_name='all-MiniLM-L6-v2')

faiss_store = FAISS.from_documents(documents, embeddings)

# Save the FAISS index
faiss_store.save_local(index_file_name)
print("FAISS index files saved successfully!")
