# # core/session_store.py
# # ─────────────────────────────────────────────────────────────────────────────
# # In-memory session storage for prototype.
# # Stores: metadata, generated docs, chat history, version history, audit scores
# # Everything lives in RAM — resets on server restart (fine for prototype)
# # ─────────────────────────────────────────────────────────────────────────────

# from typing import Optional
# from datetime import datetime


# # ─── In-memory stores ────────────────────────────────────────────────────────

# _metadata_store: dict[str, dict] = {}           # dataset_id → metadata
# _docs_store: dict[str, dict] = {}               # dataset_id → {doc_type: content}
# _chat_store: dict[str, list] = {}               # dataset_id → [{"role":..,"content":..}]
# _audit_store: dict[str, dict] = {}              # dataset_id → audit_score dict
# _version_store: dict[str, list] = {}            # dataset_id → [{version, timestamp, metadata, changes}]
# _active_dataset: dict = {}                      # single active session


# # ─── Metadata ─────────────────────────────────────────────────────────────

# def save_metadata(dataset_id: str, metadata: dict):
#     _metadata_store[dataset_id] = metadata
#     _active_dataset["id"] = dataset_id
#     _active_dataset["name"] = metadata.get("dataset_name", "Unknown")


# def get_metadata(dataset_id: str) -> Optional[dict]:
#     return _metadata_store.get(dataset_id)


# def get_active_dataset_id() -> Optional[str]:
#     return _active_dataset.get("id")


# def get_active_metadata() -> Optional[dict]:
#     did = get_active_dataset_id()
#     return get_metadata(did) if did else None


# # ─── Documents ───────────────────────────────────────────────────────────────

# def save_docs(dataset_id: str, docs: dict):
#     _docs_store[dataset_id] = {
#         **docs,
#         "_generated_at": datetime.now().isoformat(),
#     }


# def get_docs(dataset_id: str) -> Optional[dict]:
#     return _docs_store.get(dataset_id)


# def get_active_docs() -> Optional[dict]:
#     did = get_active_dataset_id()
#     return get_docs(did) if did else None


# # ─── Chat history ─────────────────────────────────────────────────────────

# def append_chat(dataset_id: str, role: str, content: str):
#     if dataset_id not in _chat_store:
#         _chat_store[dataset_id] = []
#     _chat_store[dataset_id].append({"role": role, "content": content})


# def get_chat_history(dataset_id: str) -> list:
#     return _chat_store.get(dataset_id, [])


# def clear_chat(dataset_id: str):
#     _chat_store[dataset_id] = []


# # ─── Version history ──────────────────────────────────────────────────────

# def save_version(dataset_id: str, metadata: dict, changes: dict | None = None):
#     if dataset_id not in _version_store:
#         _version_store[dataset_id] = []

#     version_num = len(_version_store[dataset_id]) + 1
#     _version_store[dataset_id].append({
#         "version": f"v{version_num}",
#         "timestamp": datetime.now().isoformat(),
#         "metadata_snapshot": metadata,
#         "table_count": metadata.get("table_count", 0),
#         "measure_count": metadata.get("measure_count", 0),
#         "changes": changes or {},
#     })


# def get_versions(dataset_id: str) -> list:
#     return _version_store.get(dataset_id, [])


# def get_previous_metadata(dataset_id: str) -> Optional[dict]:
#     """Returns the second-to-last version's metadata (for diff comparison)."""
#     versions = _version_store.get(dataset_id, [])
#     if len(versions) < 2:
#         return None
#     return versions[-2]["metadata_snapshot"]


# # ─── Audit score ──────────────────────────────────────────────────────────

# def save_audit_score(dataset_id: str, score: dict):
#     _audit_store[dataset_id] = {**score, "_scored_at": datetime.now().isoformat()}


# def get_audit_score(dataset_id: str) -> Optional[dict]:
#     return _audit_store.get(dataset_id)


# # ─── Full session summary ────────────────────────────────────────────────

# def session_summary() -> dict:
#     did = get_active_dataset_id()
#     if not did:
#         return {"active": False}

#     docs = get_docs(did) or {}
#     doc_types = [k for k in docs.keys() if not k.startswith("_")]
#     audit = get_audit_score(did) or {}

#     return {
#         "active": True,
#         "dataset_id": did,
#         "dataset_name": _active_dataset.get("name", "Unknown"),
#         "docs_generated": doc_types,
#         "doc_count": len([k for k in doc_types if k != "audit_score"]),
#         "version_count": len(get_versions(did)),
#         "chat_messages": len(get_chat_history(did)),
#         "audit_score": audit.get("overall_score"),
#         "audit_grade": audit.get("grade"),
#     }



# core/session_store.py
# ─────────────────────────────────────────────────────────────────────────────
# In-memory session store for AutoDocAI
# Stores metadata, generated docs, audit scores, chat history, versions.
#
# CRITICAL FIX: docs are stored as a flat dict {doc_type: content_string}.
# Each doc_type key is independent — writing TDD does NOT overwrite BRD.
# ─────────────────────────────────────────────────────────────────────────────

import copy
from datetime import datetime
from typing import Optional

# ─── In-memory stores ─────────────────────────────────────────────────────────

# {dataset_id: metadata_dict}
_metadata_store: dict[str, dict] = {}

# {dataset_id: {doc_type: content_string}}
# e.g. {"my-ds-id": {"brd": "...", "tdd": "...", "fdd": "..."}}
_docs_store: dict[str, dict[str, str]] = {}

# {dataset_id: audit_score_dict}
_audit_store: dict[str, dict] = {}

# {dataset_id: [{role, content}, ...]}
_chat_store: dict[str, list[dict]] = {}

# {dataset_id: [version_dict, ...]}
_version_store: dict[str, list[dict]] = {}

# Most recently connected dataset_id
_active_dataset_id: Optional[str] = None


# ─── Metadata ─────────────────────────────────────────────────────────────────

def save_metadata(dataset_id: str, metadata: dict) -> None:
    global _active_dataset_id
    _metadata_store[dataset_id] = copy.deepcopy(metadata)
    _active_dataset_id = dataset_id


def get_metadata(dataset_id: str) -> Optional[dict]:
    return _metadata_store.get(dataset_id)


def get_previous_metadata(dataset_id: str) -> Optional[dict]:
    """Returns stored metadata BEFORE overwriting — call before save_metadata."""
    return _metadata_store.get(dataset_id)


def get_active_dataset_id() -> Optional[str]:
    return _active_dataset_id


# ─── Documents ────────────────────────────────────────────────────────────────
# IMPORTANT: We store each doc under its own key.
# save_docs() MERGES into existing dict, not replaces.
# This means generating TDD only updates docs["tdd"], never touches docs["brd"].

def save_docs(dataset_id: str, docs: dict) -> None:
    """
    Merge docs into the existing store for this dataset.
    Only updates keys that are present in `docs`.
    Does NOT clear other doc types.
    """
    if dataset_id not in _docs_store:
        _docs_store[dataset_id] = {}

    for doc_type, content in docs.items():
        if content:  # only save non-empty content
            _docs_store[dataset_id][doc_type] = content


def save_single_doc(dataset_id: str, doc_type: str, content: str) -> None:
    """Save a single document type — never touches other doc types."""
    if not content:
        return
    if dataset_id not in _docs_store:
        _docs_store[dataset_id] = {}
    _docs_store[dataset_id][doc_type] = content


def get_docs(dataset_id: str) -> Optional[dict]:
    """Returns a shallow copy of the docs dict for this dataset."""
    docs = _docs_store.get(dataset_id)
    if docs is None:
        return None
    return dict(docs)  # shallow copy — prevents callers from mutating store


def get_single_doc(dataset_id: str, doc_type: str) -> Optional[str]:
    """Get a single document by type."""
    docs = _docs_store.get(dataset_id, {})
    return docs.get(doc_type)


def clear_docs(dataset_id: str) -> None:
    """Clear all docs for a dataset (e.g. after a reconnect)."""
    _docs_store.pop(dataset_id, None)


# ─── Audit Score ──────────────────────────────────────────────────────────────

def save_audit_score(dataset_id: str, score: dict) -> None:
    _audit_store[dataset_id] = score


def get_audit_score(dataset_id: str) -> Optional[dict]:
    return _audit_store.get(dataset_id)


# ─── Chat History ─────────────────────────────────────────────────────────────

def get_chat_history(dataset_id: str) -> list[dict]:
    return _chat_store.get(dataset_id, [])


def append_chat(dataset_id: str, role: str, content: str) -> None:
    if dataset_id not in _chat_store:
        _chat_store[dataset_id] = []
    _chat_store[dataset_id].append({"role": role, "content": content})


def clear_chat(dataset_id: str) -> None:
    _chat_store.pop(dataset_id, None)


# ─── Version History ──────────────────────────────────────────────────────────

def save_version(dataset_id: str, metadata: dict, changes: Optional[dict] = None) -> None:
    if dataset_id not in _version_store:
        _version_store[dataset_id] = []

    version_num = len(_version_store[dataset_id]) + 1
    _version_store[dataset_id].append({
        "version": f"v{version_num}",
        "timestamp": datetime.utcnow().isoformat(),
        "table_count": metadata.get("table_count", 0),
        "measure_count": metadata.get("measure_count", 0),
        "relationship_count": metadata.get("relationship_count", 0),
        "changes": changes or {},
        "metadata_snapshot": copy.deepcopy(metadata),
    })


def get_versions(dataset_id: str) -> list[dict]:
    return _version_store.get(dataset_id, [])


# ─── Debug / Diagnostics ──────────────────────────────────────────────────────

def session_summary() -> dict:
    """Return a summary of what's in the session store — for debugging."""
    summary = {
        "active_dataset_id": _active_dataset_id,
        "datasets": {}
    }
    for ds_id in _metadata_store:
        meta = _metadata_store[ds_id]
        docs = _docs_store.get(ds_id, {})
        summary["datasets"][ds_id] = {
            "name": meta.get("dataset_name", "Unknown"),
            "tables": meta.get("table_count", 0),
            "measures": meta.get("measure_count", 0),
            "docs_stored": {
                k: {
                    "length": len(v) if isinstance(v, str) else 0,
                    "first_50_chars": (v[:50] if isinstance(v, str) else str(v)[:50]),
                }
                for k, v in docs.items()
                if not k.startswith("_")
            },
            "versions": len(_version_store.get(ds_id, [])),
            "chat_messages": len(_chat_store.get(ds_id, [])),
            "has_audit_score": ds_id in _audit_store,
        }
    return summary