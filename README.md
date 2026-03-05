# RPG Community Archiver

Built to preserve a decade of collaborative storytelling. Adaptable for any legacy MediaWiki, phpBB, or Discord community.

Scrape and index a legacy MediaWiki + phpBB community site and Discord server to make years of roleplaying content searchable via a conversational AI interface.

This project was built to preserve and search through a long-running RPG community's content spanning a MediaWiki wiki, a phpBB forum, and Discord channels. The original dataset is private -- this repo contains only the code.

## Current Status

The FAISS vector database with the Streamlit chatbot UI was the original search interface. As the content grew and more non-technical community members wanted access, all scraped content was exported and loaded into [NotebookLM](https://notebooklm.google.com/). NotebookLM's multimodal search and ease of use made it the better fit -- no infrastructure to maintain and anyone could query the archive without running a local stack. It is now the primary tool used to search through and interact with the archived content.

## Pipeline Overview

```
scraping/                          # Stage 1: Get the raw content
  scrape_wiki.py                   #   MediaWiki pages via mwclient API
  scrape_discord.py                #   Discord messages via bot
  parse_wiki_xml.js                #   MediaWiki XML export -> text files

indexing/                          # Stage 2: Build searchable indexes
  wiki_to_faiss.py                 #   Wiki text -> FAISS (local embeddings)
  forum_to_faiss.py                #   phpBB database -> FAISS (local embeddings)
  build_llamaindex.py              #   phpBB + wiki -> LlamaIndex (OpenAI embeddings)

chat/                              # Stage 3: Conversational search UI
  faiss_chat.py                    #   Streamlit chat with FAISS backend
  backend.py                       #   FastAPI backend with LlamaIndex
  frontend.py                      #   Streamlit frontend for the API

export/                            # Stage 4: Prepare files for NotebookLM
  combine_wiki_files.py            #   Merge wiki pages by category
  combine_discord_files.py         #   Merge Discord channels into batches
  combine_forum_topics.py          #   Batch forum topics into markdown files

training/                          # Optional: Fine-tune your own LLM
  generate_training.js             #   Wiki content -> Q&A pairs via GPT-3.5
  combine_training.js              #   Merge JSONL training files
  finetune.js                      #   Fine-tune on Replicate (Llama/GPT-J/Flan)
```

## How It Works

### Stage 1: Scraping & Extraction

- **MediaWiki** (`scraping/scrape_wiki.py`): Connects to a MediaWiki instance via `mwclient` and downloads all pages organized by category into text files.
- **MediaWiki XML** (`scraping/parse_wiki_xml.js`): Parses a MediaWiki XML export, splits pages into chunked text files (max 10,000 chars each), filters out redirects and meta pages.
- **phpBB Forum** (`indexing/forum_to_faiss.py`, `indexing/build_llamaindex.py`): Connects directly to a phpBB MySQL database, extracts posts with metadata (author, timestamp, category, topic), and cleans HTML/BBCode.
- **Discord** (`scraping/scrape_discord.py`): A Discord bot that scrapes message history from specified category channels and saves them as text files.

### Stage 2: Vector Indexing

Two approaches:

- **FAISS + SentenceTransformers** (`indexing/wiki_to_faiss.py`, `indexing/forum_to_faiss.py`): Uses `all-MiniLM-L6-v2` for local embeddings with LangChain's FAISS vectorstore. No API key needed for indexing.
- **LlamaIndex + OpenAI** (`indexing/build_llamaindex.py`): Uses OpenAI's `text-embedding-3-small` with LlamaIndex for richer document indexing with metadata.

### Stage 3: Chat Interface

- **FAISS Chat** (`chat/faiss_chat.py`): Streamlit app that loads and merges FAISS indexes, supports metadata filtering (by username, forum, sub-forum), and answers questions via LangChain's RetrievalQA + GPT.
- **LlamaIndex Chat** (`chat/backend.py` + `chat/frontend.py`): FastAPI backend that queries a LlamaIndex and generates responses with GPT-4, paired with a Streamlit frontend with adjustable temperature.

### Stage 4: Export for NotebookLM

Scripts to combine scraped text files into batches sized for upload to NotebookLM or similar tools.

### Optional: Fine-Tuning

Generate Q&A training data from wiki content and fine-tune an open-source LLM on Replicate.

## Adapting for Your Own Community

1. **MediaWiki**: Point `scrape_wiki.py` at your wiki's host, or export as XML and use `parse_wiki_xml.js`.
2. **phpBB**: Update database settings in `.env` and modify the `parent_ids` / `forums` list in `forum_to_faiss.py` or `build_llamaindex.py` to match your forum structure (check your `phpbb_forums` table for IDs).
3. **Discord**: Create a bot, add it to your server, set the token and category names in `.env`.
4. **Indexing**: Choose FAISS (local, free) or LlamaIndex (requires OpenAI API) based on your needs.
5. **Search**: Run the Streamlit chat UI or export combined files into NotebookLM.

## Setup

### Prerequisites

- Python 3.10+
- Node.js 18+ (for XML parsing and training scripts)
- MySQL/MariaDB (only if extracting from phpBB directly)

### Installation

```bash
git clone https://github.com/your-username/rpg-community-archiver.git
cd rpg-community-archiver

# Python dependencies
pip install streamlit langchain langchain-openai langchain-community faiss-cpu \
    sentence-transformers pymysql mwclient discord.py python-dotenv openai \
    llama-index llama-index-llms-openai llama-index-embeddings-openai \
    wordninja fastapi uvicorn

# Node dependencies (for XML parsing and training)
npm install

# Configure environment
cp .env.example .env
# Edit .env with your API keys and settings
```

### Running

```bash
# Scrape a MediaWiki instance
python scraping/scrape_wiki.py

# Parse a MediaWiki XML export
node scraping/parse_wiki_xml.js your-wiki-export.xml

# Scrape Discord channels
python scraping/scrape_discord.py

# Build FAISS indexes
python indexing/wiki_to_faiss.py
python indexing/forum_to_faiss.py

# Build LlamaIndex
python indexing/build_llamaindex.py

# Run FAISS chat UI
streamlit run chat/faiss_chat.py

# Run LlamaIndex chat (backend + frontend)
uvicorn chat.backend:app --host 0.0.0.0 --port 8000
streamlit run chat/frontend.py

# Combine files for NotebookLM
python export/combine_wiki_files.py
python export/combine_discord_files.py
python export/combine_forum_topics.py

# Generate training data and fine-tune (optional)
node training/generate_training.js
node training/combine_training.js output.jsonl
node training/finetune.js
```

## License

MIT
