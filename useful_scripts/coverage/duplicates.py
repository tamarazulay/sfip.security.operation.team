import os
import hashlib
import csv
import shutil
import sys

def hash_folder(path):
    sha = hashlib.sha256()
    for root, dirs, files in sorted(os.walk(path)):
        for name in sorted(files):
            filepath = os.path.join(root, name)
            try:
                with open(filepath, 'rb') as f:
                    while True:
                        chunk = f.read(8192)
                        if not chunk:
                            break
                        sha.update(chunk)
                rel_path = os.path.relpath(filepath, path)
                sha.update(rel_path.encode())
            except Exception as e:
                print(f"\n❌ Error reading {filepath}: {e}")
    return sha.hexdigest()

def find_duplicate_folders(base_dir, csv_path):
    hashes = {}
    results = []
    duplicates_to_delete = []

    all_folders = sorted([
        name for name in os.listdir(base_dir)
        if os.path.isdir(os.path.join(base_dir, name)) and "coverage_test_" in name
    ])
    total_folders = len(all_folders)

    for i, name in enumerate(all_folders, start=1):
        full_path = os.path.join(base_dir, name)
        print(f"\r🔄 Processing: {name} ({i}/{total_folders})", end="", flush=True)

        folder_hash = hash_folder(full_path)
        if folder_hash in hashes:
            original = hashes[folder_hash]
            results.append((name, "Duplicate", original))
            duplicates_to_delete.append(full_path)
        else:
            hashes[folder_hash] = name
            results.append((name, "Unique", ""))

    print("\r✅ Processing complete.                              ")

    # Write CSV
    with open(csv_path, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Folder Name", "Status", "Original Folder"])
        writer.writerows(results)

    abs_path = os.path.abspath(base_dir)
    unique_count = len(hashes)
    duplicate_count = len(duplicates_to_delete)

    print("\n📊 Summary:")
    print(f"📂 Checked folder: {abs_path}")
    print(f"➡️  Total folders processed: {total_folders}")
    print(f"✅ Unique folders: {unique_count}")
    print(f"❌ Duplicate folders: {duplicate_count}")
    print(f"\n📄 CSV written to: {csv_path}")

    # Automatically delete duplicates
    if duplicates_to_delete:
        for i, folder in enumerate(duplicates_to_delete, start=1):
            try:
                print(f"\r🧹 Deleting: {os.path.basename(folder)} ({i}/{duplicate_count})", end="", flush=True)
                shutil.rmtree(folder)
            except Exception as e:
                print(f"\n❌ Failed to delete {folder}: {e}")
        print("\r✅ All duplicate folders deleted.                     ")

    print()

if __name__ == "__main__":
    # Get target directory from argument or use current
    if len(sys.argv) > 1:
        base_directory = sys.argv[1]
        if not os.path.isdir(base_directory):
            print(f"❌ Error: '{base_directory}' is not a valid directory.")
            sys.exit(1)
    else:
        base_directory = "."

    csv_output_file = os.path.join(base_directory, "duplicate_folders.csv")
    find_duplicate_folders(base_directory, csv_output_file)
