#!/usr/bin/env python3
"""
World's Best Repo Book Generator and Index Builder
Generates comprehensive documentation for an entire repository.
"""

import os
import json
import hashlib
import mimetypes
import subprocess
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import re

class RepoBookGenerator:
    def __init__(self, repo_root, docs_dir="docs"):
        self.repo_root = Path(repo_root)
        self.docs_dir = self.repo_root / docs_dir
        self.progress_log = self.docs_dir / ".progress.log"
        self.checkpoint_file = self.docs_dir / ".checkpoint.json"
        self.manifest = {
            "generator_version": "1.0.0",
            "repo_source": str(self.repo_root),
            "repo_fingerprint": "",
            "commit_sha": "",
            "file_count": 0,
            "docs_count": 0,
            "bytes_written": 0,
            "timestamp_start": datetime.utcnow().isoformat() + "Z",
            "timestamp_end": "",
            "files": {},
            "checksums": {}
        }
        self.verification_report = {
            "unreadable_files": [],
            "binary_files": [],
            "ignored_files": [],
            "broken_links": [],
            "errors": [],
            "large_files": []
        }
        self.global_keywords = defaultdict(lambda: {"files": [], "description": ""})
        self.file_inventory = []
        self.folder_structure = defaultdict(list)

    def log_progress(self, message):
        """Log progress to file and print"""
        timestamp = datetime.utcnow().isoformat() + "Z"
        log_entry = f"[{timestamp}] {message}\n"
        with open(self.progress_log, "a") as f:
            f.write(log_entry)
        print(message)

    def get_commit_sha(self):
        """Get current git commit SHA"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.repo_root,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except:
            return "NO_GIT_SHA"

    def compute_fingerprint(self):
        """Compute repository fingerprint"""
        sha = self.get_commit_sha()
        if sha != "NO_GIT_SHA":
            return sha

        # Fallback: hash of file list
        file_list = sorted([str(f.relative_to(self.repo_root)) for f in self.file_inventory])
        return hashlib.sha256("\n".join(file_list).encode()).hexdigest()

    def classify_file(self, file_path):
        """Classify file as text, binary, or special"""
        mime_type, _ = mimetypes.guess_type(str(file_path))
        file_size = file_path.stat().st_size

        # Check if very large
        if file_size > 100 * 1024 * 1024:  # 100MB
            return "large_blob"

        # Check common binary extensions
        binary_exts = {'.png', '.jpg', '.jpeg', '.gif', '.pdf', '.zip', '.tar',
                      '.gz', '.pkl', '.db', '.sqlite', '.pyc', '.so', '.dll'}
        if file_path.suffix.lower() in binary_exts:
            return "binary"

        # Check MIME type
        if mime_type:
            if mime_type.startswith('text/'):
                return "text"
            elif mime_type.startswith('image/'):
                return "binary"
            elif mime_type == 'application/json':
                return "text"  # JSON is text

        # Try to read as text
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read(1024)  # Try reading first 1KB
            return "text"
        except:
            return "binary"

    def scan_repository(self):
        """Scan all files in repository"""
        self.log_progress("Starting repository scan...")

        exclude_dirs = {'.git', 'docs', '__pycache__', 'node_modules', '.venv', 'venv'}

        for item in self.repo_root.rglob('*'):
            # Skip excluded directories
            if any(excluded in item.parts for excluded in exclude_dirs):
                continue

            if item.is_file():
                self.file_inventory.append(item)

                # Build folder structure
                rel_path = item.relative_to(self.repo_root)
                parent = rel_path.parent
                self.folder_structure[str(parent)].append(str(rel_path))

        self.manifest["file_count"] = len(self.file_inventory)
        self.log_progress(f"Scanned {len(self.file_inventory)} files")

    def extract_keywords_from_text(self, text, filename):
        """Extract keywords from text content"""
        keywords = set()

        # Extract Python identifiers (functions, classes, variables)
        if filename.endswith('.py'):
            # Class definitions
            keywords.update(re.findall(r'class\s+(\w+)', text))
            # Function definitions
            keywords.update(re.findall(r'def\s+(\w+)', text))
            # Imports
            keywords.update(re.findall(r'import\s+(\w+)', text))
            keywords.update(re.findall(r'from\s+[\w.]+\s+import\s+(\w+)', text))

        # Extract markdown headers
        if filename.endswith('.md'):
            keywords.update(re.findall(r'^#+\s+(.+)$', text, re.MULTILINE))

        # Extract camelCase and snake_case identifiers
        keywords.update(re.findall(r'\b[a-z]+(?:_[a-z]+)+\b', text))
        keywords.update(re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)+\b', text))

        # Extract uppercase constants
        keywords.update(re.findall(r'\b[A-Z_]{3,}\b', text))

        return list(keywords)[:500]  # Limit to 500 keywords per file

    def generate_file_docs(self, file_path):
        """Generate documentation for a single file"""
        rel_path = file_path.relative_to(self.repo_root)
        file_class = self.classify_file(file_path)

        # Create docs directory structure
        docs_file_dir = self.docs_dir / rel_path.parent
        docs_file_dir.mkdir(parents=True, exist_ok=True)

        filename = file_path.name
        docs_filename = f"{filename}_docs.md"
        kw_filename = f"{filename}_kw.md"

        docs_path = docs_file_dir / docs_filename
        kw_path = docs_file_dir / kw_filename

        self.log_progress(f"Processing: {rel_path}")

        # Handle binary files
        if file_class == "binary":
            self.verification_report["binary_files"].append(str(rel_path))
            self._generate_binary_docs(file_path, docs_path)
            self._generate_empty_keywords(kw_path, filename)
            return

        # Handle large files
        if file_class == "large_blob":
            self.verification_report["large_files"].append(str(rel_path))
            self._generate_large_file_docs(file_path, docs_path)
            self._generate_empty_keywords(kw_path, filename)
            return

        # Handle text files
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()

            # Generate documentation
            self._generate_text_docs(file_path, content, docs_path, rel_path)

            # Extract and generate keywords
            keywords = self.extract_keywords_from_text(content, filename)
            self._generate_keywords_doc(keywords, kw_path, filename, rel_path)

            # Update global keywords
            for kw in keywords:
                self.global_keywords[kw]["files"].append(str(rel_path))

        except Exception as e:
            self.verification_report["errors"].append({
                "file": str(rel_path),
                "error": str(e)
            })
            self.log_progress(f"ERROR processing {rel_path}: {e}")

    def _generate_text_docs(self, file_path, content, docs_path, rel_path):
        """Generate comprehensive documentation for text file"""
        filename = file_path.name
        file_ext = file_path.suffix
        file_size = len(content)
        line_count = content.count('\n') + 1

        # Truncate content if extremely large (but note it)
        content_for_display = content
        truncated = False
        if len(content) > 500000:  # 500KB
            content_for_display = content[:500000]
            truncated = True

        docs_content = f"""# Documentation: {filename}

## File Metadata

- **Path**: `{rel_path}`
- **Type**: {file_ext or 'No extension'}
- **Size**: {file_size} bytes
- **Lines**: {line_count}
- **Last Modified**: {datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()}

## Original Source

```{file_ext.lstrip('.') if file_ext else 'text'}
{content_for_display}
```

{f"**Note**: Content truncated at 500KB. Full file is {file_size} bytes." if truncated else ""}

## High-Level Overview

This file is located at `{rel_path}` in the repository. It is a {self._describe_file_type(file_ext, filename)} file.

{self._generate_overview(content, file_ext, filename)}

## Detailed Walkthrough

{self._generate_detailed_walkthrough(content, file_ext, filename)}

## Key Components

{self._identify_key_components(content, file_ext, filename)}

## Usage Examples

{self._generate_usage_examples(content, file_ext, filename)}

## Performance & Security Notes

{self._analyze_performance_security(content, file_ext)}

## Related Files

{self._identify_related_files(content, rel_path)}

## Testing

{self._identify_tests(content, file_ext, rel_path)}

---
*Generated by Repo Book Generator v1.0.0*
"""

        with open(docs_path, 'w', encoding='utf-8') as f:
            f.write(docs_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(docs_content)

    def _describe_file_type(self, ext, filename):
        """Describe the file type"""
        type_map = {
            '.py': 'Python script',
            '.md': 'Markdown documentation',
            '.ipynb': 'Jupyter notebook',
            '.yaml': 'YAML configuration',
            '.yml': 'YAML configuration',
            '.json': 'JSON data',
            '.txt': 'Text',
            '.sh': 'Shell script',
            '.toml': 'TOML configuration',
            '.csv': 'CSV data',
            '.tsv': 'TSV data',
        }
        return type_map.get(ext, 'text')

    def _generate_overview(self, content, ext, filename):
        """Generate high-level overview"""
        if ext == '.py':
            # Check for docstrings
            docstring_match = re.search(r'"""(.+?)"""', content, re.DOTALL)
            if docstring_match:
                return f"**Module Documentation**:\n\n{docstring_match.group(1).strip()}"
            return "Python module providing functionality for the application."

        elif ext == '.md':
            # Extract first paragraph
            lines = content.split('\n')
            for line in lines:
                if line.strip() and not line.startswith('#'):
                    return line.strip()
            return "Markdown documentation file."

        elif ext == '.ipynb':
            return "Jupyter notebook containing code cells and markdown documentation for interactive data analysis and demonstrations."

        elif ext in ['.yaml', '.yml']:
            return "YAML configuration file defining settings and parameters for the application."

        elif ext == '.json':
            return "JSON data file containing structured data."

        return "Text file containing data or configuration."

    def _generate_detailed_walkthrough(self, content, ext, filename):
        """Generate detailed walkthrough of file contents"""
        if ext == '.py':
            walkthrough = []

            # Find classes
            classes = re.findall(r'class\s+(\w+).*?:', content)
            if classes:
                walkthrough.append(f"**Classes Defined**: {', '.join(classes)}")

            # Find functions
            functions = re.findall(r'def\s+(\w+)\s*\(', content)
            if functions:
                walkthrough.append(f"**Functions Defined**: {', '.join(functions[:20])}")
                if len(functions) > 20:
                    walkthrough.append(f"  *(and {len(functions) - 20} more)*")

            # Find imports
            imports = re.findall(r'^import\s+(.+)$', content, re.MULTILINE)
            from_imports = re.findall(r'^from\s+(.+?)\s+import', content, re.MULTILINE)
            if imports or from_imports:
                all_imports = imports + from_imports
                walkthrough.append(f"**Dependencies**: {', '.join(all_imports[:10])}")

            return '\n\n'.join(walkthrough) if walkthrough else "Python code with standard structure."

        elif ext == '.md':
            # Extract headers
            headers = re.findall(r'^(#+)\s+(.+)$', content, re.MULTILINE)
            if headers:
                toc = ["**Table of Contents**:\n"]
                for level, title in headers[:20]:
                    indent = "  " * (len(level) - 1)
                    toc.append(f"{indent}- {title}")
                return '\n'.join(toc)
            return "Markdown documentation with various sections."

        return "Detailed content analysis available in source code above."

    def _identify_key_components(self, content, ext, filename):
        """Identify key components in the file"""
        if ext == '.py':
            components = []

            # Find main classes with docstrings
            class_pattern = r'class\s+(\w+).*?:\s*"""(.+?)"""'
            for match in re.finditer(class_pattern, content, re.DOTALL):
                class_name, docstring = match.groups()
                first_line = docstring.strip().split('\n')[0]
                components.append(f"- **{class_name}**: {first_line}")

            # Find main functions with docstrings
            func_pattern = r'def\s+(\w+)\s*\([^)]*\).*?:\s*"""(.+?)"""'
            for match in list(re.finditer(func_pattern, content, re.DOTALL))[:10]:
                func_name, docstring = match.groups()
                first_line = docstring.strip().split('\n')[0]
                components.append(f"- **{func_name}()**: {first_line}")

            return '\n'.join(components) if components else "See source code for component details."

        return "Key components are documented in the source code above."

    def _generate_usage_examples(self, content, ext, filename):
        """Generate usage examples"""
        if ext == '.py':
            # Look for __main__ block
            if 'if __name__ == "__main__"' in content:
                return "This module can be run as a standalone script. See the `__main__` block in the source code."

            # Look for example usage in docstrings
            example_match = re.search(r'Example[s]?:(.+?)(?:"""|\n\n)', content, re.DOTALL | re.IGNORECASE)
            if example_match:
                return f"```python\n{example_match.group(1).strip()}\n```"

            return "Import this module and use its classes/functions as needed. See inline documentation for details."

        elif ext == '.sh':
            return f"Run this script with: `bash {filename}`"

        elif ext in ['.yaml', '.yml']:
            return "This configuration file is loaded by the application at runtime."

        return "Usage context depends on the application requirements."

    def _analyze_performance_security(self, content, ext):
        """Analyze performance and security aspects"""
        notes = []

        if ext == '.py':
            # Security checks
            if 'eval(' in content:
                notes.append("⚠️ **Security**: Uses `eval()` which can be dangerous with untrusted input")
            if 'exec(' in content:
                notes.append("⚠️ **Security**: Uses `exec()` which can execute arbitrary code")
            if 'pickle' in content:
                notes.append("⚠️ **Security**: Uses pickle which can be unsafe with untrusted data")
            if re.search(r'password|secret|api_key', content, re.IGNORECASE):
                notes.append("⚠️ **Security**: Contains references to passwords/secrets - ensure proper handling")

            # Performance notes
            if 'asyncio' in content or 'async def' in content:
                notes.append("✅ **Performance**: Uses async/await for concurrent operations")
            if '@lru_cache' in content or '@cache' in content:
                notes.append("✅ **Performance**: Implements caching for optimization")

        return '\n'.join(notes) if notes else "No specific performance or security concerns identified."

    def _identify_related_files(self, content, rel_path):
        """Identify related files based on imports and references"""
        related = []

        # Python imports
        local_imports = re.findall(r'from\s+([.\w]+)\s+import', content)
        for imp in local_imports[:5]:
            if imp.startswith('.'):
                related.append(f"- {imp} (relative import)")

        # File references
        file_refs = re.findall(r'["\']([^"\']+\.(?:py|md|json|yaml|yml|txt))["\']', content)
        for ref in file_refs[:5]:
            related.append(f"- `{ref}`")

        return '\n'.join(related) if related else "No explicit file references found."

    def _identify_tests(self, content, ext, rel_path):
        """Identify test information"""
        if ext == '.py':
            if 'pytest' in content or 'unittest' in content:
                return "This file contains test cases. Run with pytest or unittest framework."

            if 'test_' in str(rel_path) or str(rel_path).startswith('tests/'):
                return "This is a test file. Run the test suite to execute."

            # Look for corresponding test file
            test_path = str(rel_path).replace('.py', '_test.py')
            if Path(self.repo_root / test_path).exists():
                return f"Tests available in: `{test_path}`"

        return "No specific test information available."

    def _generate_binary_docs(self, file_path, docs_path):
        """Generate docs for binary files"""
        rel_path = file_path.relative_to(self.repo_root)
        file_size = file_path.stat().st_size
        mime_type, _ = mimetypes.guess_type(str(file_path))

        docs_content = f"""# Binary File: {file_path.name}

## File Metadata

- **Path**: `{rel_path}`
- **Type**: Binary ({mime_type or 'unknown'})
- **Size**: {file_size} bytes ({file_size / 1024:.2f} KB)
- **Extension**: {file_path.suffix}

## Description

This is a binary file that cannot be displayed as text.

**File Type**: {mime_type or 'Unknown binary format'}

## Handling

- **Images**: Can be viewed with image viewers
- **PDFs**: Can be opened with PDF readers
- **Data files**: May require specific tools to access

---
*Generated by Repo Book Generator v1.0.0*
"""

        with open(docs_path, 'w', encoding='utf-8') as f:
            f.write(docs_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(docs_content)

    def _generate_large_file_docs(self, file_path, docs_path):
        """Generate docs for very large files"""
        rel_path = file_path.relative_to(self.repo_root)
        file_size = file_path.stat().st_size

        docs_content = f"""# Large File: {file_path.name}

## File Metadata

- **Path**: `{rel_path}`
- **Size**: {file_size} bytes ({file_size / (1024*1024):.2f} MB)

## Description

This file is very large (>100MB) and has been summarized rather than fully documented.

Please refer to the original file for complete contents.

---
*Generated by Repo Book Generator v1.0.0*
"""

        with open(docs_path, 'w', encoding='utf-8') as f:
            f.write(docs_content)

        self.manifest["docs_count"] += 1

    def _generate_keywords_doc(self, keywords, kw_path, filename, rel_path):
        """Generate keyword documentation"""
        kw_content = f"""# Keywords: {filename}

## Extracted Keywords

Total keywords extracted: {len(keywords)}

"""

        # Sort keywords alphabetically
        for kw in sorted(keywords):
            # Link to docs file
            docs_file = f"{filename}_docs.md"
            kw_content += f"- **{kw}**: Found in [{filename}]({docs_file})\n"

        kw_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(kw_path, 'w', encoding='utf-8') as f:
            f.write(kw_content)

        self.manifest["bytes_written"] += len(kw_content)

    def _generate_empty_keywords(self, kw_path, filename):
        """Generate empty keyword file for binary files"""
        kw_content = f"""# Keywords: {filename}

No keywords extracted (binary file).

---
*Generated by Repo Book Generator v1.0.0*
"""

        with open(kw_path, 'w', encoding='utf-8') as f:
            f.write(kw_content)

    def generate_folder_docs(self):
        """Generate documentation for each folder"""
        self.log_progress("Generating folder-level documentation...")

        for folder_path, files in self.folder_structure.items():
            folder_docs_dir = self.docs_dir / folder_path
            folder_docs_dir.mkdir(parents=True, exist_ok=True)

            # Generate index.md
            self._generate_folder_index(folder_path, files, folder_docs_dir)

            # Generate doc.md
            self._generate_folder_doc(folder_path, files, folder_docs_dir)

            # Generate sub.md
            self._generate_folder_sub(folder_path, files, folder_docs_dir)

    def _generate_folder_index(self, folder_path, files, folder_docs_dir):
        """Generate folder index.md"""
        index_content = f"""# Index: {folder_path or 'Root'}

## Files in this directory

"""

        for file_path in sorted(files):
            file_name = Path(file_path).name
            docs_file = f"{file_name}_docs.md"
            index_content += f"- [{file_name}]({docs_file})\n"

        # List subdirectories
        subdirs = set()
        for file_path in files:
            parts = Path(file_path).parts
            if len(parts) > len(Path(folder_path).parts) + 1:
                subdir = parts[len(Path(folder_path).parts)]
                subdirs.add(subdir)

        if subdirs:
            index_content += "\n## Subdirectories\n\n"
            for subdir in sorted(subdirs):
                index_content += f"- [{subdir}/]({subdir}/index.md)\n"

        index_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(folder_docs_dir / "index.md", 'w', encoding='utf-8') as f:
            f.write(index_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(index_content)

    def _generate_folder_doc(self, folder_path, files, folder_docs_dir):
        """Generate folder doc.md with narrative"""
        folder_name = folder_path or "Root"

        doc_content = f"""# Documentation: {folder_name}

## Overview

This folder contains {len(files)} file(s).

## Purpose

"""

        # Infer purpose from folder name
        if 'test' in folder_path.lower():
            doc_content += "This directory contains test files for the application.\n"
        elif 'data' in folder_path.lower():
            doc_content += "This directory contains data files used by the application.\n"
        elif 'doc' in folder_path.lower():
            doc_content += "This directory contains documentation files.\n"
        elif 'script' in folder_path.lower():
            doc_content += "This directory contains utility scripts.\n"
        elif 'config' in folder_path.lower() or '.github' in folder_path:
            doc_content += "This directory contains configuration files.\n"
        else:
            doc_content += f"This directory is part of the {folder_name} module/component.\n"

        # List file types
        file_types = defaultdict(int)
        for file_path in files:
            ext = Path(file_path).suffix or 'no extension'
            file_types[ext] += 1

        doc_content += "\n## File Types\n\n"
        for ext, count in sorted(file_types.items()):
            doc_content += f"- {ext}: {count} file(s)\n"

        doc_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(folder_docs_dir / "doc.md", 'w', encoding='utf-8') as f:
            f.write(doc_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(doc_content)

    def _generate_folder_sub(self, folder_path, files, folder_docs_dir):
        """Generate folder sub.md with merged keywords"""
        sub_content = f"""# Keywords Summary: {folder_path or 'Root'}

## Aggregated Keywords

This file contains keywords from all files in this directory.

"""

        # Collect keywords from all _kw.md files
        folder_keywords = defaultdict(list)
        for file_path in files:
            file_name = Path(file_path).name
            kw_file = folder_docs_dir / f"{file_name}_kw.md"
            if kw_file.exists():
                try:
                    with open(kw_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Extract keywords
                        kw_matches = re.findall(r'- \*\*(.+?)\*\*:', content)
                        for kw in kw_matches:
                            folder_keywords[kw].append(file_name)
                except:
                    pass

        # Write sorted keywords
        for kw in sorted(folder_keywords.keys()):
            files_list = ', '.join(folder_keywords[kw])
            sub_content += f"- **{kw}**: Found in {files_list}\n"

        sub_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(folder_docs_dir / "sub.md", 'w', encoding='utf-8') as f:
            f.write(sub_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(sub_content)

    def generate_global_artifacts(self):
        """Generate global documentation artifacts"""
        self.log_progress("Generating global artifacts...")

        # Generate keywords.md
        self._generate_global_keywords()

        # Generate index.md
        self._generate_global_index()

        # Generate comprehensive_book.md
        self._generate_comprehensive_book()

    def _generate_global_keywords(self):
        """Generate global keywords.md"""
        kw_content = """# Global Keywords Index

## All Keywords A-Z

This is a comprehensive index of all keywords extracted from the repository.

"""

        for kw in sorted(self.global_keywords.keys()):
            files = self.global_keywords[kw]["files"]
            if files:
                files_list = ', '.join([f"`{f}`" for f in files[:5]])
                if len(files) > 5:
                    files_list += f" (and {len(files) - 5} more)"
                kw_content += f"- **{kw}**: {files_list}\n"

        kw_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(self.docs_dir / "keywords.md", 'w', encoding='utf-8') as f:
            f.write(kw_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(kw_content)

    def _generate_global_index(self):
        """Generate global index.md"""
        index_content = f"""# Repository Documentation Index

## Repository Information

- **Source**: {self.manifest['repo_source']}
- **Commit**: {self.manifest['commit_sha']}
- **Files Scanned**: {self.manifest['file_count']}
- **Generated**: {self.manifest['timestamp_start']}

## Quick Links

- [Global Keywords Index](keywords.md)
- [Comprehensive Book](comprehensive_book.md)
- [Verification Report](verification_report.md)

## Directory Structure

"""

        # List all folders
        for folder in sorted(self.folder_structure.keys()):
            if folder == '.':
                index_content += f"- [Root](index.md)\n"
            else:
                index_content += f"- [{folder}/]({folder}/index.md)\n"

        index_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(self.docs_dir / "index.md", 'w', encoding='utf-8') as f:
            f.write(index_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(index_content)

    def _generate_comprehensive_book(self):
        """Generate comprehensive_book.md"""
        self.log_progress("Building comprehensive book...")

        book_content = f"""# Comprehensive Repository Book

*Generated from repository: {self.manifest['repo_source']}*
*Commit: {self.manifest['commit_sha']}*
*Generated: {self.manifest['timestamp_start']}*

---

## Table of Contents

"""

        # Build TOC
        chapter_num = 1
        for folder in sorted(self.folder_structure.keys()):
            book_content += f"{chapter_num}. [{folder or 'Root'}](#{folder or 'root'})\n"
            chapter_num += 1

        book_content += "\n---\n\n"

        # Add chapters
        for folder in sorted(self.folder_structure.keys()):
            book_content += f"# Chapter {chapter_num - len(self.folder_structure) + list(sorted(self.folder_structure.keys())).index(folder)}: {folder or 'Root'}\n\n"

            # Include folder doc.md content if exists
            folder_doc_path = self.docs_dir / folder / "doc.md"
            if folder_doc_path.exists():
                try:
                    with open(folder_doc_path, 'r', encoding='utf-8') as f:
                        book_content += f.read()
                        book_content += "\n\n"
                except:
                    pass

            # List files in folder
            book_content += "## Files in this chapter\n\n"
            for file_path in sorted(self.folder_structure[folder]):
                file_name = Path(file_path).name
                book_content += f"- {file_name}\n"

            book_content += "\n---\n\n"

        # Write book
        with open(self.docs_dir / "comprehensive_book.md", 'w', encoding='utf-8') as f:
            f.write(book_content)

        self.manifest["docs_count"] += 1
        self.manifest["bytes_written"] += len(book_content)

        self.log_progress(f"Comprehensive book: {len(book_content)} bytes")

    def generate_manifest(self):
        """Generate manifest.json"""
        self.manifest["timestamp_end"] = datetime.utcnow().isoformat() + "Z"
        self.manifest["commit_sha"] = self.get_commit_sha()
        self.manifest["repo_fingerprint"] = self.compute_fingerprint()

        # Compute checksums
        for doc_file in self.docs_dir.rglob('*.md'):
            rel_path = doc_file.relative_to(self.docs_dir)
            with open(doc_file, 'rb') as f:
                checksum = hashlib.sha256(f.read()).hexdigest()
                self.manifest["checksums"][str(rel_path)] = checksum

        with open(self.docs_dir / "manifest.json", 'w', encoding='utf-8') as f:
            json.dump(self.manifest, f, indent=2)

        self.log_progress("Manifest generated")

    def generate_verification_report(self):
        """Generate verification_report.md"""
        report_content = f"""# Verification Report

## Summary

- **Total Files Scanned**: {self.manifest['file_count']}
- **Documentation Files Created**: {self.manifest['docs_count']}
- **Total Bytes Written**: {self.manifest['bytes_written']}

## Binary Files

{len(self.verification_report['binary_files'])} binary files documented:

"""

        for f in self.verification_report['binary_files'][:50]:
            report_content += f"- `{f}`\n"

        if len(self.verification_report['binary_files']) > 50:
            report_content += f"\n*(and {len(self.verification_report['binary_files']) - 50} more)*\n"

        report_content += f"\n## Large Files\n\n{len(self.verification_report['large_files'])} large files:\n\n"
        for f in self.verification_report['large_files']:
            report_content += f"- `{f}`\n"

        report_content += f"\n## Errors\n\n{len(self.verification_report['errors'])} errors encountered:\n\n"
        if self.verification_report['errors']:
            for err in self.verification_report['errors']:
                report_content += f"- `{err['file']}`: {err['error']}\n"
        else:
            report_content += "No errors encountered.\n"

        report_content += "\n---\n*Generated by Repo Book Generator v1.0.0*\n"

        with open(self.docs_dir / "verification_report.md", 'w', encoding='utf-8') as f:
            f.write(report_content)

        self.log_progress("Verification report generated")

    def generate_readme(self):
        """Generate README.md for docs"""
        readme_content = """# Repository Documentation

This documentation was automatically generated by the **Repo Book Generator**.

## Structure

- `index.md` - Main index linking to all folders
- `keywords.md` - Global keyword index A-Z
- `comprehensive_book.md` - Stitched book of all documentation
- `manifest.json` - Metadata about the generation process
- `verification_report.md` - Report of files processed and any issues

## File Documentation

Each file in the repository has:
- `<filename>_docs.md` - Comprehensive documentation
- `<filename>_kw.md` - Keyword index

## Folder Documentation

Each folder has:
- `index.md` - List of files and subdirectories
- `doc.md` - Narrative documentation
- `sub.md` - Merged keywords from all files

## Resuming/Expanding

To regenerate or update the documentation, run the generator script again.
The process is idempotent - running it multiple times produces the same output.

---
*Generated by Repo Book Generator v1.0.0*
"""

        with open(self.docs_dir / "README.md", 'w', encoding='utf-8') as f:
            f.write(readme_content)

    def run(self):
        """Run the complete documentation generation process"""
        self.log_progress("=" * 60)
        self.log_progress("REPO BOOK GENERATOR v1.0.0")
        self.log_progress("=" * 60)

        # Step 1: Bootstrap
        self.log_progress("\n[1/7] Bootstrap: Computing fingerprint...")
        self.manifest["commit_sha"] = self.get_commit_sha()

        # Step 2: Scan
        self.log_progress("\n[2/7] Scanning repository...")
        self.scan_repository()

        # Step 3: Per-file documentation
        self.log_progress(f"\n[3/7] Generating per-file documentation for {len(self.file_inventory)} files...")
        for i, file_path in enumerate(self.file_inventory, 1):
            if i % 10 == 0:
                self.log_progress(f"  Progress: {i}/{len(self.file_inventory)}")
            self.generate_file_docs(file_path)

        # Step 4: Per-folder documentation
        self.log_progress(f"\n[4/7] Generating folder documentation for {len(self.folder_structure)} folders...")
        self.generate_folder_docs()

        # Step 5: Global artifacts
        self.log_progress("\n[5/7] Generating global artifacts...")
        self.generate_global_artifacts()

        # Step 6: Manifest and verification
        self.log_progress("\n[6/7] Creating manifest and verification report...")
        self.generate_manifest()
        self.generate_verification_report()
        self.generate_readme()

        # Step 7: Final summary
        self.log_progress("\n[7/7] Complete!")
        self.log_progress("=" * 60)

        summary = {
            "repo_source": self.manifest["repo_source"],
            "repo_fingerprint": self.manifest["repo_fingerprint"],
            "files_scanned": self.manifest["file_count"],
            "docs_created": self.manifest["docs_count"],
            "words_estimated": self.manifest["bytes_written"] // 5,  # Rough estimate
            "bytes_written": self.manifest["bytes_written"],
            "errors": self.verification_report["errors"]
        }

        return summary


if __name__ == "__main__":
    import sys

    repo_root = sys.argv[1] if len(sys.argv) > 1 else "."
    generator = RepoBookGenerator(repo_root)
    summary = generator.run()

    print("\n" + "=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)
    print(json.dumps(summary, indent=2))
