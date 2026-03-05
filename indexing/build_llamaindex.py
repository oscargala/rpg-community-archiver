import os
import pymysql
import re
from llama_index.core import SimpleDirectoryReader, GPTVectorStoreIndex, Document, Settings, VectorStoreIndex
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from datetime import datetime
import wordninja
import re
import openai
import html
from dotenv import load_dotenv


# Load environment variables
load_dotenv()

# Initialize OpenAI API key
openai.api_key = os.environ.get("OPENAI_API_KEY")

def correct_compound_words(text):
    # Patterns to detect contractions, possessives, section markers, and wiki links
    contraction_pattern = re.compile(r"\b(?:\w+'[a-zA-Z]+|\w+’[a-zA-Z]+)\b")
    possessive_pattern = re.compile(r"\b\w+'\b")
    section_pattern = re.compile(r"(==[^=]+==)")
    link_pattern = re.compile(r"\[\[[^\]]+\]\]")

    # Split the text into paragraphs
    paragraphs = text.split('\n')
    corrected_paragraphs = []
    
    for paragraph in paragraphs:
        if not paragraph.strip():
            corrected_paragraphs.append("")
            continue

        # Pre-process to preserve special sections and wiki links
        special_tokens = re.findall(section_pattern, paragraph) + re.findall(link_pattern, paragraph)
        preserved_tokens = {token: token for token in special_tokens}

        # Tokenize the paragraph while preserving special markers and possessives
        tokens = re.findall(r"(==[^=]+==|\[\[[^\]]+\]\]|\b\w+'[a-zA-Z]*\b|\b\w+'\b|\w+|[^\w\s])", paragraph)
        corrected_tokens = []
        
        for token in tokens:
            # Check if the token is a special section or wiki link, preserve it as is
            if token in preserved_tokens:
                corrected_tokens.append(token)
            # Preserve contractions like "She's" or "don't"
            elif contraction_pattern.match(token):
                corrected_tokens.append(token)
            # Preserve possessive forms like "parents'"
            elif possessive_pattern.match(token):
                corrected_tokens.append(token)
            # Ignore words starting with a capital letter
            elif token[0].isupper():
                corrected_tokens.append(token)
            # Apply wordninja for compound words
            elif token.isalpha():
                split_words = wordninja.split(token)
                corrected_word = " ".join(split_words)
                corrected_tokens.append(corrected_word)
            else:
                corrected_tokens.append(token)

        # Join tokens while preserving spaces correctly around possessives
        corrected_paragraph = []
        for i, token in enumerate(corrected_tokens):
            # If the previous token ends with an apostrophe and the current token is a word, add a space after the apostrophe
            if i > 0 and corrected_tokens[i - 1].endswith("'") and token.isalpha():
                corrected_paragraph[-1] = "'"
                token = " " + token
                corrected_paragraph[-1] += token
            else:
                corrected_paragraph.append(" " + token if corrected_paragraph else token)

        # Fix spacing before punctuation
        corrected_paragraph = "".join(corrected_paragraph)
        corrected_paragraph = re.sub(r'\s+([.,!?;])', r'\1', corrected_paragraph)
        corrected_paragraphs.append(corrected_paragraph)

    # Join the corrected paragraphs back into the text with original paragraph breaks
    corrected_text = "\n".join(corrected_paragraphs)
    return corrected_text

def preprocess_text(text):
    text = html.unescape(text)
    # Remove tags like [i:3fhdxid2] and [i]
    text = re.sub(r'\[\w+:[^\]]+\]', '', text)
    text = re.sub(r'\[\w+\]', '', text)
    # Remove closing tags like [/i:3fhdxid2] and [/i]
    text = re.sub(r'\[/\w+:[^\]]+\]', '', text)
    text = re.sub(r'\[/\w+\]', '', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Remove HTML tags like <hr>
    text = re.sub(r'<[^>]+>', '', text)
    # Remove HTML entities like &lt;hr&gt;
    text = re.sub(r'&lt;[^&]+&gt;', '', text)
    #text = correct_compound_words(text)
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
                    forum_base_url = os.getenv('PHPBB_BASE_URL', 'https://your-forum.example.com')
                    forum_label = os.getenv('FORUM_NAME', 'Forum')
                    thread_content = f"Forum: {forum_label}\nCategory: {preprocess_text(category['forum_name'])}\nTopic: {preprocess_text(thread['topic_title'])}\nLink:{forum_base_url}/viewtopic.php?t={thread['topic_id']}\n\n"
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
                        text = f"{thread_content}{post_content}{preprocess_text(post['post_text'])}\n\n"
                        document = Document(
                            text = text,
                            metadata={
                                "forum": forum_name,
                                "category": category['forum_name'],
                                "topic_title": thread['topic_title'],
                                "topic_id": thread['topic_id'],
                                "post_id": post['post_id'],
                                "posted_by": post['post_username'],
                                "post_timestamp": post['post_time']
                            }
                        )
                        documents.append(document)    
                       


    finally:
        connection.close()

    return documents

# Load wiki documents from the pages folder
documents = SimpleDirectoryReader(os.getenv("WIKI_OUTPUT_DIR", "pages")).load_data()
for document in documents:
    document.text = preprocess_text(document.text)
    document.metadata ={
                                "forum": "Wiki",
                                "category": "Wiki",
                                "topic_title": "Wiki",
                                "topic_id": 0
                            }

# Configure your forum sections here. Each entry needs:
#   forum_name:  A label for this section of the forum
#   parent_ids:  Comma-separated phpbb_forums.parent_id values
# Find IDs by querying: SELECT forum_id, forum_name, parent_id FROM phpbb_forums
forums = [
    {"forum_name": "Example Section", "parent_ids": "1,2,3"},
]

for forum in forums:
    print(f"Processing {forum['forum_name']}")
    documents = extract_forum_data_to_documents(documents,forum)
    print(f"Extracted {len(documents)} documents!")

embed_model = OpenAIEmbedding(
    model="text-embedding-3-small"
)

Settings.embed_model = embed_model
Settings.context_window = 4096  # Smaller context as individual posts are shorter
Settings.num_output = 512  # Adjust for concise answers
Settings.chunk_size = 1000  # Posts are smaller, keep chunks concise
Settings.chunk_overlap = 100  # Maintain continuity across short chunks
Settings.temperature=0.7

index = VectorStoreIndex.from_documents(documents,show_progress=True)

# Save the index for future use
index.storage_context.persist(persist_dir=os.getenv("LLAMA_INDEX_PERSIST_DIR", "llama_index_storage"))
