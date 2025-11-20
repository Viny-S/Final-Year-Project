import os

EXCLUDE_DIRS = {'project'}
OUTPUT_FILE = 'folder_structure.txt'

def print_tree(start_path='.', prefix=''):
    lines = []
    for item in sorted(os.listdir(start_path)):
        if item in EXCLUDE_DIRS:
            continue
        path = os.path.join(start_path, item)
        if os.path.isdir(path):
            lines.append(f"{prefix}+-- {item}/")
            lines.extend(print_tree(path, prefix + "|   "))
        else:
            lines.append(f"{prefix}|-- {item}")
    return lines

if __name__ == "__main__":
    tree_output = print_tree()
    with open(OUTPUT_FILE, 'w') as f:
        f.write('\n'.join(tree_output))
    print(f"✅ Folder tree written to '{OUTPUT_FILE}' (excluding '{', '.join(EXCLUDE_DIRS)}')")
