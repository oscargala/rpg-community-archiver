import os
from dotenv import load_dotenv

load_dotenv()

# Root directory containing category folders
root_directory = os.getenv("DISCORD_OUTPUT_DIR", "discord")
output_directory = os.getenv("DISCORD_COMBINED_DIR", "combined_files")
max_words_per_file = int(os.getenv("MAX_WORDS_PER_FILE", "500000"))

# Ensure the output directory exists
if not os.path.exists(output_directory):
    os.makedirs(output_directory)

def count_words(text):
    """Counts the number of words in a given text."""
    return len(text.split())

# Variables for tracking output
current_word_count = 0
combined_content = []
file_index = 1

def save_combined_file(combined_content, file_index):
    """Saves the combined content into a single output file."""
    output_file = os.path.join(output_directory, f"combined_{file_index}.txt")
    with open(output_file, "w", encoding="utf-8") as f:
        f.writelines(combined_content)
    print(f"Saved: {output_file}")

# Loop through all directories and files
for category_folder in os.listdir(root_directory):
    category_path = os.path.join(root_directory, category_folder)
    
    # Check if it's a directory
    if os.path.isdir(category_path):
        for txt_file in os.listdir(category_path):
            file_path = os.path.join(category_path, txt_file)
            
            # Process only .txt files
            if txt_file.endswith(".txt"):
                with open(file_path, "r", encoding="utf-8") as f:
                    file_content = f.readlines()
                
                # Count words in the current file
                file_word_count = count_words(" ".join(file_content))
                
                # Check if adding this file exceeds the limit
                if current_word_count + file_word_count > max_words_per_file:
                    # Save the current combined content
                    save_combined_file(combined_content, file_index)
                    
                    # Reset for the next output file
                    combined_content = []
                    current_word_count = 0
                    file_index += 1
                
                # Add the current file's content to the combined content
                combined_content.append(f"\n### {txt_file} ###\n")  # Optional: Add a header for the file
                combined_content.extend(file_content)
                current_word_count += file_word_count

# Save the last combined file if there's remaining content
if combined_content:
    save_combined_file(combined_content, file_index)
