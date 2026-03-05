import os

def combine_text_files(input_folder, output_folder):
    """
    Combines all text files in each subfolder of the given input folder
    into a single text file named after the subfolder.

    :param input_folder: The root folder containing subfolders with text files.
    :param output_folder: The folder where combined text files will be saved.
    """
    # Ensure the output folder exists
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # Loop through each subfolder in the input folder
    for subfolder_name in os.listdir(input_folder):
        subfolder_path = os.path.join(input_folder, subfolder_name)

        # Only process directories
        if os.path.isdir(subfolder_path):
            combined_content = []

            # Combine all text files in the subfolder
            for file_name in os.listdir(subfolder_path):
                file_path = os.path.join(subfolder_path, file_name)

                # Process only .txt files
                if file_name.endswith(".txt"):
                    with open(file_path, "r", encoding="utf-8") as file:
                        combined_content.append(file.read())

            # Write the combined content to a new file named after the subfolder
            output_file_path = os.path.join(output_folder, f"{subfolder_name}.txt")
            with open(output_file_path, "w", encoding="utf-8") as output_file:
                output_file.write("\n\n".join(combined_content))

            print(f"Combined files in '{subfolder_name}' into '{output_file_path}'")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    # Define input and output folders
    INPUT_FOLDER = os.getenv("WIKI_OUTPUT_DIR", "pages")
    OUTPUT_FOLDER = os.getenv("WIKI_COMBINED_DIR", "combined_pages")

    # Combine text files
    combine_text_files(INPUT_FOLDER, OUTPUT_FOLDER)
