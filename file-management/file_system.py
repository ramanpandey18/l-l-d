from abc import ABC, abstractmethod


# Base class
class FileSystemItem(ABC):
    def __init__(self, name):
        self.name = name
        self.parent = None

    def rename(self, new_name):
        self.name = new_name

    @abstractmethod
    def get_size(self) -> int: ...


# File class
class File(FileSystemItem):
    def __init__(self, name, content=""):
        super().__init__(name)
        self.content = content

    def get_size(self) -> int:
        return len(self.content)


# Directory class
class Directory(FileSystemItem):
    def __init__(self, name):
        super().__init__(name)
        self.children = []

    def add(self, item):
        item.parent = self
        self.children.append(item)

    def remove(self, item):
        self.children.remove(item)
        item.parent = None

    def get_size(self) -> int:
        return sum(child.get_size() for child in self.children)

    def list_items(self):
        return [child.name for child in self.children]


# FileSystem class
class FileSystem:
    def __init__(self):
        self.root = Directory("root")

    def create_file(self, directory, name, content=""):
        file = File(name, content)
        directory.add(file)
        return file

    def create_directory(self, parent, name):
        directory = Directory(name)
        parent.add(directory)
        return directory

    def delete(self, item):
        if item.parent is None:
            raise ValueError("Cannot delete root")

        item.parent.remove(item)

    def rename(self, item, new_name):
        item.rename(new_name)

    def move(self, item, destination):
        if item.parent is None:
            raise ValueError("Cannot move root")

        if item is destination:
            raise ValueError("Cannot move an item into itself")

        if isinstance(item, Directory):
            current = destination
            while current is not None:
                if current is item:
                    raise ValueError("Cannot move directory into its descendant")
                current = current.parent

        item.parent.remove(item)
        destination.add(item)

    def search(self, directory, name):
        results = []

        for item in directory.children:
            if item.name == name:
                results.append(item)

            if isinstance(item, Directory):
                results.extend(self.search(item, name))

        return results


# -------------------------
# Usage
# -------------------------

fs = FileSystem()

root = fs.root

# Create directories
documents = fs.create_directory(root, "Documents")
images = fs.create_directory(root, "Images")

# Create files
file1 = fs.create_file(documents, "resume.pdf", "My Resume")
file2 = fs.create_file(documents, "notes.txt", "Python LLD Notes")

# List files
print(documents.list_items())

# File size
print(file1.get_size())

# Rename
fs.rename(file1, "updated_resume.pdf")

# Move file
fs.move(file2, images)

print("Documents:", documents.list_items())
print("Images:", images.list_items())

# Search
results = fs.search(root, "updated_resume.pdf")
print("Search:", [item.name for item in results])

# Delete
fs.delete(file1)

print("Documents:", documents.list_items())

# Directory size
print("Root size:", root.get_size())
