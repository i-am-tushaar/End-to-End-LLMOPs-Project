
"""
===============================================================================
Module: step_02_faiss_index_manager.py

Purpose:
    Creates, loads, and updates FAISS vector indexes. Tracks document chunk
    fingerprints to prevent duplicate ingestion.

Main Class:
    FaissManager:
        Manages embedding initialization, FAISS index operations, and
        ingested chunk metadata.

Dependencies:
    - hashlib, json, re
    - pathlib.Path
    - typing
    - langchain_core.documents.Document
    - langchain_community.vectorstores.FAISS
    - utils/model_loader.py -> ModelLoader
    - logger -> GLOBAL_LOGGER
    - exception/custom_exception.py -> DocumentPortalException

Pipeline Position:
    Receives document chunks from:
        ingestion_orchestrator.py -> ChatIngestor.built_retriver()

    Loads embeddings through:
        utils/model_loader.py -> ModelLoader.load_embeddings()

    Returns the FAISS vector store to:
        ingestion_orchestrator.py

Important Notes:
    - FAISS stores vectors and their associated documents.
    - ingested_meta.json tracks indexed chunk fingerprints.
    - Fingerprints use source, page/row location, and SHA-256 content hash.
    - Duplicate chunks are skipped when updating an existing index.
    - The embedding model is loaded through the shared ModelLoader instance.

===============================================================================
"""

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS

from multi_doc_chat.utils.model_loader import ModelLoader
from multi_doc_chat.logger import GLOBAL_LOGGER as log
from multi_doc_chat.exception.custom_exception import DocumentPortalException


class FaissManager:
    """Create, load, and update FAISS indexes with duplicate prevention."""

    def __init__(self, index_dir: Path, model_loader: Optional[ModelLoader] = None):
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.meta_path = self.index_dir / "ingested_meta.json"
        self._meta = {"rows": {}}

        if self.meta_path.exists():
            try:
                self._meta = json.loads(self.meta_path.read_text(encoding="utf-8")) or {"rows": {}}
            except Exception as e:
                log.warning("Could not read FAISS metadata; starting fresh", error=str(e))

        self._meta.setdefault("rows", {})
        self.model_loader = model_loader or ModelLoader()
        self.emb = self.model_loader.load_embeddings()
        self.vs: Optional[FAISS] = None

        log.info("FaissManager initialized", index_dir=str(self.index_dir))

    def _exists(self) -> bool:
        """Check whether the FAISS index files exist."""
        return (self.index_dir / "index.faiss").exists() and (self.index_dir / "index.pkl").exists()

    @staticmethod
    def _fingerprint(text: str, md: Dict[str, Any]) -> str:
        """Generate a unique fingerprint using source, location, and content."""
        source = Path(md.get("source") or md.get("file_path") or "unknown").stem
        source = re.sub(r"_([a-f0-9]{6})$", "", source)
        location = md.get("page", md.get("row", md.get("row_id", "unknown")))
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return f"{source}::{location}::{content_hash}"

    def _save_meta(self) -> None:
        """Save indexed chunk fingerprints to JSON."""
        self.meta_path.write_text(json.dumps(self._meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def register_existing_documents(self, docs: List[Document]) -> None:
        """Register chunks inserted during initial index creation."""
        for doc in docs:
            key = self._fingerprint(doc.page_content, doc.metadata or {})
            self._meta["rows"][key] = True

        self._save_meta()
        log.info("Initial chunk fingerprints registered", count=len(docs))

    def add_documents(self, docs: List[Document]) -> int:
        """Add only unique new chunks to the existing FAISS index."""
        if self.vs is None:
            raise RuntimeError("Call load_or_create() before add_documents().")

        new_docs, new_keys = [], []
        seen_keys = set(self._meta["rows"])

        for doc in docs:
            key = self._fingerprint(doc.page_content, doc.metadata or {})
            if key not in seen_keys:
                new_docs.append(doc)
                new_keys.append(key)
                seen_keys.add(key)

        if new_docs:
            self.vs.add_documents(new_docs)
            self.vs.save_local(str(self.index_dir))
            self._meta["rows"].update({key: True for key in new_keys})
            self._save_meta()

        log.info("FAISS documents processed", received=len(docs), added=len(new_docs),
                 skipped=len(docs) - len(new_docs))

        return len(new_docs)

    def load_or_create(self, texts: Optional[List[str]] = None,
                       metadatas: Optional[List[dict]] = None) -> FAISS:
        """Load an existing FAISS index or create a new one."""
        if self._exists():
            self.vs = FAISS.load_local(str(self.index_dir), embeddings=self.emb,
                                       allow_dangerous_deserialization=True)
            log.info("Existing FAISS index loaded", index_dir=str(self.index_dir))
            return self.vs

        if not texts:
            raise DocumentPortalException("No existing FAISS index and no data to create one", sys)

        self.vs = FAISS.from_texts(texts=texts, embedding=self.emb, metadatas=metadatas or [])
        self.vs.save_local(str(self.index_dir))
        log.info("New FAISS index created", documents=len(texts), index_dir=str(self.index_dir))

        return self.vs


# =============================================================================
# FAISS MANAGER - WORKFLOW & FLOWCHART
# =============================================================================

# NUMBERED WORKFLOW:
#
# 1. ingestion_orchestrator.py calls:
#       FaissManager(self.faiss_dir, self.model_loader)
#
# 2. This module initializes the FAISS index directory.
#
# 3. It receives the existing ModelLoader instance from:
#       utils/model_loader.py -> ModelLoader
#
# 4. It loads the configured embedding model using:
#       ModelLoader.load_embeddings()
#
# 5. It checks for existing metadata:
#       index_dir/ingested_meta.json
#
# 6. ingestion_orchestrator.py calls:
#       FaissManager._exists()
#    to check for index.faiss and index.pkl.
#
# 7. EXISTING INDEX:
#       ingestion_orchestrator.py calls load_or_create()
#       This module loads the FAISS index using FAISS.load_local().
#       Then add_documents() generates fingerprints for incoming chunks.
#       Existing fingerprints are skipped.
#       New chunks are embedded and added using FAISS.add_documents().
#       The updated index and metadata are saved.
#
# 8. NEW INDEX:
#       ingestion_orchestrator.py calls load_or_create(texts, metadatas).
#       This module creates the index using FAISS.from_texts().
#       The index is saved locally.
#       The orchestrator then calls register_existing_documents().
#       Chunk fingerprints are saved in ingested_meta.json.
#
# 9. The FAISS vector store is returned to:
#       ingestion_orchestrator.py
#
# 10. The orchestrator configures the retriever using:
#        vector_store.as_retriever()
#
# 11. The configured retriever is returned to the application/RAG pipeline.


# IMPORTANT NOTES:
#
# - ModelLoader.load_embeddings() generates vector representations through
#   the configured embedding provider.
# - FAISS indexes vectors and maintains the associated document store.
# - _fingerprint() combines source, page/row, and SHA-256 content hash.
# - ingested_meta.json stores fingerprints separately from the FAISS files.
# - Existing-index updates skip fingerprints already registered.
# - Initial index creation registers all inserted chunks after creation.
# - This module does not save uploaded files, load documents, or split them.
# - allow_dangerous_deserialization=True is used when loading the local
#   FAISS index. Only load trusted index files.


# ASCII FLOWCHART:
#
#                Document Chunks
#                       |
#                       v
#           ingestion_orchestrator.py
#                       |
#                       v
#                  FaissManager
#                       |
#                       v
#           utils/model_loader.py
#                -> load_embeddings()
#                       |
#                       v
#              Embedding Model Ready
#                       |
#                       v
#                Check FAISS Index
#                       |
#                +------+------+
#                |             |
#             Exists        Not Exists
#                |             |
#                v             v
#          load_or_create()  load_or_create()
#                |           (texts, metadatas)
#                v             |
#          FAISS.load_local()  v
#                |        FAISS.from_texts()
#                |             |
#                |             v
#                |        Save New Index
#                |             |
#                |             v
#                |   register_existing_documents()
#                |             |
#                |             v
#                |      Save Fingerprints
#                |             |
#                +------+------+
#                       |
#                       v
#             Existing Index Branch
#                       |
#                       v
#                 add_documents()
#                       |
#                       v
#               Generate Fingerprints
#                       |
#                       v
#                Check Duplicates
#                       |
#                 +-----+-----+
#                 |           |
#              Duplicate    New Chunk
#                 |           |
#                 v           v
#                Skip     Add to FAISS
#                             |
#                             v
#                       Save FAISS Index
#                             |
#                             v
#                       Save Metadata
#                             |
#                             v
#                    Return FAISS Store
#                             |
#                             v
#                 ingestion_orchestrator.py
#                             |
#                             v
#                    Configure Retriever
#
# =============================================================================
