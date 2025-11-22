import os
import re
import json
from typing import List, Dict
from PyPDF2 import PdfReader


class KnowledgeBase:
    """Simple local retrieval over the INT101 course materials.

    On first run, this will:
    - walk through the INT101 folder,
    - read all .txt and .pdf files,
    - split them into manageable chunks,
    - cache them into data.json for faster startup next time.
    """

    def __init__(self, root_dir: str = "INT101", data_path: str = "data.json"):
        self.root_dir = root_dir
        self.data_path = data_path

        if os.path.exists(self.data_path):
            self.entries = self._load_from_json(self.data_path)
        else:
            self.entries = self._build_from_files()
            self._save_to_json(self.data_path)

        # Pre-compute term sets for fast lexical similarity search
        self._prepare_terms()

    # ---------- Loading / saving ----------

    def _load_from_json(self, path: str) -> List[Dict]:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Ensure all required keys exist
            cleaned = []
            for item in data:
                if "content" in item and "source" in item:
                    cleaned.append(
                        {
                            "id": item.get("id", len(cleaned)),
                            "source": item["source"],
                            "content": item["content"],
                        }
                    )
            return cleaned
        except Exception as e:
            print("Failed to load data.json, rebuilding from files. Error:", repr(e))
            return self._build_from_files()

    def _save_to_json(self, path: str) -> None:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.entries, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Warning: could not save data.json:", repr(e))

    # ---------- Building from raw files ----------

    def _build_from_files(self) -> List[Dict]:
        entries: List[Dict] = []
        counter = 0

        if not os.path.isdir(self.root_dir):
            print(f"Root folder '{self.root_dir}' not found.")
            return entries

        for dirpath, dirnames, filenames in os.walk(self.root_dir):
            for filename in filenames:
                if filename.startswith("."):
                    continue  # skip hidden/system files

                full_path = os.path.join(dirpath, filename)
                rel_path = os.path.relpath(full_path, self.root_dir)

                ext = filename.lower()
                if ext.endswith(".txt"):
                    text = self._read_txt(full_path)
                elif ext.endswith(".pdf"):
                    text = self._read_pdf(full_path)
                else:
                    continue

                if not text:
                    continue

                for chunk in self._chunk_text(text):
                    entries.append(
                        {
                            "id": counter,
                            "source": rel_path,
                            "content": chunk.strip(),
                        }
                    )
                    counter += 1

        print(f"Built knowledge base with {len(entries)} chunks.")
        return entries

    def _read_txt(self, path: str) -> str:
        for enc in ("utf-8", "utf-16", "latin-1"):
            try:
                with open(path, "r", encoding=enc, errors="ignore") as f:
                    return f.read()
            except Exception:
                continue
        return ""

    def _read_pdf(self, path: str) -> str:
        text_parts = []
        try:
            reader = PdfReader(path)
            for page in reader.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)
        except Exception as e:
            print(f"Error reading PDF '{path}':", repr(e))
        return "\n".join(text_parts)

    def _chunk_text(self, text: str, max_chars: int = 1200, overlap: int = 250) -> List[str]:
        # Normalise whitespace
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return []

        if len(text) <= max_chars:
            return [text]

        chunks: List[str] = []
        start = 0
        n = len(text)

        while start < n:
            end = min(start + max_chars, n)

            # Try not to cut in the middle of a sentence
            if end < n:
                period = text.rfind(".", start, end)
                if period != -1 and period > start + 200:
                    end = period + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end == n:
                break

            start = max(0, end - overlap)

        return chunks

    # ---------- Term preparation & search ----------

    def _prepare_terms(self) -> None:
        for entry in self.entries:
            entry["terms"] = self._normalise_terms(entry["content"])

    def _normalise_terms(self, text: str):
        words = re.findall(r"[a-zA-Z']+", text.lower())
        return set(words)

    def search(self, query: str, top_k: int = 6) -> List[Dict]:
        query = query.strip()
        if not query:
            return []

        q_terms = self._normalise_terms(query)
        if not q_terms:
            return []

        scored = []
        for entry in self.entries:
            overlap = len(q_terms & entry["terms"])
            if overlap == 0:
                continue
            score = overlap / len(q_terms)
            scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [entry for score, entry in scored[:top_k]]