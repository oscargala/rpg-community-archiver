import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SOURCE_DIR = os.getenv("FORUM_TOPICS_DIR", "topics")
OUTPUT_DIR = os.getenv("FORUM_BATCHES_DIR", "forum_batches")
FILES_PER_BATCH = int(os.getenv("FILES_PER_BATCH", "50"))
FORUM_DOMAIN = os.getenv("FORUM_DOMAIN", "your-forum.example.com")

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

all_files = sorted([f for f in os.listdir(SOURCE_DIR) if f.endswith('.txt')])
total_files = len(all_files)

for i in range(0, total_files, FILES_PER_BATCH):
    batch_num = (i // FILES_PER_BATCH) + 1
    batch_files = all_files[i:i + FILES_PER_BATCH]
    output_filename = os.path.join(OUTPUT_DIR, f"forum_archive_batch_{batch_num:03}.md")
    
    with open(output_filename, 'w', encoding='utf-8', errors='ignore') as outfile:
        for filename in batch_files:
            file_path = os.path.join(SOURCE_DIR, filename)
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as infile:
                content = infile.read().strip()
                if content: # Prevent "index out of range" by skipping empty files
                    outfile.write(f"\n\n--- SOURCE TOPIC: {filename} ---\n")
                    outfile.write(f"URL: https://{FORUM_DOMAIN}/viewtopic.php?f={filename[:-4]}\n")
                    outfile.write(content)
                    outfile.write("\n--- END TOPIC ---\n")

print(f"Success! Combined {total_files} files into {batch_num} batches in {OUTPUT_DIR}")
