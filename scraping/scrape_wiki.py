import mwclient
import os
from dotenv import load_dotenv

load_dotenv()

def save_wikipedia_pages_by_category(wiki_url, output_dir, protocol='http'):
    """
    Saves all pages from a Wikipedia-like site to .txt files, organized by category.
    Pages without categories are saved in a 'Uncategorized' folder.

    :param wiki_url: Base URL of the wiki site (e.g., 'wiki.example.com').
    :param output_dir: Directory to save the .txt files.
    :param protocol: Protocol to use ('http' or 'https'). Default is 'http'.
    """
    # Connect to the Wiki site
    site = mwclient.Site((protocol, wiki_url), path='/wiki/')

    # Ensure the output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Track processed pages to avoid duplication
    processed_pages = set()

    # Iterate over all categories
    for category in site.allpages(namespace=14):  # Namespace 14 corresponds to categories
        category_name = category.name.replace("Category:", "").replace("/", "_")  # Remove "Category:" prefix and sanitize
        category_folder = os.path.join(output_dir, category_name)

        # Create a folder for the category
        if not os.path.exists(category_folder):
            os.makedirs(category_folder)

        print(f"Processing category: {category_name}")

        # Fetch pages under the category
        for page in category.members():
            if page.name in processed_pages:  # Avoid duplicates
                continue

            # Skip redirect pages
            if page.redirect:
                print(f"Skipping redirect: {page.name}")
                continue

            # Fetch page content
            try:
                content = page.text()
                page_title = page.name.replace("/", "_")  # Sanitize page title

                # Add category and page title to the top of the page content
                full_content = f"Category: {category_name}\nPage Title: {page_title}\n\n{content}"

                # Save the content to a .txt file
                file_path = os.path.join(category_folder, f"{page_title}.txt")
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(full_content)

                processed_pages.add(page.name)
                print(f"Saved page: {page_title} under category: {category_name}")
            except Exception as e:
                print(f"Error saving page {page.name}: {e}")

    # Handle pages without categories
    uncategorized_folder = os.path.join(output_dir, "Uncategorized")
    if not os.path.exists(uncategorized_folder):
        os.makedirs(uncategorized_folder)

    print("Processing uncategorized pages...")
    for page in site.allpages():
        if page.name in processed_pages:  # Avoid duplicates
            continue

        # Skip redirect pages
        if page.redirect:
            print(f"Skipping redirect: {page.name}")
            continue

        # Fetch page content
        try:
            content = page.text()
            page_title = page.name.replace("/", "_")  # Sanitize page title

            # Add page title to the top of the page content
            full_content = f"Category: Uncategorized\nPage Title: {page_title}\n\n{content}"

            # Save the content to a .txt file
            file_path = os.path.join(uncategorized_folder, f"{page_title}.txt")
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(full_content)

            processed_pages.add(page.name)
            print(f"Saved uncategorized page: {page_title}")
        except Exception as e:
            print(f"Error saving uncategorized page {page.name}: {e}")

if __name__ == "__main__":
    # Define the wiki site and output directory
    WIKI_URL = os.getenv("WIKI_URL", "your-wiki-host")  # Your wiki's domain or IP
    WIKI_PROTOCOL = os.getenv("WIKI_PROTOCOL", "http")
    OUTPUT_DIR = os.getenv("WIKI_OUTPUT_DIR", "pages")

    # Save all pages by category
    save_wikipedia_pages_by_category(WIKI_URL, OUTPUT_DIR, protocol=WIKI_PROTOCOL)
