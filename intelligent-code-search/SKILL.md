---
name: intelligent-code-search
description: Procedures and guidelines for performing AST-aware structural code search (ast-grep), syntax-tree-contextual search (grep-ast), symbol indexing (ctags), and codebase packing/compression (repomix).
---

# Intelligent Code Search & Repository Context Tools

Use this skill when you or the user need to search for code based on syntactic structure, function signatures, AST patterns, generate symbol indexes, or produce token-compressed codebase packs.

## Tools Overview

| Tool | Binary | Primary Use Case |
| :--- | :--- | :--- |
| **ast-grep** | `ast-grep` (or alias `sg`) | Structure-aware AST search, pattern matching with metavariables (`$VAR`, `$$$REST`), syntax-safe refactoring/rewrites. |
| **grep-ast** | `grep-ast` (or alias `gast`) | Regex/string search that outputs the enclosing syntax tree context (classes, functions, methods) around matches. |
| **ctags** | `ctags` (Universal Ctags) | Fast symbol index generation (`tags` file) mapping identifiers to file/line locations. |
| **repomix** | `repomix` | Pack an entire repository into a single structured XML/Markdown file with optional comment stripping / token compression. |
| **ripgrep** | `rg` | Blazing-fast raw text search when syntax structure does not matter. |

---

## 1. Using `ast-grep`

`ast-grep` parses source files with Tree-sitter and matches AST nodes. It ignores whitespace, formatting, and comments.

### Key Syntax Rules
- **Metavariable (`$NAME`)**: Matches a single AST node (identifier, expression, argument).
- **Multiple Metavariable (`$$$NAMES`)**: Matches zero or more nodes (argument lists, statements in a block).

### Common Examples
1. **Find function calls matching a pattern**:
   ```bash
   ast-grep --pattern '$OBJ.someMethod(true, $$$ARGS)'
   ```
2. **Find async functions without await**:
   ```bash
   ast-grep --pattern 'async function $NAME($$$ARGS) { $$$BODY }'
   ```
3. **Search specific language in a directory**:
   ```bash
   ast-grep --lang typescript --pattern 'const [$STATE, $SET_STATE] = useState($INIT)' src/
   ```
4. **Rewrite / Replace code**:
   ```bash
   # Preview changes
   ast-grep --pattern 'console.log($$$MSG)' --rewrite 'logger.info($$$MSG)'
   # Apply in-place
   ast-grep --pattern 'console.log($$$MSG)' --rewrite 'logger.info($$$MSG)' -U
   ```

---

## 2. Using `grep-ast` (`gast`)

`grep-ast` uses Tree-sitter to show where a match lives in the code structure instead of merely printing disjoint lines.

### Common Examples
1. **Search with surrounding AST outline**:
   ```bash
   grep-ast "process_event" path/to/file.py
   ```
2. **Case-insensitive search across multiple files**:
   ```bash
   grep-ast -i "authorization" src/*.ts
   ```
3. **Show line numbers**:
   ```bash
   grep-ast -n "def handle_" src/
   ```

---

## 3. Using `ctags` (Universal Ctags)

Generates an index of language objects (functions, classes, interfaces, variables) found in source files.

### Common Examples
1. **Generate tags index for a codebase**:
   ```bash
   ctags -R --exclude=.git --exclude=.venv --exclude=node_modules -f .tags .
   ```
2. **Search for a symbol in tags**:
   ```bash
   # Find where a symbol is defined
   awk '$1 == "MyClassName" { print $2, $3 }' .tags
   ```

---

## 4. Using `repomix`

Packages repository files into a single AI-friendly Markdown or XML document, with token counting and optional comment removal.

### Common Examples
1. **Pack repository with comment stripping (token compression)**:
   ```bash
   repomix --compress
   ```
2. **Pack only a specific directory**:
   ```bash
   repomix src/
   ```
3. **Check token count tree without writing file**:
   ```bash
   repomix --token-count-tree
   ```

---

## 5. Decision Matrix

1. **Need to find an exact identifier or string?** -> Use `ripgrep` (`rg`).
2. **Need to understand WHICH function/class contains a keyword?** -> Use `grep-ast` (`gast`).
3. **Need to match structural shapes or language semantics?** -> Use `ast-grep`.
4. **Need a lightweight map of all symbol definitions?** -> Use `ctags`.
5. **Need to export/pack whole directories to share with an LLM?** -> Use `repomix --compress`.
