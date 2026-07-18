# CLI_Chunker-Standalone
> High-performance BEJSON Project Chunker and Rebuilder. Adheres to Elton Boehnen's BEJSON Specification and v1.31 MFDB standards.

---

## ℹ️ Project Metadata
* **Author:** Elton Boehnen (boehnenelton2024@gmail.com · [github.com/boehnenelton](https://github.com/boehnenelton) · [boehnenelton2024.pages.dev](https://boehnenelton2024.pages.dev))
* **Version:** 2.5.1 (CLI Chunker) / 2.2.0 (Flask Web Dashboard)
* **Date:** 2026-07-16
* **Relational ID:** `af9c353f-63b4-4a86-ad06-009b858d5a9a`

---

## 📖 Table of Contents
1. [Overview & Design Philosophy](#overview--design-philosophy)
2. [What Makes BEJSON Unique?](#what-makes-bejson-unique)
3. [Standalone Architecture](#standalone-architecture)
4. [Supported Schemas](#supported-schemas)
    - [Chunked-104 (Default)](#chunked-104-default)
    - [104db (LegacyFallback)](#104db-legacy-fallback)
5. [Flask Web Dashboard (CLI_Chunker_Flask)](#flask-web-dashboard-cli_chunker_flask)
6. [Command Line Interface (CLI) Options](#command-line-interface-cli-options)
7. [Installation & Setup](#installation--setup)
8. [Usage Reference & Examples](#usage-reference--examples)
    - [Chunking a Project](#chunking-a-project)
    - [Unchunking a Project](#unchunking-a-project)
    - [Schema Toggling](#schema-toggling)
9. [Credit & License Policy](#credit--license-policy)

---

## Overview & Design Philosophy

`CLI_Chunker-Standalone` is a powerful, low-overhead utility designed to serialize complex multi-directory source code projects into flat, self-describing tabular files using the BEJSON format. It also includes the inverse operation—restoring a whole project structure from a chunked file back to disk or into a packaged zip archive.

The primary design goals of this standalone package are:
1. **Zero External Dependencies:** No need for local library folders, virtual environments, or package managers. Everything is self-contained.
2. **Speed & Efficiency:** Fast directory walks, immediate SHA-1 hash checks, and atomic file writes.
3. **Portability:** Designed to run out of the box on both desktop platforms and mobile shells like Termux or Pydroid 3.

---

## What Makes BEJSON Unique?

BEJSON is a strict, self-describing tabular schema format built on top of standard JSON. Created by Elton Boehnen, it addresses the key deficiencies of standard JSON for high-throughput or LLM-consumed datasets by enforcing **positional integrity**.

### Core Concepts of BEJSON
* **Tabular Layout:** Instead of repeating keys for every object (e.g., `[{"id": 1, "name": "foo"}, {"id": 2, "name": "bar"}]`), BEJSON declares a single `Fields` definition block and stores actual records as plain arrays inside `Values` (e.g., `{"Fields": [{"name": "id", "type": "integer"}, {"name": "name", "type": "string"}], "Values": [[1, "foo"], [2, "bar"]]}Compass`).
* **Zero Overhead Schema:** Eliminates duplicate key tokens, reducing file size by up to 60% for dense datasets, making it ideal for LLM context windows.
* **Implicit Validation:** Enforces positional mapping where `Values[row][col]` always maps to `Fields[col]`. No mismatched fields, no missing optional keys (always padded with `null`).
* **Format Header Verification:** All valid BEJSON files must start with the top-level keys:
  ```json
  {
    "Format": "BEJSON",
    "Format_Version": "104|104a|104db",
    "Format_Creator": "Elton Boehnen",
    "Records_Type": [...]
  }
  ```

---

## Standalone Architecture

In standard BEJSON systems, utilities import modular components (`bejson_core.py`, `bejson_env.py`, etc.) from a shared `/lib` path. The standalone build (`CLI_Chunker.py`) removes this dependency by embedding these core libraries directly inside the main script.

The embedded block contains identical implementations of:
* **lib_bejson_Core_bejson_env.py (v2.1.2):** Environment resolution and paths bootstrapping.
* **lib_bejson_Core_bejson_errors.py (v2.3.0):** Standard error codes and exception classes.
* **lib_bejson_Core_bejson_core.py (v2.0.3):** Tabular data manipulation, schema generators, and atomic writing routines.
* **lib_bejson_Core_bejson_validator.py (v2.0.2):** In-memory structural validation.
* **lib_bejson_Utility_bejson_utility.py (v2.3.2):** Binary file detectors, Base64 encodings, and string sanitization.

This approach ensures the script remains completely independent and runnable even if copied to a bare folder on another device.

---

## Supported Schemas

`CLI_Chunker` supports two distinct BEJSON schemas for serializing directory structures.

### Chunked-104 (Default)
A flat, highly dense `BEJSON 104a` schema designed specifically for single-project storage. It records files as single records with the following fields:

| Field Index | Name | Type | Description |
|---|---|---|---|
| `0` | `File_Name` | `string` | Basename of the file |
| `1` | `File_Extension` | `string` | File extension (e.g., `.py`) |
| `2` | `File_Content` | `string` | UTF-8 encoded text content, or empty for binary files |
| `3` | `File_Version` | `string` | Version tag for tracking changes |
| `4` | `File_Hash` | `string` | SHA-1 checksum of file content (used to guard data integrity) |
| `5` | `Relative_Path` | `string` | Relative path from the project root |
| `6` | `Is_Binary` | `boolean` | Flag indicating whether the file contains binary data |
| `7` | `Is_Mounted` | `boolean` | Flag indicating if this record is currently mounted |

### 104db (Legacy Fallback)
A multi-entity relational format (`BEJSON 104db`) that separates folders and files into different tables (`Folder` and `File`) inside the same file using the discriminator field `Record_Type_Parent`. This is preserved for backward compatibility.

---

## Flask Web Dashboard (CLI_Chunker_Flask)

`CLI_Chunker_Flask.py` provides a rich, responsive browser dashboard running on port `5051`. 

### Key Capabilities
* **Single-File Front-End:** To keep with the standalone directive, all CSS, JavaScript, and HTML templates are embedded inside the Python code as strings.
* **Hamburger Tabbed Layout:** Swaps between **Chunk**, **Projects**, **Unchunk**, **History**, and **Settings** panes via a responsive navigation bar.
* **Server-Side File Browser:** Clicking `Browse` opens an overlay that queries the file system. It features quick-jump chips to swap between Internal storage (`/storage/emulated/0`) and SD card storage (`/storage/sdcard1`), along with active extension filtering.
* **Console Streaming:** Displays execution outputs (like file listing, chunking progress) directly on screen.

---

## Command Line Interface (CLI) Options

You can invoke `CLI_Chunker.py` directly from the terminal with the following options:

| Option | Argument | Description |
|---|---|---|
| `-h, --help` | None | Display help and usage information |
| `--chunk` | `DIR` | Chunk a target directory into a project file |
| `--chunk-index` | `ID` | Re-run chunking for a registered project by its numerical ID |
| `--unchunk` | `FILE` | Extract a BEJSON chunk file back to disk |
| `--unchunk-index`| `ID` | Restore a past chunk run from history by its numerical ID |
| `--list-project-index` | None | Print the registry list of chunked projects |
| `--list-unchunk-index` | None | List chunk run history |
| `--expell-project` | `ID` | Deregister a project without deleting its generated files |
| `--delete-project` | `ID` | Deregister a project and delete all its generated files |
| `--toggle-schema` | None | Toggle the default schema between `104` and `104db` |
| `--dest` | `DIR` | Optional destination directory for `--unchunk` |
| `--zip` | None | Pack unchunked output directly into a `.zip` archive |
| `--schema` | `104\|104db` | Override default schema for the current run only |
| `--patterns` | `EXT_LIST` | Comma-separated list of extensions to include (e.g. `.py,.md`) |
| `--exclude-patterns` | `DIR_LIST` | Comma-separated list of folders to exclude (e.g. `node_modules,.git`) |

---

## Installation & Setup

1. Copy `CLI_Chunker.py` and `CLI_Chunker_Flask.py` to any folder (for example, `/storage/emulated/0/Admin/tools/Cli_Chunker-Standalone`).
2. Make sure Python 3.10+ and Flask are installed on the device:
   ```bash
   pip install Flask
   ```
3. Run the CLI tool:
   ```bash
   python3 CLI_Chunker.py --help
   ```
4. Or start the Web Dashboard:
   ```bash
   python3 CLI_Chunker_Flask.py
   # Access at http://127.0.0.1:5051
   ```

---

## Usage Reference & Examples

### Chunking a Project
To chunk a python project at `/storage/emulated/0/Admin/dev/Python/my_project`:
```bash
python3 CLI_Chunker.py --chunk /storage/emulated/0/Admin/dev/Python/my_project --patterns ".py,.json" --exclude-patterns "__pycache__,.git"
```
This registers the project and outputs a `.bejson.txt` file inside the `Projects/` directory.

### Unchunking a Project
To restore a chunked file back to disk at a custom path `/storage/emulated/0/Admin/restored`:
```bash
python3 CLI_Chunker.py --unchunk Projects/my_project/Chunked_my_project.104a.bejson.txt --dest /storage/emulated/0/Admin/restored
```

To extract directly into a zip package instead of loose files:
```bash
python3 CLI_Chunker.py --unchunk Projects/my_project/Chunked_my_project.104a.bejson.txt --dest /storage/emulated/0/Admin/restored --zip
# Produces: /storage/emulated/0/Admin/restored.zip
```

### Schema Toggling
To switch your global default schema:
```bash
python3 CLI_Chunker.py --toggle-schema
```

---

## Credit & License Policy

Every module, CLI script, and UI layout inside this folder is authored by **Elton Boehnen**.
All output files, compiled archives, and configuration sheets generated by this system must maintain full author attribution.

```
Elton Boehnen
boehnenelton2024@gmail.com
boehnenelton2024.pages.dev
github.com/boehnenelton
```
