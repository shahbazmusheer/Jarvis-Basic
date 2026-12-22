"""Long-term memory: a local SQLite file searched by meaning and keywords.

No database server is needed. Comparing even tens of thousands of small vectors
takes milliseconds on an old laptop CPU.
"""
import math
import os
import re
import sqlite3
import threading
import time
import zlib
from array import array
from dataclasses import dataclass

from core import settings

_STOPWORDS = frozenset(
    "a about am an and are be can did do does for from have how i in is it know me my of "
    "on or remember tell that the to was what when where which who why you your".split()
)


def _words(text):
    return {w for w in re.findall(r"\w+", text.lower()) if w not in _STOPWORDS}


def _unit(values):
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return array("f", [v / norm for v in values])


class HashEmbedder:
    """Dependency-free fallback. Matches shared words and spellings, not meaning."""

    name = "hash-512"
    min_score = 0.2

    def embed(self, text, query=False):
        vector = [0.0] * 512
        for word in _words(text):
            padded = f" {word} "
            for gram in [word] + [padded[i:i + 3] for i in range(len(padded) - 2)]:
                vector[zlib.crc32(gram.encode()) % 512] += 1.0
        return _unit(vector)


class FastEmbedder:
    """BGE-small through ONNX Runtime on the CPU: finds memories by meaning."""

    name = "bge-small-en-v1.5"
    min_score = 0.62

    def __init__(self, download=False):
        from fastembed import TextEmbedding

        # Offline unless asked: only the setup step is allowed to download.
        self._model = TextEmbedding(
            "BAAI/bge-small-en-v1.5", threads=2, local_files_only=not download,
            cache_dir=os.path.join(settings.data_dir(), "models", "embeddings"),
        )

    def embed(self, text, query=False):
        run = self._model.query_embed if query else self._model.passage_embed
        return array("f", next(iter(run([text]))).tolist())


def default_embedder():
    try:
        return FastEmbedder()
    except Exception as e:  # not installed, or the first download failed
        print(f"Memory model not ready ({type(e).__name__}); using keyword memory. "
              "Run: python main.py --download-models")
        return HashEmbedder()


def default_path():
    return os.path.join(settings.data_dir(), "memory.db")


@dataclass
class Memory:
    id: int
    created: float
    kind: str  # "fact" (you asked to remember it) or "chat"
    text: str
    reply: str
    score: float = 0.0


class MemoryStore:
    def __init__(self, path, embedder):
        if path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.embedder = embedder
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        with self._db:
            self._db.execute("PRAGMA secure_delete = ON")  # "forget" really erases
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY, created REAL,"
                " kind TEXT, text TEXT, reply TEXT, embedder TEXT, vector BLOB)"
            )
        self._reindex()

    def _reindex(self):
        """Re-embed rows written by a different embedder."""
        rows = self._db.execute(
            "SELECT id, text, reply FROM memories WHERE embedder != ?", (self.embedder.name,)
        ).fetchall()
        for row_id, text, reply in rows:
            with self._db:
                self._db.execute(
                    "UPDATE memories SET embedder = ?, vector = ? WHERE id = ?",
                    (self.embedder.name, self._vector(text, reply), row_id),
                )

    def _vector(self, text, reply):
        return self.embedder.embed(f"{text}\n{reply}".strip()).tobytes()

    def add(self, kind, text, reply="", created=None):
        vector = self._vector(text, reply)
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO memories (created, kind, text, reply, embedder, vector)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (created or time.time(), kind, text, reply, self.embedder.name, vector),
            )

    def _select(self, where="", args=()):
        with self._lock:
            return self._db.execute(
                f"SELECT id, created, kind, text, reply, vector FROM memories {where}", args
            ).fetchall()

    def search(self, query, limit=5, kind=None):
        rows = self._select("WHERE kind = ?", (kind,)) if kind else self._select()
        if not rows:
            return []
        target = self.embedder.embed(query, query=True)
        wanted = _words(query)
        found = []
        for row, score in zip(rows, _similarities(target, [r[5] for r in rows])):
            memory = Memory(*row[:5])
            if wanted:
                score += 0.1 * len(wanted & _words(f"{memory.text} {memory.reply}")) / len(wanted)
            if score >= self.embedder.min_score:
                memory.score = score
                found.append(memory)
        found.sort(key=lambda m: (m.score, m.created), reverse=True)
        return found[:limit]

    def recent(self, limit=6, kind=None):
        where, args = ("WHERE kind = ?", (kind,)) if kind else ("", ())
        rows = self._select(f"{where} ORDER BY created DESC, id DESC LIMIT ?", args + (limit,))
        return [Memory(*row[:5]) for row in reversed(rows)]

    def between(self, start, end, limit=20):
        rows = self._select(
            "WHERE created >= ? AND created < ? ORDER BY created DESC LIMIT ?", (start, end, limit)
        )
        return [Memory(*row[:5]) for row in reversed(rows)]

    def forget_last(self):
        with self._lock, self._db:
            return self._db.execute(
                "DELETE FROM memories WHERE id = (SELECT MAX(id) FROM memories)"
            ).rowcount

    def forget_all(self):
        with self._lock, self._db:
            return self._db.execute("DELETE FROM memories").rowcount


def _similarities(target, blobs):
    """Dot products of unit vectors (cosine similarity)."""
    try:
        import numpy as np
    except ImportError:
        results = []
        for blob in blobs:
            vector = array("f")
            vector.frombytes(blob)
            results.append(sum(a * b for a, b in zip(target, vector)))
        return results
    matrix = np.frombuffer(b"".join(blobs), dtype=np.float32).reshape(len(blobs), -1)
    return (matrix @ np.frombuffer(target.tobytes(), dtype=np.float32)).tolist()
