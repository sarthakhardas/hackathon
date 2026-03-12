# # # # main.py
# # # # ─────────────────────────────────────────────────────────────────────────────
# # # # AutoDocAI FastAPI Backend
# # # # All routes for: metadata ingestion, doc generation, chat, diff, export
# # # # ─────────────────────────────────────────────────────────────────────────────

# # # import os
# # # import sys
# # # sys.path.insert(0, os.path.dirname(__file__))

# # # from fastapi import FastAPI, HTTPException, Query
# # # from fastapi.responses import StreamingResponse, JSONResponse
# # # from fastapi.middleware.cors import CORSMiddleware
# # # from pydantic import BaseModel
# # # from typing import Optional
# # # import io
# # # from dotenv import load_dotenv

# # # load_dotenv()

# # # from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
# # # from core.ai_client import (
# # #     generate_brd, generate_tdd, generate_fdd, generate_s2t,
# # #     generate_qa_report, generate_audit_score, generate_diff_narrative,
# # #     chat_with_metadata,
# # # )
# # # from core.change_detector import (
# # #     detect_changes, format_diff_for_display, metadata_hash,
# # # )
# # # from core.doc_exporter import to_word, to_pdf, export_all
# # # from core import session_store as store

# # # app = FastAPI(title="AutoDocAI", version="1.0.0", description="Automated Documentation for Power BI Projects")

# # # app.add_middleware(
# # #     CORSMiddleware,
# # #     allow_origins=["*"],
# # #     allow_methods=["*"],
# # #     allow_headers=["*"],
# # # )


# # # # ─── Pydantic models ─────────────────────────────────────────────────────────

# # # class ConnectRequest(BaseModel):
# # #     token: str
# # #     dataset_id: str
# # #     dataset_name: str
# # #     workspace_id: Optional[str] = None
# # #     workspace_name: str = "My Workspace"


# # # class ChatRequest(BaseModel):
# # #     question: str
# # #     dataset_id: Optional[str] = None


# # # class RegenerateRequest(BaseModel):
# # #     dataset_id: str
# # #     doc_types: list[str]  # e.g. ["brd", "tdd"]


# # # # ─── Health ──────────────────────────────────────────────────────────────────

# # # @app.get("/health")
# # # def health():
# # #     return {"status": "ok", "service": "AutoDocAI"}


# # # # ─── Power BI Connection ─────────────────────────────────────────────────────

# # # @app.get("/pbi/workspaces")
# # # def get_workspaces(token: str = Query(..., description="Bearer token from Power BI")):
# # #     """List all accessible workspaces for the given token."""
# # #     try:
# # #         workspaces = list_workspaces(token)
# # #         return {"workspaces": workspaces}
# # #     except Exception as e:
# # #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # # @app.get("/pbi/datasets")
# # # def get_datasets(
# # #     token: str = Query(...),
# # #     workspace_id: Optional[str] = Query(None)
# # # ):
# # #     """List all datasets in a workspace."""
# # #     try:
# # #         datasets = list_datasets(token, workspace_id)
# # #         return {"datasets": datasets}
# # #     except Exception as e:
# # #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # # @app.post("/connect")
# # # def connect_dataset(req: ConnectRequest):
# # #     """
# # #     Pull full metadata from a Power BI dataset and store in session.
# # #     This is the main entry point — call this first.
# # #     """
# # #     try:
# # #         metadata = pull_full_metadata(
# # #             token=req.token,
# # #             dataset_id=req.dataset_id,
# # #             dataset_name=req.dataset_name,
# # #             workspace_id=req.workspace_id,
# # #             workspace_name=req.workspace_name,
# # #         )

# # #         # Check if we already have a previous version for diff
# # #         previous = store.get_previous_metadata(req.dataset_id)
# # #         changes = None
# # #         if previous:
# # #             changes = detect_changes(previous, metadata)

# # #         # Save to session
# # #         store.save_metadata(req.dataset_id, metadata)
# # #         store.store_version(req.dataset_id, metadata, changes)

# # #         return {
# # #             "success": True,
# # #             "dataset_id": req.dataset_id,
# # #             "dataset_name": req.dataset_name,
# # #             "table_count": metadata["table_count"],
# # #             "measure_count": metadata["measure_count"],
# # #             "relationship_count": metadata["relationship_count"],
# # #             "metadata_hash": metadata_hash(metadata),
# # #             "version": f"v{len(store.get_versions(req.dataset_id))}",
# # #             "has_previous_version": previous is not None,
# # #         }
# # #     except Exception as e:
# # #         raise HTTPException(status_code=400, detail=str(e))


# # # # ─── Document Generation ─────────────────────────────────────────────────────

# # # @app.post("/generate/all")
# # # def generate_all(dataset_id: str = Query(...)):
# # #     """
# # #     Generate all 5 documents + audit score for the connected dataset.
# # #     Returns all docs in one response.
# # #     """
# # #     metadata = store.get_metadata(dataset_id)
# # #     if not metadata:
# # #         raise HTTPException(status_code=404, detail="Dataset not connected. Call /connect first.")

# # #     try:
# # #         docs = {}
# # #         docs["brd"] = generate_brd(metadata)
# # #         docs["tdd"] = generate_tdd(metadata)
# # #         docs["fdd"] = generate_fdd(metadata)
# # #         docs["s2t"] = generate_s2t(metadata)
# # #         docs["qa_report"] = generate_qa_report(metadata)

# # #         doc_status = {k: bool(v) for k, v in docs.items()}
# # #         audit = generate_audit_score(metadata, doc_status)
# # #         docs["audit_score"] = audit

# # #         store.save_docs(dataset_id, docs)
# # #         store.save_audit_score(dataset_id, audit)

# # #         return {
# # #             "success": True,
# # #             "dataset_id": dataset_id,
# # #             "docs_generated": [k for k in docs.keys() if k != "audit_score"],
# # #             "audit_score": audit.get("overall_score"),
# # #             "audit_grade": audit.get("grade"),
# # #             "docs": {k: v for k, v in docs.items() if k != "audit_score"},
# # #             "audit": audit,
# # #         }
# # #     except Exception as e:
# # #         raise HTTPException(status_code=500, detail=str(e))


# # # @app.post("/generate/{doc_type}")
# # # def generate_single(doc_type: str, dataset_id: str = Query(...)):
# # #     """Generate a single document type. doc_type: brd|tdd|fdd|s2t|qa_report|audit_score"""
# # #     metadata = store.get_metadata(dataset_id)
# # #     if not metadata:
# # #         raise HTTPException(status_code=404, detail="Dataset not connected.")

# # #     generators = {
# # #         "brd": lambda: generate_brd(metadata),
# # #         "tdd": lambda: generate_tdd(metadata),
# # #         "fdd": lambda: generate_fdd(metadata),
# # #         "s2t": lambda: generate_s2t(metadata),
# # #         "qa_report": lambda: generate_qa_report(metadata),
# # #         "audit_score": lambda: generate_audit_score(metadata, store.get_docs(dataset_id) or {}),
# # #     }

# # #     if doc_type not in generators:
# # #         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}. Choose from: {list(generators.keys())}")

# # #     try:
# # #         result = generators[doc_type]()

# # #         # Save to existing docs
# # #         existing = store.get_docs(dataset_id) or {}
# # #         existing[doc_type] = result
# # #         store.save_docs(dataset_id, existing)

# # #         if doc_type == "audit_score":
# # #             store.save_audit_score(dataset_id, result)
# # #             return {"success": True, "doc_type": doc_type, "audit": result}

# # #         return {"success": True, "doc_type": doc_type, "content": result}
# # #     except Exception as e:
# # #         raise HTTPException(status_code=500, detail=str(e))


# # # @app.post("/regenerate")
# # # def regenerate_docs(req: RegenerateRequest):
# # #     """Regenerate specific doc types (called after change detection)."""
# # #     metadata = store.get_metadata(req.dataset_id)
# # #     if not metadata:
# # #         raise HTTPException(status_code=404, detail="Dataset not connected.")

# # #     results = {}
# # #     existing = store.get_docs(req.dataset_id) or {}

# # #     for doc_type in req.doc_types:
# # #         try:
# # #             resp = generate_single.__wrapped__(doc_type, req.dataset_id) if hasattr(generate_single, '__wrapped__') else None
# # #             # Call generator directly
# # #             from core.ai_client import generate_brd, generate_tdd, generate_fdd, generate_s2t, generate_qa_report, generate_audit_score
# # #             gen_map = {
# # #                 "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# # #                 "s2t": generate_s2t, "qa_report": generate_qa_report,
# # #             }
# # #             if doc_type in gen_map:
# # #                 results[doc_type] = gen_map[doc_type](metadata)
# # #                 existing[doc_type] = results[doc_type]
# # #         except Exception as e:
# # #             results[doc_type] = f"Error: {str(e)}"

# # #     store.save_docs(req.dataset_id, existing)
# # #     return {"success": True, "regenerated": list(results.keys()), "docs": results}


# # # # ─── Retrieve docs ────────────────────────────────────────────────────────────

# # # @app.get("/docs/{dataset_id}")
# # # def get_all_docs(dataset_id: str):
# # #     """Get all generated documents for a dataset."""
# # #     docs = store.get_docs(dataset_id)
# # #     if not docs:
# # #         raise HTTPException(status_code=404, detail="No documents generated yet. Call /generate/all first.")
# # #     return {"dataset_id": dataset_id, "docs": docs}


# # # @app.get("/docs/{dataset_id}/{doc_type}")
# # # def get_doc(dataset_id: str, doc_type: str):
# # #     """Get a specific document."""
# # #     docs = store.get_docs(dataset_id)
# # #     if not docs or doc_type not in docs:
# # #         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")
# # #     return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# # # # ─── Export ──────────────────────────────────────────────────────────────────

# # # @app.get("/export/{dataset_id}/{doc_type}")
# # # def export_doc(
# # #     dataset_id: str,
# # #     doc_type: str,
# # #     fmt: str = Query("word", description="word or pdf"),
# # # ):
# # #     """Download a document as Word or PDF."""
# # #     docs = store.get_docs(dataset_id)
# # #     if not docs or doc_type not in docs:
# # #         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")

# # #     content = docs[doc_type]
# # #     if not isinstance(content, str):
# # #         raise HTTPException(status_code=400, detail="audit_score cannot be exported as a document.")

# # #     metadata = store.get_metadata(dataset_id)
# # #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"

# # #     if fmt == "pdf":
# # #         file_bytes = to_pdf(doc_type, content, dataset_name)
# # #         media_type = "application/pdf"
# # #         filename = f"{doc_type}_{dataset_name}.pdf"
# # #     else:
# # #         file_bytes = to_word(doc_type, content, dataset_name)
# # #         media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# # #         filename = f"{doc_type}_{dataset_name}.docx"

# # #     return StreamingResponse(
# # #         io.BytesIO(file_bytes),
# # #         media_type=media_type,
# # #         headers={"Content-Disposition": f"attachment; filename={filename}"},
# # #     )


# # # @app.get("/export/{dataset_id}/all/zip")
# # # def export_all_docs(dataset_id: str, fmt: str = Query("word")):
# # #     """Download all documents as a ZIP archive."""
# # #     import zipfile

# # #     docs = store.get_docs(dataset_id)
# # #     if not docs:
# # #         raise HTTPException(status_code=404, detail="No documents to export.")

# # #     metadata = store.get_metadata(dataset_id)
# # #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"

# # #     zip_buf = io.BytesIO()
# # #     with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
# # #         for doc_type, content in docs.items():
# # #             if doc_type.startswith("_") or not isinstance(content, str):
# # #                 continue
# # #             if fmt == "pdf":
# # #                 file_bytes = to_pdf(doc_type, content, dataset_name)
# # #                 zf.writestr(f"{doc_type}_{dataset_name}.pdf", file_bytes)
# # #             else:
# # #                 file_bytes = to_word(doc_type, content, dataset_name)
# # #                 zf.writestr(f"{doc_type}_{dataset_name}.docx", file_bytes)

# # #     zip_buf.seek(0)
# # #     return StreamingResponse(
# # #         zip_buf,
# # #         media_type="application/zip",
# # #         headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{dataset_name}.zip"},
# # #     )


# # # # ─── Chat ────────────────────────────────────────────────────────────────────

# # # @app.post("/chat")
# # # def chat(req: ChatRequest):
# # #     """
# # #     Chat Q&A powered by metadata context (context-window RAG).
# # #     Maintains conversation history per dataset.
# # #     """
# # #     dataset_id = req.dataset_id or store.get_active_dataset_id()
# # #     if not dataset_id:
# # #         raise HTTPException(status_code=400, detail="No active dataset. Connect one first.")

# # #     metadata = store.get_metadata(dataset_id)
# # #     if not metadata:
# # #         raise HTTPException(status_code=404, detail="Dataset metadata not found.")

# # #     history = store.get_chat_history(dataset_id)

# # #     try:
# # #         answer = chat_with_metadata(metadata, history, req.question)
# # #     except Exception as e:
# # #         raise HTTPException(status_code=500, detail=str(e))

# # #     # Save turn to history
# # #     store.append_chat(dataset_id, "user", req.question)
# # #     store.append_chat(dataset_id, "assistant", answer)

# # #     return {
# # #         "question": req.question,
# # #         "answer": answer,
# # #         "history_length": len(store.get_chat_history(dataset_id)) // 2,
# # #     }


# # # @app.get("/chat/{dataset_id}/history")
# # # def get_chat_history(dataset_id: str):
# # #     return {"history": store.get_chat_history(dataset_id)}


# # # @app.delete("/chat/{dataset_id}/clear")
# # # def clear_chat(dataset_id: str):
# # #     store.clear_chat(dataset_id)
# # #     return {"success": True, "message": "Chat history cleared."}


# # # # ─── Change Detection & Diff ─────────────────────────────────────────────────

# # # @app.post("/diff/{dataset_id}")
# # # def run_diff(dataset_id: str, token: str = Query(...)):
# # #     """
# # #     Re-pull metadata and compare against saved version.
# # #     Returns change summary + which docs need regeneration.
# # #     """
# # #     old_metadata = store.get_metadata(dataset_id)
# # #     if not old_metadata:
# # #         raise HTTPException(status_code=404, detail="No previous metadata. Connect the dataset first.")

# # #     try:
# # #         # Re-pull fresh metadata
# # #         new_metadata = pull_full_metadata(
# # #             token=token,
# # #             dataset_id=dataset_id,
# # #             dataset_name=old_metadata["dataset_name"],
# # #             workspace_id=old_metadata.get("workspace_id"),
# # #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# # #         )

# # #         changes = detect_changes(old_metadata, new_metadata)

# # #         narrative = ""
# # #         if changes["has_changes"]:
# # #             narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# # #             # Save new version
# # #             store.save_metadata(dataset_id, new_metadata)
# # #             store.store_version(dataset_id, new_metadata, changes)

# # #         return {
# # #             "has_changes": changes["has_changes"],
# # #             "change_count": changes["change_count"],
# # #             "changes": changes,
# # #             "display_summary": format_diff_for_display(changes),
# # #             "narrative": narrative,
# # #             "docs_to_regenerate": changes["docs_to_regenerate"],
# # #         }
# # #     except Exception as e:
# # #         raise HTTPException(status_code=500, detail=str(e))


# # # # ─── Version History ─────────────────────────────────────────────────────────

# # # @app.get("/versions/{dataset_id}")
# # # def get_versions(dataset_id: str):
# # #     versions = store.get_versions(dataset_id)
# # #     # Return without full metadata snapshots (too large)
# # #     summary = [{
# # #         "version": v["version"],
# # #         "timestamp": v["timestamp"],
# # #         "table_count": v["table_count"],
# # #         "measure_count": v["measure_count"],
# # #         "change_count": v.get("changes", {}).get("change_count", 0),
# # #     } for v in versions]
# # #     return {"dataset_id": dataset_id, "versions": summary}


# # # # ─── Audit Score ─────────────────────────────────────────────────────────────

# # # @app.get("/audit/{dataset_id}")
# # # def get_audit(dataset_id: str):
# # #     score = store.get_audit_score(dataset_id)
# # #     if not score:
# # #         raise HTTPException(status_code=404, detail="No audit score yet. Run /generate/all first.")
# # #     return score


# # # # ─── Session Summary ─────────────────────────────────────────────────────────

# # # @app.get("/session")
# # # def get_session():
# # #     return store.session_summary()


# # # if __name__ == "__main__":
# # #     import uvicorn
# # #     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


# # # # ─── GitHub Webhook ───────────────────────────────────────────────────────────

# # # import hmac
# # # import hashlib
# # # from fastapi import Request, BackgroundTasks

# # # WEBHOOK_LOG: list[dict] = []


# # # def _verify_github_signature(payload_bytes: bytes, signature_header: str) -> bool:
# # #     secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
# # #     if not secret:
# # #         return True  # skip verification if no secret set (fine for prototype)
# # #     if not signature_header or not signature_header.startswith("sha256="):
# # #         return False
# # #     expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
# # #     return hmac.compare_digest(expected, signature_header)


# # # def _do_regeneration(dataset_id: str, docs_to_regen: list, metadata: dict):
# # #     """Background task: regenerate only the affected docs after a push."""
# # #     from core.ai_client import (
# # #         generate_brd, generate_tdd, generate_fdd,
# # #         generate_s2t, generate_qa_report, generate_audit_score,
# # #     )
# # #     gen_map = {
# # #         "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# # #         "s2t": generate_s2t, "qa_report": generate_qa_report,
# # #     }
# # #     existing = store.get_docs(dataset_id) or {}
# # #     for doc_type in docs_to_regen:
# # #         if doc_type in gen_map:
# # #             try:
# # #                 existing[doc_type] = gen_map[doc_type](metadata)
# # #             except Exception as e:
# # #                 existing[doc_type] = f"[Regeneration error: {e}]"

# # #     doc_status = {k: bool(v) for k, v in existing.items() if not k.startswith("_")}
# # #     existing["audit_score"] = generate_audit_score(metadata, doc_status)
# # #     store.save_docs(dataset_id, existing)
# # #     store.save_audit_score(dataset_id, existing["audit_score"])


# # # @app.post("/webhook/github")
# # # async def github_webhook(request: Request, background_tasks: BackgroundTasks):
# # #     """
# # #     GitHub sends POST here on every push to main/master.
# # #     Setup: GitHub repo → Settings → Webhooks → Add webhook
# # #       Payload URL : https://YOUR-NGROK-URL.ngrok.io/webhook/github
# # #       Content type: application/json
# # #       Secret      : same as GITHUB_WEBHOOK_SECRET in .env
# # #       Events      : Just the push event
# # #     """
# # #     import datetime
# # #     payload_bytes = await request.body()
# # #     signature    = request.headers.get("X-Hub-Signature-256", "")
# # #     event_type   = request.headers.get("X-GitHub-Event", "unknown")
# # #     delivery_id  = request.headers.get("X-GitHub-Delivery", "unknown")

# # #     if not _verify_github_signature(payload_bytes, signature):
# # #         raise HTTPException(status_code=401, detail="Invalid webhook signature.")

# # #     try:
# # #         payload = await request.json()
# # #     except Exception:
# # #         payload = {}

# # #     log_entry = {
# # #         "delivery_id" : delivery_id,
# # #         "event_type"  : event_type,
# # #         "timestamp"   : datetime.datetime.now().isoformat(),
# # #         "repository"  : payload.get("repository", {}).get("full_name", "unknown"),
# # #         "pusher"      : payload.get("pusher", {}).get("name", "unknown"),
# # #         "commits"     : len(payload.get("commits", [])),
# # #         "ref"         : payload.get("ref", ""),
# # #         "status"      : "received",
# # #         "docs_regenerated": [],
# # #     }
# # #     WEBHOOK_LOG.append(log_entry)

# # #     # Only act on pushes to main or master
# # #     ref = payload.get("ref", "")
# # #     if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
# # #         log_entry["status"] = f"ignored ({event_type} / {ref})"
# # #         return {"received": True, "action": "ignored", "reason": f"Not a push to main/master"}

# # #     # Need an active connected dataset
# # #     dataset_id = store.get_active_dataset_id()
# # #     if not dataset_id:
# # #         log_entry["status"] = "skipped — no active dataset"
# # #         return {"received": True, "action": "skipped", "reason": "No dataset connected."}

# # #     old_metadata = store.get_metadata(dataset_id)
# # #     if not old_metadata:
# # #         log_entry["status"] = "skipped — no metadata"
# # #         return {"received": True, "action": "skipped"}

# # #     # Re-pull PBI metadata using the token stored in .env
# # #     pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
# # #     if not pbi_token:
# # #         log_entry["status"] = "skipped — POWERBI_WEBHOOK_TOKEN not set"
# # #         return {
# # #             "received": True, "action": "skipped",
# # #             "reason": "Add POWERBI_WEBHOOK_TOKEN to .env for auto-refresh.",
# # #         }

# # #     try:
# # #         new_metadata = pull_full_metadata(
# # #             token=pbi_token,
# # #             dataset_id=dataset_id,
# # #             dataset_name=old_metadata["dataset_name"],
# # #             workspace_id=old_metadata.get("workspace_id"),
# # #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# # #         )
# # #     except Exception as e:
# # #         log_entry["status"] = f"error: {e}"
# # #         return {"received": True, "action": "error", "reason": str(e)}

# # #     changes = detect_changes(old_metadata, new_metadata)

# # #     if not changes["has_changes"]:
# # #         log_entry["status"] = "no changes detected"
# # #         return {"received": True, "action": "no_changes"}

# # #     store.save_metadata(dataset_id, new_metadata)
# # #     store.store_version(dataset_id, new_metadata, changes)

# # #     narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# # #     docs_to_regen = changes.get("docs_to_regenerate", [])
# # #     log_entry["docs_regenerated"] = docs_to_regen
# # #     log_entry["status"] = "regenerating in background"

# # #     # Regenerate affected docs without blocking the response
# # #     background_tasks.add_task(_do_regeneration, dataset_id, docs_to_regen, new_metadata)

# # #     return {
# # #         "received"        : True,
# # #         "action"          : "regenerating",
# # #         "change_count"    : changes["change_count"],
# # #         "changes_summary" : format_diff_for_display(changes),
# # #         "narrative"       : narrative,
# # #         "docs_to_regen"   : docs_to_regen,
# # #         "delivery_id"     : delivery_id,
# # #     }


# # # @app.get("/webhook/log")
# # # def get_webhook_log():
# # #     """See all webhook events received — useful for demo / debugging."""
# # #     return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


# # # @app.delete("/webhook/log")
# # # def clear_webhook_log():
# # #     WEBHOOK_LOG.clear()
# # #     return {"cleared": True}


# # # main.py
# # # ─────────────────────────────────────────────────────────────────────────────
# # # AutoDocAI FastAPI Backend
# # # All routes for: metadata ingestion, doc generation, chat, diff, export
# # # ─────────────────────────────────────────────────────────────────────────────

# # import os
# # import sys
# # sys.path.insert(0, os.path.dirname(__file__))

# # from fastapi import FastAPI, HTTPException, Query
# # from fastapi.responses import StreamingResponse, JSONResponse
# # from fastapi.middleware.cors import CORSMiddleware
# # from pydantic import BaseModel
# # from typing import Optional
# # import io
# # from dotenv import load_dotenv

# # load_dotenv()

# # from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
# # from core.ai_client import (
# #     generate_brd, generate_tdd, generate_fdd, generate_s2t,
# #     generate_qa_report, generate_audit_score, generate_diff_narrative,
# #     chat_with_metadata,
# # )
# # from core.change_detector import (
# #     detect_changes, format_diff_for_display, metadata_hash,
# # )
# # from core.doc_exporter import to_word, to_pdf, export_all
# # from core import session_store as store

# # app = FastAPI(title="AutoDocAI", version="1.0.0", description="Automated Documentation for Power BI Projects")

# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )


# # # ─── Pydantic models ─────────────────────────────────────────────────────────

# # class ConnectRequest(BaseModel):
# #     token: str
# #     dataset_id: str
# #     dataset_name: str
# #     workspace_id: Optional[str] = None
# #     workspace_name: str = "My Workspace"


# # class ChatRequest(BaseModel):
# #     question: str
# #     dataset_id: Optional[str] = None


# # class RegenerateRequest(BaseModel):
# #     dataset_id: str
# #     doc_types: list[str]  # e.g. ["brd", "tdd"]


# # # ─── Health ──────────────────────────────────────────────────────────────────

# # @app.get("/health")
# # def health():
# #     return {"status": "ok", "service": "AutoDocAI"}


# # # ─── Power BI Connection ─────────────────────────────────────────────────────

# # @app.get("/pbi/workspaces")
# # def get_workspaces(token: str = Query(..., description="Bearer token from Power BI")):
# #     """List all accessible workspaces for the given token."""
# #     try:
# #         workspaces = list_workspaces(token)
# #         return {"workspaces": workspaces}
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # @app.get("/pbi/datasets")
# # def get_datasets(
# #     token: str = Query(...),
# #     workspace_id: Optional[str] = Query(None)
# # ):
# #     """List all datasets in a workspace."""
# #     try:
# #         datasets = list_datasets(token, workspace_id)
# #         return {"datasets": datasets}
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # @app.post("/connect")
# # def connect_dataset(req: ConnectRequest):
# #     """
# #     Pull full metadata from a Power BI dataset and store in session.
# #     This is the main entry point — call this first.
# #     """
# #     try:
# #         metadata = pull_full_metadata(
# #             token=req.token,
# #             dataset_id=req.dataset_id,
# #             dataset_name=req.dataset_name,
# #             workspace_id=req.workspace_id,
# #             workspace_name=req.workspace_name,
# #         )

# #         # Check if we already have a previous version for diff
# #         previous = store.get_previous_metadata(req.dataset_id)
# #         changes = None
# #         if previous:
# #             changes = detect_changes(previous, metadata)

# #         # Save to session
# #         store.save_metadata(req.dataset_id, metadata)
# #         store.save_version(req.dataset_id, metadata, changes)

# #         return {
# #             "success": True,
# #             "dataset_id": req.dataset_id,
# #             "dataset_name": req.dataset_name,
# #             "table_count": metadata["table_count"],
# #             "measure_count": metadata["measure_count"],
# #             "relationship_count": metadata["relationship_count"],
# #             "metadata_hash": metadata_hash(metadata),
# #             "version": f"v{len(store.get_versions(req.dataset_id))}",
# #             "has_previous_version": previous is not None,
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=str(e))


# # # ─── Document Generation ─────────────────────────────────────────────────────

# # @app.post("/generate/all")
# # def generate_all(dataset_id: str = Query(...)):
# #     """
# #     Generate all 5 documents + audit score for the connected dataset.
# #     Returns all docs in one response.
# #     """
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected. Call /connect first.")

# #     try:
# #         docs = {}
# #         docs["brd"] = generate_brd(metadata)
# #         docs["tdd"] = generate_tdd(metadata)
# #         docs["fdd"] = generate_fdd(metadata)
# #         docs["s2t"] = generate_s2t(metadata)
# #         docs["qa_report"] = generate_qa_report(metadata)

# #         doc_status = {k: bool(v) for k, v in docs.items()}
# #         audit = generate_audit_score(metadata, doc_status)
# #         docs["audit_score"] = audit

# #         store.save_docs(dataset_id, docs)
# #         store.save_audit_score(dataset_id, audit)

# #         return {
# #             "success": True,
# #             "dataset_id": dataset_id,
# #             "docs_generated": [k for k in docs.keys() if k != "audit_score"],
# #             "audit_score": audit.get("overall_score"),
# #             "audit_grade": audit.get("grade"),
# #             "docs": {k: v for k, v in docs.items() if k != "audit_score"},
# #             "audit": audit,
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # @app.post("/generate/{doc_type}")
# # def generate_single(doc_type: str, dataset_id: str = Query(...)):
# #     """Generate a single document type. doc_type: brd|tdd|fdd|s2t|qa_report|audit_score"""
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not connected. Call /connect first.")

# #     generators = {
# #         "brd": lambda: generate_brd(metadata),
# #         "tdd": lambda: generate_tdd(metadata),
# #         "fdd": lambda: generate_fdd(metadata),
# #         "s2t": lambda: generate_s2t(metadata),
# #         "qa_report": lambda: generate_qa_report(metadata),
# #         "audit_score": lambda: generate_audit_score(metadata, store.get_docs(dataset_id) or {}),
# #     }

# #     if doc_type not in generators:
# #         raise HTTPException(status_code=400, detail=f"Unknown doc type: '{doc_type}'. Choose from: {list(generators.keys())}")

# #     try:
# #         print(f"[DEBUG] Generating {doc_type} for dataset {dataset_id}...")
# #         result = generators[doc_type]()
        
# #         if not result or (isinstance(result, str) and len(result) < 10):
# #             raise HTTPException(status_code=500, detail=f"Generated {doc_type} is empty or invalid.")

# #         # Save to existing docs
# #         existing = store.get_docs(dataset_id) or {}
# #         existing[doc_type] = result
# #         store.save_docs(dataset_id, existing)
        
# #         print(f"[DEBUG] Successfully generated {doc_type}. Content length: {len(result)} chars")

# #         if doc_type == "audit_score":
# #             store.save_audit_score(dataset_id, result)
# #             return {"success": True, "doc_type": doc_type, "audit": result}

# #         return {
# #             "success": True,
# #             "doc_type": doc_type,
# #             "content": result,
# #             "content_length": len(result),
# #         }
# #     except HTTPException:
# #         raise
# #     except Exception as e:
# #         print(f"[ERROR] Failed to generate {doc_type}: {str(e)}")
# #         raise HTTPException(status_code=500, detail=f"Generation error for {doc_type}: {str(e)}")


# # @app.post("/regenerate")
# # def regenerate_docs(req: RegenerateRequest):
# #     """Regenerate specific doc types (called after change detection)."""
# #     metadata = store.get_metadata(req.dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected.")

# #     results = {}
# #     existing = store.get_docs(req.dataset_id) or {}

# #     for doc_type in req.doc_types:
# #         try:
# #             resp = generate_single.__wrapped__(doc_type, req.dataset_id) if hasattr(generate_single, '__wrapped__') else None
# #             # Call generator directly
# #             from core.ai_client import generate_brd, generate_tdd, generate_fdd, generate_s2t, generate_qa_report, generate_audit_score
# #             gen_map = {
# #                 "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# #                 "s2t": generate_s2t, "qa_report": generate_qa_report,
# #             }
# #             if doc_type in gen_map:
# #                 results[doc_type] = gen_map[doc_type](metadata)
# #                 existing[doc_type] = results[doc_type]
# #         except Exception as e:
# #             results[doc_type] = f"Error: {str(e)}"

# #     store.save_docs(req.dataset_id, existing)
# #     return {"success": True, "regenerated": list(results.keys()), "docs": results}


# # # ─── Retrieve docs ────────────────────────────────────────────────────────────

# # @app.get("/docs/{dataset_id}")
# # def get_all_docs(dataset_id: str):
# #     """Get all generated documents for a dataset."""
# #     docs = store.get_docs(dataset_id)
# #     if not docs:
# #         raise HTTPException(status_code=404, detail="No documents generated yet. Call /generate/all first.")
# #     return {"dataset_id": dataset_id, "docs": docs}


# # @app.get("/docs/{dataset_id}/{doc_type}")
# # def get_doc(dataset_id: str, doc_type: str):
# #     """Get a specific document."""
# #     docs = store.get_docs(dataset_id)
# #     if not docs or doc_type not in docs:
# #         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")
# #     return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# # # ─── Export ──────────────────────────────────────────────────────────────────

# # DOC_LABELS = {
# #     "brd": "Business Requirements Document",
# #     "tdd": "Technical Design Document",
# #     "fdd": "Functional Design Document",
# #     "s2t": "Source-to-Target Mapping",
# #     "qa_report": "QA Validation Report",
# # }

# # @app.get("/export/{dataset_id}/{doc_type}")
# # def export_doc(
# #     dataset_id: str,
# #     doc_type: str,
# #     fmt: str = Query("word", description="word or pdf"),
# # ):
# #     """Download a document as Word or PDF."""
# #     # Validate doc_type
# #     valid_types = list(DOC_LABELS.keys())
# #     if doc_type not in valid_types:
# #         raise HTTPException(status_code=400, detail=f"Invalid doc_type '{doc_type}'. Must be one of: {valid_types}")
    
# #     docs = store.get_docs(dataset_id)
# #     if not docs:
# #         raise HTTPException(status_code=404, detail=f"No documents found for dataset '{dataset_id}'. Available datasets: {list(store._docs_store.keys()) if hasattr(store, '_docs_store') else 'none'}")
    
# #     # Debug: log what documents are actually stored
# #     available_docs = [k for k in docs.keys() if not k.startswith("_")]
# #     if doc_type not in docs:
# #         raise HTTPException(status_code=404, detail=f"Document type '{doc_type}' not found. Available: {available_docs}")

# #     content = docs[doc_type]
# #     if not isinstance(content, str):
# #         raise HTTPException(status_code=400, detail=f"Content for '{doc_type}' is not a valid text document (type: {type(content).__name__}).")
    
# #     if not content or len(content) < 10:
# #         raise HTTPException(status_code=400, detail=f"Document '{doc_type}' is empty or too short ({len(content)} chars).")

# #     metadata = store.get_metadata(dataset_id)
# #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    
# #     # Clean dataset name for filename
# #     clean_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip()
# #     if not clean_name:
# #         clean_name = "Unknown"

# #     try:
# #         if fmt == "pdf":
# #             file_bytes = to_pdf(doc_type, content, dataset_name)
# #             media_type = "application/pdf"
# #             doc_label = DOC_LABELS.get(doc_type, doc_type.upper())
# #             filename = f"{doc_type}_{clean_name}.pdf"
# #         else:
# #             file_bytes = to_word(doc_type, content, dataset_name)
# #             media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# #             doc_label = DOC_LABELS.get(doc_type, doc_type.upper())
# #             filename = f"{doc_type}_{clean_name}.docx"

# #         return StreamingResponse(
# #             io.BytesIO(file_bytes),
# #             media_type=media_type,
# #             headers={"Content-Disposition": f"attachment; filename={filename}"},
# #         )
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=f"Export error: {str(e)}")


# # @app.get("/export/{dataset_id}/verify")
# # def verify_docs(dataset_id: str):
# #     """Verify which documents are stored for a dataset (debug endpoint)."""
# #     docs = store.get_docs(dataset_id)
# #     if not docs:
# #         return {"dataset_id": dataset_id, "stored_docs": [], "message": "No documents found"}
    
# #     doc_status = {}
# #     for key, content in docs.items():
# #         if not key.startswith("_"):
# #             is_valid = isinstance(content, str) and len(content) > 0
# #             first_100_chars = content[:100] if isinstance(content, str) else str(content)[:100]
# #             doc_status[key] = {
# #                 "present": True,
# #                 "valid": is_valid,
# #                 "length": len(content) if isinstance(content, str) else 0,
# #                 "type": type(content).__name__,
# #                 "preview": first_100_chars
# #             }
    
# #     return {
# #         "dataset_id": dataset_id,
# #         "stored_docs": list(doc_status.keys()),
# #         "doc_details": doc_status,
# #         "total_documents": len(doc_status),
# #         "metadata": store.get_metadata(dataset_id).get("dataset_name") if store.get_metadata(dataset_id) else "Unknown"
# #     }


# # @app.post("/test/prompt/{doc_type}")
# # def test_prompt(doc_type: str, dataset_id: str = Query(...)):
# #     """Test endpoint to debug  which prompt is being used."""
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected")
    
# #     from prompts.templates import (
# #         brd_prompt, tdd_prompt, fdd_prompt,
# #         s2t_prompt, qa_report_prompt, audit_score_prompt
# #     )
    
# #     prompts_map = {
# #         "brd": brd_prompt,
# #         "tdd": tdd_prompt,
# #         "fdd": fdd_prompt,
# #         "s2t": s2t_prompt,
# #         "qa_report": qa_report_prompt,
# #     }
    
# #     if doc_type not in prompts_map:
# #         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}")
    
# #     try:
# #         if doc_type == "qa_report":
# #             system, user = prompts_map[doc_type](metadata, None)
# #         elif doc_type == "audit_score":
# #             system, user = prompts_map[doc_type](metadata, {})
# #         else:
# #             system, user = prompts_map[doc_type](metadata)
        
# #         return {
# #             "doc_type": doc_type,
# #             "system_prompt_first_200": system[:200],
# #             "user_prompt_first_200": user[:200],
# #             "system_prompt_length": len(system),
# #             "user_prompt_length": len(user),
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # @app.get("/test/generate-sample/{doc_type}")
# # def generate_sample(doc_type: str, dataset_id: str = Query(...)):
# #     """Generate a small sample to test if different doc types produce different output."""
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected")
    
# #     from core.ai_client import (
# #         generate_brd, generate_tdd, generate_fdd,
# #         generate_s2t, generate_qa_report
# #     )
    
# #     generators = {
# #         "brd": lambda: generate_brd(metadata),
# #         "tdd": lambda: generate_tdd(metadata),
# #         "fdd": lambda: generate_fdd(metadata),
# #         "s2t": lambda: generate_s2t(metadata),
# #         "qa_report": lambda: generate_qa_report(metadata),
# #     }
    
# #     if doc_type not in generators:
# #         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}")
    
# #     try:
# #         content = generators[doc_type]()
# #         return {
# #             "doc_type": doc_type,
# #             "generated": True,
# #             "content_length": len(content),
# #             "first_300_chars": content[:300],
# #             "heading_check": {
# #                 "starts_with_1_": content.strip().startswith("1."),
# #                 "has_brd_keywords": "Business Requirements" in content or "Executive Summary" in content,
# #                 "has_tdd_keywords": "Technical" in content or "Architecture" in content or "DAX" in content,
# #                 "has_fdd_keywords": "Functional Design" in content,
# #             }
# #         }
# #     except Exception as e:
# #         return {"error": str(e)}


# # @app.get("/export/{dataset_id}/all/zip")
# # def export_all_docs(dataset_id: str, fmt: str = Query("word")):
# #     """Download all documents as a ZIP archive."""
# #     import zipfile

# #     docs = store.get_docs(dataset_id)
# #     if not docs:
# #         raise HTTPException(status_code=404, detail="No documents to export.")

# #     metadata = store.get_metadata(dataset_id)
# #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    
# #     # Clean dataset name for filename
# #     clean_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip()
# #     if not clean_name:
# #         clean_name = "Unknown"

# #     zip_buf = io.BytesIO()
# #     with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
# #         for doc_type, content in docs.items():
# #             if doc_type.startswith("_") or not isinstance(content, str):
# #                 continue
# #             if fmt == "pdf":
# #                 file_bytes = to_pdf(doc_type, content, dataset_name)
# #                 zf.writestr(f"{doc_type}_{clean_name}.pdf", file_bytes)
# #             else:
# #                 file_bytes = to_word(doc_type, content, dataset_name)
# #                 zf.writestr(f"{doc_type}_{clean_name}.docx", file_bytes)

# #     zip_buf.seek(0)
# #     return StreamingResponse(
# #         zip_buf,
# #         media_type="application/zip",
# #         headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{clean_name}.zip"},
# #     )


# # # ─── Chat ────────────────────────────────────────────────────────────────────

# # @app.post("/chat")
# # def chat(req: ChatRequest):
# #     """
# #     Chat Q&A powered by metadata context (context-window RAG).
# #     Maintains conversation history per dataset.
# #     """
# #     dataset_id = req.dataset_id or store.get_active_dataset_id()
# #     if not dataset_id:
# #         raise HTTPException(status_code=400, detail="No active dataset. Connect one first.")

# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset metadata not found.")

# #     history = store.get_chat_history(dataset_id)

# #     try:
# #         answer = chat_with_metadata(metadata, history, req.question)
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))

# #     # Save turn to history
# #     store.append_chat(dataset_id, "user", req.question)
# #     store.append_chat(dataset_id, "assistant", answer)

# #     return {
# #         "question": req.question,
# #         "answer": answer,
# #         "history_length": len(store.get_chat_history(dataset_id)) // 2,
# #     }


# # @app.get("/chat/{dataset_id}/history")
# # def get_chat_history(dataset_id: str):
# #     return {"history": store.get_chat_history(dataset_id)}


# # @app.delete("/chat/{dataset_id}/clear")
# # def clear_chat(dataset_id: str):
# #     store.clear_chat(dataset_id)
# #     return {"success": True, "message": "Chat history cleared."}


# # # ─── Change Detection & Diff ─────────────────────────────────────────────────

# # @app.post("/diff/{dataset_id}")
# # def run_diff(dataset_id: str, token: str = Query(...)):
# #     """
# #     Re-pull metadata and compare against saved version.
# #     Returns change summary + which docs need regeneration.
# #     """
# #     old_metadata = store.get_metadata(dataset_id)
# #     if not old_metadata:
# #         raise HTTPException(status_code=404, detail="No previous metadata. Connect the dataset first.")

# #     try:
# #         # Re-pull fresh metadata
# #         new_metadata = pull_full_metadata(
# #             token=token,
# #             dataset_id=dataset_id,
# #             dataset_name=old_metadata["dataset_name"],
# #             workspace_id=old_metadata.get("workspace_id"),
# #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# #         )

# #         changes = detect_changes(old_metadata, new_metadata)

# #         narrative = ""
# #         if changes["has_changes"]:
# #             narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# #             # Save new version
# #             store.save_metadata(dataset_id, new_metadata)
# #             store.save_version(dataset_id, new_metadata, changes)

# #         return {
# #             "has_changes": changes["has_changes"],
# #             "change_count": changes["change_count"],
# #             "changes": changes,
# #             "display_summary": format_diff_for_display(changes),
# #             "narrative": narrative,
# #             "docs_to_regenerate": changes["docs_to_regenerate"],
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # # ─── Version History ─────────────────────────────────────────────────────────

# # @app.get("/versions/{dataset_id}")
# # def get_versions(dataset_id: str):
# #     versions = store.get_versions(dataset_id)
# #     # Return without full metadata snapshots (too large)
# #     summary = [{
# #         "version": v["version"],
# #         "timestamp": v["timestamp"],
# #         "table_count": v["table_count"],
# #         "measure_count": v["measure_count"],
# #         "change_count": v.get("changes", {}).get("change_count", 0),
# #     } for v in versions]
# #     return {"dataset_id": dataset_id, "versions": summary}


# # # ─── Audit Score ─────────────────────────────────────────────────────────────

# # @app.get("/audit/{dataset_id}")
# # def get_audit(dataset_id: str):
# #     score = store.get_audit_score(dataset_id)
# #     if not score:
# #         raise HTTPException(status_code=404, detail="No audit score yet. Run /generate/all first.")
# #     return score


# # # ─── Session Summary ─────────────────────────────────────────────────────────

# # @app.get("/session")
# # def get_session():
# #     return store.session_summary()


# # if __name__ == "__main__":
# #     import uvicorn
# #     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


# # # ─── GitHub Webhook ───────────────────────────────────────────────────────────

# # import hmac
# # import hashlib
# # from fastapi import Request, BackgroundTasks

# # WEBHOOK_LOG: list[dict] = []


# # def _verify_github_signature(payload_bytes: bytes, signature_header: str) -> bool:
# #     secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
# #     if not secret:
# #         return True  # skip verification if no secret set (fine for prototype)
# #     if not signature_header or not signature_header.startswith("sha256="):
# #         return False
# #     expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
# #     return hmac.compare_digest(expected, signature_header)


# # def _do_regeneration(dataset_id: str, docs_to_regen: list, metadata: dict):
# #     """Background task: regenerate only the affected docs after a push."""
# #     from core.ai_client import (
# #         generate_brd, generate_tdd, generate_fdd,
# #         generate_s2t, generate_qa_report, generate_audit_score,
# #     )
# #     gen_map = {
# #         "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# #         "s2t": generate_s2t, "qa_report": generate_qa_report,
# #     }
# #     existing = store.get_docs(dataset_id) or {}
# #     for doc_type in docs_to_regen:
# #         if doc_type in gen_map:
# #             try:
# #                 existing[doc_type] = gen_map[doc_type](metadata)
# #             except Exception as e:
# #                 existing[doc_type] = f"[Regeneration error: {e}]"

# #     doc_status = {k: bool(v) for k, v in existing.items() if not k.startswith("_")}
# #     existing["audit_score"] = generate_audit_score(metadata, doc_status)
# #     store.save_docs(dataset_id, existing)
# #     store.save_audit_score(dataset_id, existing["audit_score"])


# # @app.post("/webhook/github")
# # async def github_webhook(request: Request, background_tasks: BackgroundTasks):
# #     """
# #     GitHub sends POST here on every push to main/master.
# #     Setup: GitHub repo → Settings → Webhooks → Add webhook
# #       Payload URL : https://YOUR-NGROK-URL.ngrok.io/webhook/github
# #       Content type: application/json
# #       Secret      : same as GITHUB_WEBHOOK_SECRET in .env
# #       Events      : Just the push event
# #     """
# #     import datetime
# #     payload_bytes = await request.body()
# #     signature    = request.headers.get("X-Hub-Signature-256", "")
# #     event_type   = request.headers.get("X-GitHub-Event", "unknown")
# #     delivery_id  = request.headers.get("X-GitHub-Delivery", "unknown")

# #     if not _verify_github_signature(payload_bytes, signature):
# #         raise HTTPException(status_code=401, detail="Invalid webhook signature.")

# #     try:
# #         payload = await request.json()
# #     except Exception:
# #         payload = {}

# #     log_entry = {
# #         "delivery_id" : delivery_id,
# #         "event_type"  : event_type,
# #         "timestamp"   : datetime.datetime.now().isoformat(),
# #         "repository"  : payload.get("repository", {}).get("full_name", "unknown"),
# #         "pusher"      : payload.get("pusher", {}).get("name", "unknown"),
# #         "commits"     : len(payload.get("commits", [])),
# #         "ref"         : payload.get("ref", ""),
# #         "status"      : "received",
# #         "docs_regenerated": [],
# #     }
# #     WEBHOOK_LOG.append(log_entry)

# #     # Only act on pushes to main or master
# #     ref = payload.get("ref", "")
# #     if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
# #         log_entry["status"] = f"ignored ({event_type} / {ref})"
# #         return {"received": True, "action": "ignored", "reason": f"Not a push to main/master"}

# #     # Need an active connected dataset
# #     dataset_id = store.get_active_dataset_id()
# #     if not dataset_id:
# #         log_entry["status"] = "skipped — no active dataset"
# #         return {"received": True, "action": "skipped", "reason": "No dataset connected."}

# #     old_metadata = store.get_metadata(dataset_id)
# #     if not old_metadata:
# #         log_entry["status"] = "skipped — no metadata"
# #         return {"received": True, "action": "skipped"}

# #     # Re-pull PBI metadata using the token stored in .env
# #     pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
# #     if not pbi_token:
# #         log_entry["status"] = "skipped — POWERBI_WEBHOOK_TOKEN not set"
# #         return {
# #             "received": True, "action": "skipped",
# #             "reason": "Add POWERBI_WEBHOOK_TOKEN to .env for auto-refresh.",
# #         }

# #     try:
# #         new_metadata = pull_full_metadata(
# #             token=pbi_token,
# #             dataset_id=dataset_id,
# #             dataset_name=old_metadata["dataset_name"],
# #             workspace_id=old_metadata.get("workspace_id"),
# #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# #         )
# #     except Exception as e:
# #         log_entry["status"] = f"error: {e}"
# #         return {"received": True, "action": "error", "reason": str(e)}

# #     changes = detect_changes(old_metadata, new_metadata)

# #     if not changes["has_changes"]:
# #         log_entry["status"] = "no changes detected"
# #         return {"received": True, "action": "no_changes"}

# #     store.save_metadata(dataset_id, new_metadata)
# #     store.save_version(dataset_id, new_metadata, changes)

# #     narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# #     docs_to_regen = changes.get("docs_to_regenerate", [])
# #     log_entry["docs_regenerated"] = docs_to_regen
# #     log_entry["status"] = "regenerating in background"

# #     # Regenerate affected docs without blocking the response
# #     background_tasks.add_task(_do_regeneration, dataset_id, docs_to_regen, new_metadata)

# #     return {
# #         "received"        : True,
# #         "action"          : "regenerating",
# #         "change_count"    : changes["change_count"],
# #         "changes_summary" : format_diff_for_display(changes),
# #         "narrative"       : narrative,
# #         "docs_to_regen"   : docs_to_regen,
# #         "delivery_id"     : delivery_id,
# #     }


# # @app.get("/webhook/log")
# # def get_webhook_log():
# #     """See all webhook events received — useful for demo / debugging."""
# #     return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


# # @app.delete("/webhook/log")
# # def clear_webhook_log():
# #     WEBHOOK_LOG.clear()
# #     return {"cleared": True}







# # main.py
# # ─────────────────────────────────────────────────────────────────────────────
# # AutoDocAI FastAPI Backend
# # ─────────────────────────────────────────────────────────────────────────────

# import os
# import sys
# sys.path.insert(0, os.path.dirname(__file__))

# from fastapi import FastAPI, HTTPException, Query
# from fastapi.responses import StreamingResponse
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import io
# from dotenv import load_dotenv

# load_dotenv()

# from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
# from core.ai_client import (
#     generate_brd, generate_tdd, generate_fdd, generate_s2t,
#     generate_qa_report, generate_audit_score, generate_diff_narrative,
#     chat_with_metadata,
# )
# from core.change_detector import detect_changes, format_diff_for_display, metadata_hash
# from core.doc_exporter import to_word, to_pdf
# from core import session_store as store

# app = FastAPI(
#     title="AutoDocAI",
#     version="1.0.0",
#     description="Automated Documentation for Power BI Projects",
# )

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ─── Pydantic models ─────────────────────────────────────────────────────────

# class ConnectRequest(BaseModel):
#     token: str
#     dataset_id: str
#     dataset_name: str
#     workspace_id: Optional[str] = None
#     workspace_name: str = "My Workspace"


# class ChatRequest(BaseModel):
#     question: str
#     dataset_id: Optional[str] = None


# class RegenerateRequest(BaseModel):
#     dataset_id: str
#     doc_types: list[str]


# DOC_LABELS = {
#     "brd": "Business Requirements Document",
#     "tdd": "Technical Design Document",
#     "fdd": "Functional Design Document",
#     "s2t": "Source-to-Target Mapping",
#     "qa_report": "QA Validation Report",
# }

# # Map of doc_type -> generator function
# # Import at module level to avoid re-importing inside handlers
# _GENERATORS = {
#     "brd":       generate_brd,
#     "tdd":       generate_tdd,
#     "fdd":       generate_fdd,
#     "s2t":       generate_s2t,
#     "qa_report": generate_qa_report,
# }


# # ─── Health ──────────────────────────────────────────────────────────────────

# @app.get("/health")
# def health():
#     return {"status": "ok", "service": "AutoDocAI"}


# # ─── Power BI ────────────────────────────────────────────────────────────────

# @app.get("/pbi/workspaces")
# def get_workspaces(token: str = Query(...)):
#     try:
#         return {"workspaces": list_workspaces(token)}
#     except Exception as e:
#         raise HTTPException(400, f"PBI API error: {e}")


# @app.get("/pbi/datasets")
# def get_datasets(token: str = Query(...), workspace_id: Optional[str] = Query(None)):
#     try:
#         return {"datasets": list_datasets(token, workspace_id)}
#     except Exception as e:
#         raise HTTPException(400, f"PBI API error: {e}")


# @app.post("/connect")
# def connect_dataset(req: ConnectRequest):
#     try:
#         metadata = pull_full_metadata(
#             token=req.token,
#             dataset_id=req.dataset_id,
#             dataset_name=req.dataset_name,
#             workspace_id=req.workspace_id,
#             workspace_name=req.workspace_name,
#         )
#         previous = store.get_previous_metadata(req.dataset_id)
#         changes = detect_changes(previous, metadata) if previous else None
#         store.save_metadata(req.dataset_id, metadata)
#         store.save_version(req.dataset_id, metadata, changes)
#         return {
#             "success": True,
#             "dataset_id": req.dataset_id,
#             "dataset_name": req.dataset_name,
#             "table_count": metadata["table_count"],
#             "measure_count": metadata["measure_count"],
#             "relationship_count": metadata["relationship_count"],
#             "metadata_hash": metadata_hash(metadata),
#             "version": f"v{len(store.get_versions(req.dataset_id))}",
#             "has_previous_version": previous is not None,
#         }
#     except Exception as e:
#         raise HTTPException(400, str(e))


# # ─── Document Generation ─────────────────────────────────────────────────────

# @app.post("/generate/{doc_type}")
# def generate_single(doc_type: str, dataset_id: str = Query(...)):
#     """
#     Generate a single document type.
#     doc_type: brd | tdd | fdd | s2t | qa_report | audit_score
#     Returns: {"success": True, "doc_type": "...", "content": "..."}
#     """
#     if doc_type not in _GENERATORS and doc_type != "audit_score":
#         raise HTTPException(400, f"Unknown doc_type '{doc_type}'. Valid: {list(_GENERATORS.keys()) + ['audit_score']}")

#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(404, f"Dataset '{dataset_id}' not found. Call /connect first.")

#     print(f"[GEN] Starting generation of {doc_type} for dataset {dataset_id}")

#     try:
#         if doc_type == "audit_score":
#             existing_docs = store.get_docs(dataset_id) or {}
#             result = generate_audit_score(metadata, existing_docs)
#             # Save audit score
#             existing_docs["audit_score"] = result
#             store.save_docs(dataset_id, existing_docs)
#             store.save_audit_score(dataset_id, result)
#             print(f"[GEN] audit_score generated successfully")
#             return {"success": True, "doc_type": "audit_score", "audit": result}

#         # Generate the document using the mapped function
#         gen_fn = _GENERATORS[doc_type]
#         if doc_type == "qa_report":
#             content = gen_fn(metadata, None)
#         else:
#             content = gen_fn(metadata)

#         if not content or not isinstance(content, str):
#             raise ValueError(f"Generator returned empty/invalid content for {doc_type}")

#         if len(content) < 50:
#             raise ValueError(f"Generated content too short ({len(content)} chars) for {doc_type}")

#         print(f"[GEN] {doc_type} generated: {len(content)} chars. First 100: {content[:100]}")

#         # Save to session store under THIS doc_type key
#         existing = store.get_docs(dataset_id) or {}
#         existing[doc_type] = content
#         store.save_docs(dataset_id, existing)

#         return {
#             "success": True,
#             "doc_type": doc_type,
#             "content": content,
#             "content_length": len(content),
#         }

#     except HTTPException:
#         raise
#     except Exception as e:
#         print(f"[GEN ERROR] {doc_type}: {e}")
#         raise HTTPException(500, f"Generation failed for {doc_type}: {str(e)}")


# @app.post("/generate/all")
# def generate_all_post(dataset_id: str = Query(...)):
#     """Generate all 5 documents + audit score."""
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(404, "Dataset not connected. Call /connect first.")

#     docs = {}
#     errors = {}

#     for doc_type, gen_fn in _GENERATORS.items():
#         try:
#             print(f"[GEN ALL] Generating {doc_type}...")
#             if doc_type == "qa_report":
#                 content = gen_fn(metadata, None)
#             else:
#                 content = gen_fn(metadata)
#             if content and isinstance(content, str) and len(content) > 50:
#                 docs[doc_type] = content
#                 print(f"[GEN ALL] {doc_type}: {len(content)} chars")
#             else:
#                 errors[doc_type] = "Empty or too short"
#         except Exception as e:
#             errors[doc_type] = str(e)
#             print(f"[GEN ALL ERROR] {doc_type}: {e}")

#     # Audit score
#     audit = {}
#     try:
#         audit = generate_audit_score(metadata, {k: bool(v) for k, v in docs.items()})
#         docs["audit_score"] = audit
#         store.save_audit_score(dataset_id, audit)
#     except Exception as e:
#         print(f"[GEN ALL] Audit score error: {e}")

#     store.save_docs(dataset_id, docs)

#     return {
#         "success": len(docs) > 0,
#         "dataset_id": dataset_id,
#         "docs_generated": [k for k in docs if k != "audit_score"],
#         "errors": errors,
#         "audit_score": audit.get("overall_score"),
#         "audit_grade": audit.get("grade"),
#         "docs": {k: v for k, v in docs.items() if k != "audit_score" and isinstance(v, str)},
#         "audit": audit,
#     }


# # Keep GET version for backwards compatibility
# @app.get("/generate/all")
# def generate_all_get(dataset_id: str = Query(...)):
#     return generate_all_post(dataset_id)


# @app.post("/regenerate")
# def regenerate_docs(req: RegenerateRequest):
#     metadata = store.get_metadata(req.dataset_id)
#     if not metadata:
#         raise HTTPException(404, "Dataset not connected.")

#     existing = store.get_docs(req.dataset_id) or {}
#     results = {}

#     for doc_type in req.doc_types:
#         if doc_type in _GENERATORS:
#             try:
#                 gen_fn = _GENERATORS[doc_type]
#                 content = gen_fn(metadata, None) if doc_type == "qa_report" else gen_fn(metadata)
#                 results[doc_type] = content
#                 existing[doc_type] = content
#             except Exception as e:
#                 results[doc_type] = f"Error: {e}"

#     store.save_docs(req.dataset_id, existing)
#     return {"success": True, "regenerated": list(results.keys()), "docs": results}


# # ─── Retrieve docs ────────────────────────────────────────────────────────────

# @app.get("/docs/{dataset_id}")
# def get_all_docs(dataset_id: str):
#     docs = store.get_docs(dataset_id)
#     if not docs:
#         raise HTTPException(404, "No documents generated yet.")
#     return {"dataset_id": dataset_id, "docs": docs}


# @app.get("/docs/{dataset_id}/{doc_type}")
# def get_doc(dataset_id: str, doc_type: str):
#     docs = store.get_docs(dataset_id)
#     if not docs or doc_type not in docs:
#         raise HTTPException(404, f"Document '{doc_type}' not found.")
#     return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# # ─── Export ──────────────────────────────────────────────────────────────────

# @app.get("/export/{dataset_id}/{doc_type}")
# def export_doc(
#     dataset_id: str,
#     doc_type: str,
#     fmt: str = Query("word", description="word or pdf"),
# ):
#     """Export a specific document as Word or PDF."""
#     valid_types = list(DOC_LABELS.keys())
#     if doc_type not in valid_types:
#         raise HTTPException(400, f"Invalid doc_type '{doc_type}'. Must be one of: {valid_types}")

#     docs = store.get_docs(dataset_id)
#     if not docs:
#         raise HTTPException(404, f"No documents found for dataset '{dataset_id}'.")

#     if doc_type not in docs:
#         available = [k for k in docs if not k.startswith("_") and isinstance(docs[k], str)]
#         raise HTTPException(404, f"Doc '{doc_type}' not generated yet. Available: {available}")

#     content = docs[doc_type]
#     if not isinstance(content, str) or len(content) < 10:
#         raise HTTPException(400, f"Content for '{doc_type}' is empty or invalid.")

#     metadata = store.get_metadata(dataset_id)
#     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
#     clean = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip() or "Unknown"

#     try:
#         if fmt == "pdf":
#             file_bytes = to_pdf(doc_type, content, dataset_name)
#             media_type = "application/pdf"
#             filename = f"{doc_type}_{clean}.pdf"
#         else:
#             file_bytes = to_word(doc_type, content, dataset_name)
#             media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
#             filename = f"{doc_type}_{clean}.docx"

#         print(f"[EXPORT] {doc_type} as {fmt}: {len(file_bytes)} bytes, dataset={dataset_id}")
#         return StreamingResponse(
#             io.BytesIO(file_bytes),
#             media_type=media_type,
#             headers={"Content-Disposition": f"attachment; filename={filename}"},
#         )
#     except Exception as e:
#         print(f"[EXPORT ERROR] {doc_type} {fmt}: {e}")
#         raise HTTPException(500, f"Export error: {e}")


# @app.get("/export/{dataset_id}/all/zip")
# def export_all_zip(dataset_id: str, fmt: str = Query("word")):
#     import zipfile

#     docs = store.get_docs(dataset_id)
#     if not docs:
#         raise HTTPException(404, "No documents to export.")

#     metadata = store.get_metadata(dataset_id)
#     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
#     clean = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip() or "Unknown"

#     zip_buf = io.BytesIO()
#     with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
#         for doc_type, content in docs.items():
#             if doc_type.startswith("_") or doc_type == "audit_score":
#                 continue
#             if not isinstance(content, str) or not content:
#                 continue
#             if fmt == "pdf":
#                 zf.writestr(f"{doc_type}_{clean}.pdf", to_pdf(doc_type, content, dataset_name))
#             else:
#                 zf.writestr(f"{doc_type}_{clean}.docx", to_word(doc_type, content, dataset_name))

#     zip_buf.seek(0)
#     return StreamingResponse(
#         zip_buf,
#         media_type="application/zip",
#         headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{clean}.zip"},
#     )


# @app.get("/export/{dataset_id}/verify")
# def verify_docs(dataset_id: str):
#     """Debug: show what documents are stored for a dataset."""
#     docs = store.get_docs(dataset_id)
#     if not docs:
#         return {"dataset_id": dataset_id, "stored_docs": [], "message": "No documents found"}
#     status = {}
#     for k, v in docs.items():
#         if not k.startswith("_"):
#             status[k] = {
#                 "present": True,
#                 "valid": isinstance(v, str) and len(v) > 0,
#                 "length": len(v) if isinstance(v, str) else 0,
#                 "type": type(v).__name__,
#                 "preview": (v[:120] if isinstance(v, str) else str(v)[:120]),
#             }
#     return {"dataset_id": dataset_id, "doc_details": status}


# # ─── Chat ────────────────────────────────────────────────────────────────────

# @app.post("/chat")
# def chat(req: ChatRequest):
#     dataset_id = req.dataset_id or store.get_active_dataset_id()
#     if not dataset_id:
#         raise HTTPException(400, "No active dataset.")
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(404, "Dataset metadata not found.")
#     history = store.get_chat_history(dataset_id)
#     try:
#         answer = chat_with_metadata(metadata, history, req.question)
#     except Exception as e:
#         raise HTTPException(500, str(e))
#     store.append_chat(dataset_id, "user", req.question)
#     store.append_chat(dataset_id, "assistant", answer)
#     return {"question": req.question, "answer": answer,
#             "history_length": len(store.get_chat_history(dataset_id)) // 2}


# @app.get("/chat/{dataset_id}/history")
# def get_chat_history(dataset_id: str):
#     return {"history": store.get_chat_history(dataset_id)}


# @app.delete("/chat/{dataset_id}/clear")
# def clear_chat(dataset_id: str):
#     store.clear_chat(dataset_id)
#     return {"success": True}


# # ─── Diff ─────────────────────────────────────────────────────────────────────

# @app.post("/diff/{dataset_id}")
# def run_diff(dataset_id: str, token: str = Query(...)):
#     old = store.get_metadata(dataset_id)
#     if not old:
#         raise HTTPException(404, "No previous metadata.")
#     try:
#         new = pull_full_metadata(
#             token=token, dataset_id=dataset_id,
#             dataset_name=old["dataset_name"],
#             workspace_id=old.get("workspace_id"),
#             workspace_name=old.get("workspace_name", "My Workspace"),
#         )
#         changes = detect_changes(old, new)
#         narrative = ""
#         if changes["has_changes"]:
#             narrative = generate_diff_narrative(old, new, changes)
#             store.save_metadata(dataset_id, new)
#             store.save_version(dataset_id, new, changes)
#         return {
#             "has_changes": changes["has_changes"],
#             "change_count": changes["change_count"],
#             "changes": changes,
#             "display_summary": format_diff_for_display(changes),
#             "narrative": narrative,
#             "docs_to_regenerate": changes["docs_to_regenerate"],
#         }
#     except Exception as e:
#         raise HTTPException(500, str(e))


# # ─── Versions ─────────────────────────────────────────────────────────────────

# @app.get("/versions/{dataset_id}")
# def get_versions(dataset_id: str):
#     versions = store.get_versions(dataset_id)
#     return {"dataset_id": dataset_id, "versions": [{
#         "version": v["version"], "timestamp": v["timestamp"],
#         "table_count": v["table_count"], "measure_count": v["measure_count"],
#         "change_count": v.get("changes", {}).get("change_count", 0),
#     } for v in versions]}


# @app.get("/audit/{dataset_id}")
# def get_audit(dataset_id: str):
#     score = store.get_audit_score(dataset_id)
#     if not score:
#         raise HTTPException(404, "No audit score yet.")
#     return score


# @app.get("/session")
# def get_session():
#     return store.session_summary()


# # ─── GitHub Webhook ───────────────────────────────────────────────────────────

# import hmac
# import hashlib
# from fastapi import Request, BackgroundTasks

# WEBHOOK_LOG: list[dict] = []


# def _verify_github_signature(payload_bytes: bytes, sig_header: str) -> bool:
#     secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
#     if not secret:
#         return True
#     if not sig_header or not sig_header.startswith("sha256="):
#         return False
#     expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
#     return hmac.compare_digest(expected, sig_header)


# def _bg_regenerate(dataset_id: str, docs_to_regen: list, metadata: dict):
#     existing = store.get_docs(dataset_id) or {}
#     for doc_type in docs_to_regen:
#         if doc_type in _GENERATORS:
#             try:
#                 gen_fn = _GENERATORS[doc_type]
#                 existing[doc_type] = gen_fn(metadata, None) if doc_type == "qa_report" else gen_fn(metadata)
#             except Exception as e:
#                 existing[doc_type] = f"[Error: {e}]"
#     existing["audit_score"] = generate_audit_score(metadata, {k: bool(v) for k, v in existing.items() if not k.startswith("_")})
#     store.save_docs(dataset_id, existing)
#     store.save_audit_score(dataset_id, existing["audit_score"])


# @app.post("/webhook/github")
# async def github_webhook(request: Request, background_tasks: BackgroundTasks):
#     import datetime
#     payload_bytes = await request.body()
#     signature   = request.headers.get("X-Hub-Signature-256", "")
#     event_type  = request.headers.get("X-GitHub-Event", "unknown")
#     delivery_id = request.headers.get("X-GitHub-Delivery", "unknown")

#     if not _verify_github_signature(payload_bytes, signature):
#         raise HTTPException(401, "Invalid webhook signature.")

#     try:
#         payload = await request.json()
#     except Exception:
#         payload = {}

#     log_entry = {
#         "delivery_id": delivery_id, "event_type": event_type,
#         "timestamp": datetime.datetime.now().isoformat(),
#         "repository": payload.get("repository", {}).get("full_name", "unknown"),
#         "pusher": payload.get("pusher", {}).get("name", "unknown"),
#         "commits": len(payload.get("commits", [])),
#         "ref": payload.get("ref", ""), "status": "received", "docs_regenerated": [],
#     }
#     WEBHOOK_LOG.append(log_entry)

#     ref = payload.get("ref", "")
#     if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
#         log_entry["status"] = f"ignored ({event_type}/{ref})"
#         return {"received": True, "action": "ignored"}

#     dataset_id = store.get_active_dataset_id()
#     if not dataset_id:
#         log_entry["status"] = "skipped — no active dataset"
#         return {"received": True, "action": "skipped"}

#     old_metadata = store.get_metadata(dataset_id)
#     pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
#     if not pbi_token:
#         log_entry["status"] = "skipped — no POWERBI_WEBHOOK_TOKEN"
#         return {"received": True, "action": "skipped"}

#     try:
#         new_metadata = pull_full_metadata(
#             token=pbi_token, dataset_id=dataset_id,
#             dataset_name=old_metadata["dataset_name"],
#             workspace_id=old_metadata.get("workspace_id"),
#             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
#         )
#     except Exception as e:
#         log_entry["status"] = f"error: {e}"
#         return {"received": True, "action": "error", "reason": str(e)}

#     changes = detect_changes(old_metadata, new_metadata)
#     if not changes["has_changes"]:
#         log_entry["status"] = "no changes"
#         return {"received": True, "action": "no_changes"}

#     store.save_metadata(dataset_id, new_metadata)
#     store.save_version(dataset_id, new_metadata, changes)
#     docs_to_regen = changes.get("docs_to_regenerate", [])
#     log_entry["docs_regenerated"] = docs_to_regen
#     log_entry["status"] = "regenerating"
#     background_tasks.add_task(_bg_regenerate, dataset_id, docs_to_regen, new_metadata)

#     return {"received": True, "action": "regenerating",
#             "change_count": changes["change_count"],
#             "docs_to_regen": docs_to_regen}


# @app.get("/webhook/log")
# def get_webhook_log():
#     return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


# @app.delete("/webhook/log")
# def clear_webhook_log():
#     WEBHOOK_LOG.clear()
#     return {"cleared": True}


# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)



# # # main.py
# # # ─────────────────────────────────────────────────────────────────────────────
# # # AutoDocAI FastAPI Backend
# # # All routes for: metadata ingestion, doc generation, chat, diff, export
# # # ─────────────────────────────────────────────────────────────────────────────

# # import os
# # import sys
# # sys.path.insert(0, os.path.dirname(__file__))

# # from fastapi import FastAPI, HTTPException, Query
# # from fastapi.responses import StreamingResponse, JSONResponse
# # from fastapi.middleware.cors import CORSMiddleware
# # from pydantic import BaseModel
# # from typing import Optional
# # import io
# # from dotenv import load_dotenv

# # load_dotenv()

# # from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
# # from core.ai_client import (
# #     generate_brd, generate_tdd, generate_fdd, generate_s2t,
# #     generate_qa_report, generate_audit_score, generate_diff_narrative,
# #     chat_with_metadata,
# # )
# # from core.change_detector import (
# #     detect_changes, format_diff_for_display, metadata_hash,
# # )
# # from core.doc_exporter import to_word, to_pdf, export_all
# # from core import session_store as store

# # app = FastAPI(title="AutoDocAI", version="1.0.0", description="Automated Documentation for Power BI Projects")

# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["*"],
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )


# # # ─── Pydantic models ─────────────────────────────────────────────────────────

# # class ConnectRequest(BaseModel):
# #     token: str
# #     dataset_id: str
# #     dataset_name: str
# #     workspace_id: Optional[str] = None
# #     workspace_name: str = "My Workspace"


# # class ChatRequest(BaseModel):
# #     question: str
# #     dataset_id: Optional[str] = None


# # class RegenerateRequest(BaseModel):
# #     dataset_id: str
# #     doc_types: list[str]  # e.g. ["brd", "tdd"]


# # # ─── Health ──────────────────────────────────────────────────────────────────

# # @app.get("/health")
# # def health():
# #     return {"status": "ok", "service": "AutoDocAI"}


# # # ─── Power BI Connection ─────────────────────────────────────────────────────

# # @app.get("/pbi/workspaces")
# # def get_workspaces(token: str = Query(..., description="Bearer token from Power BI")):
# #     """List all accessible workspaces for the given token."""
# #     try:
# #         workspaces = list_workspaces(token)
# #         return {"workspaces": workspaces}
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # @app.get("/pbi/datasets")
# # def get_datasets(
# #     token: str = Query(...),
# #     workspace_id: Optional[str] = Query(None)
# # ):
# #     """List all datasets in a workspace."""
# #     try:
# #         datasets = list_datasets(token, workspace_id)
# #         return {"datasets": datasets}
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# # @app.post("/connect")
# # def connect_dataset(req: ConnectRequest):
# #     """
# #     Pull full metadata from a Power BI dataset and store in session.
# #     This is the main entry point — call this first.
# #     """
# #     try:
# #         metadata = pull_full_metadata(
# #             token=req.token,
# #             dataset_id=req.dataset_id,
# #             dataset_name=req.dataset_name,
# #             workspace_id=req.workspace_id,
# #             workspace_name=req.workspace_name,
# #         )

# #         # Check if we already have a previous version for diff
# #         previous = store.get_previous_metadata(req.dataset_id)
# #         changes = None
# #         if previous:
# #             changes = detect_changes(previous, metadata)

# #         # Save to session
# #         store.save_metadata(req.dataset_id, metadata)
# #         store.store_version(req.dataset_id, metadata, changes)

# #         return {
# #             "success": True,
# #             "dataset_id": req.dataset_id,
# #             "dataset_name": req.dataset_name,
# #             "table_count": metadata["table_count"],
# #             "measure_count": metadata["measure_count"],
# #             "relationship_count": metadata["relationship_count"],
# #             "metadata_hash": metadata_hash(metadata),
# #             "version": f"v{len(store.get_versions(req.dataset_id))}",
# #             "has_previous_version": previous is not None,
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=400, detail=str(e))


# # # ─── Document Generation ─────────────────────────────────────────────────────

# # @app.post("/generate/all")
# # def generate_all(dataset_id: str = Query(...)):
# #     """
# #     Generate all 5 documents + audit score for the connected dataset.
# #     Returns all docs in one response.
# #     """
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected. Call /connect first.")

# #     try:
# #         docs = {}
# #         docs["brd"] = generate_brd(metadata)
# #         docs["tdd"] = generate_tdd(metadata)
# #         docs["fdd"] = generate_fdd(metadata)
# #         docs["s2t"] = generate_s2t(metadata)
# #         docs["qa_report"] = generate_qa_report(metadata)

# #         doc_status = {k: bool(v) for k, v in docs.items()}
# #         audit = generate_audit_score(metadata, doc_status)
# #         docs["audit_score"] = audit

# #         [_save_doc(dataset_id, k, v) for k, v in docs.items() if isinstance(v, str) and v]
# #         store.save_audit_score(dataset_id, audit)

# #         return {
# #             "success": True,
# #             "dataset_id": dataset_id,
# #             "docs_generated": [k for k in docs.keys() if k != "audit_score"],
# #             "audit_score": audit.get("overall_score"),
# #             "audit_grade": audit.get("grade"),
# #             "docs": {k: v for k, v in docs.items() if k != "audit_score"},
# #             "audit": audit,
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # @app.post("/generate/{doc_type}")
# # def generate_single(doc_type: str, dataset_id: str = Query(...)):
# #     """Generate a single document type. doc_type: brd|tdd|fdd|s2t|qa_report|audit_score"""
# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected.")

# #     generators = {
# #         "brd": lambda: generate_brd(metadata),
# #         "tdd": lambda: generate_tdd(metadata),
# #         "fdd": lambda: generate_fdd(metadata),
# #         "s2t": lambda: generate_s2t(metadata),
# #         "qa_report": lambda: generate_qa_report(metadata),
# #         "audit_score": lambda: generate_audit_score(metadata, _get_all_docs(dataset_id)),
# #     }

# #     if doc_type not in generators:
# #         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}. Choose from: {list(generators.keys())}")

# #     try:
# #         result = generators[doc_type]()

# #         # Save to existing docs
# #         existing = _get_all_docs(dataset_id)
# #         existing[doc_type] = result
# #         [_save_doc(dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]

# #         if doc_type == "audit_score":
# #             store.save_audit_score(dataset_id, result)
# #             return {"success": True, "doc_type": doc_type, "audit": result}

# #         return {"success": True, "doc_type": doc_type, "content": result}
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # @app.post("/regenerate")
# # def regenerate_docs(req: RegenerateRequest):
# #     """Regenerate specific doc types (called after change detection)."""
# #     metadata = store.get_metadata(req.dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset not connected.")

# #     results = {}
# #     existing = _get_all_docs(req.dataset_id)

# #     for doc_type in req.doc_types:
# #         try:
# #             resp = generate_single.__wrapped__(doc_type, req.dataset_id) if hasattr(generate_single, '__wrapped__') else None
# #             # Call generator directly
# #             from core.ai_client import generate_brd, generate_tdd, generate_fdd, generate_s2t, generate_qa_report, generate_audit_score
# #             gen_map = {
# #                 "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# #                 "s2t": generate_s2t, "qa_report": generate_qa_report,
# #             }
# #             if doc_type in gen_map:
# #                 results[doc_type] = gen_map[doc_type](metadata)
# #                 existing[doc_type] = results[doc_type]
# #         except Exception as e:
# #             results[doc_type] = f"Error: {str(e)}"

# #     [_save_doc(req.dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
# #     return {"success": True, "regenerated": list(results.keys()), "docs": results}


# # # ─── Retrieve docs ────────────────────────────────────────────────────────────

# # @app.get("/docs/{dataset_id}")
# # def get_all_docs(dataset_id: str):
# #     """Get all generated documents for a dataset."""
# #     docs = _get_all_docs(dataset_id)
# #     if not docs:
# #         raise HTTPException(status_code=404, detail="No documents generated yet. Call /generate/all first.")
# #     return {"dataset_id": dataset_id, "docs": docs}


# # @app.get("/docs/{dataset_id}/{doc_type}")
# # def get_doc(dataset_id: str, doc_type: str):
# #     """Get a specific document."""
# #     docs = _get_all_docs(dataset_id)
# #     if not docs or doc_type not in docs:
# #         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")
# #     return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# # # ─── Export ──────────────────────────────────────────────────────────────────

# # @app.get("/export/{dataset_id}/{doc_type}")
# # def export_doc(
# #     dataset_id: str,
# #     doc_type: str,
# #     fmt: str = Query("word", description="word or pdf"),
# # ):
# #     """Download a document as Word or PDF."""
# #     docs = _get_all_docs(dataset_id)
# #     if not docs or doc_type not in docs:
# #         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")

# #     content = docs[doc_type]
# #     if not isinstance(content, str):
# #         raise HTTPException(status_code=400, detail="audit_score cannot be exported as a document.")

# #     metadata = store.get_metadata(dataset_id)
# #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"

# #     if fmt == "pdf":
# #         file_bytes = to_pdf(doc_type, content, dataset_name)
# #         media_type = "application/pdf"
# #         filename = f"{doc_type}_{dataset_name}.pdf"
# #     else:
# #         file_bytes = to_word(doc_type, content, dataset_name)
# #         media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# #         filename = f"{doc_type}_{dataset_name}.docx"

# #     return StreamingResponse(
# #         io.BytesIO(file_bytes),
# #         media_type=media_type,
# #         headers={"Content-Disposition": f"attachment; filename={filename}"},
# #     )


# # @app.get("/export/{dataset_id}/all/zip")
# # def export_all_docs(dataset_id: str, fmt: str = Query("word")):
# #     """Download all documents as a ZIP archive."""
# #     import zipfile

# #     docs = _get_all_docs(dataset_id)
# #     if not docs:
# #         raise HTTPException(status_code=404, detail="No documents to export.")

# #     metadata = store.get_metadata(dataset_id)
# #     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"

# #     zip_buf = io.BytesIO()
# #     with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
# #         for doc_type, content in docs.items():
# #             if doc_type.startswith("_") or not isinstance(content, str):
# #                 continue
# #             if fmt == "pdf":
# #                 file_bytes = to_pdf(doc_type, content, dataset_name)
# #                 zf.writestr(f"{doc_type}_{dataset_name}.pdf", file_bytes)
# #             else:
# #                 file_bytes = to_word(doc_type, content, dataset_name)
# #                 zf.writestr(f"{doc_type}_{dataset_name}.docx", file_bytes)

# #     zip_buf.seek(0)
# #     return StreamingResponse(
# #         zip_buf,
# #         media_type="application/zip",
# #         headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{dataset_name}.zip"},
# #     )


# # # ─── Chat ────────────────────────────────────────────────────────────────────

# # @app.post("/chat")
# # def chat(req: ChatRequest):
# #     """
# #     Chat Q&A powered by metadata context (context-window RAG).
# #     Maintains conversation history per dataset.
# #     """
# #     dataset_id = req.dataset_id or store.get_active_dataset_id()
# #     if not dataset_id:
# #         raise HTTPException(status_code=400, detail="No active dataset. Connect one first.")

# #     metadata = store.get_metadata(dataset_id)
# #     if not metadata:
# #         raise HTTPException(status_code=404, detail="Dataset metadata not found.")

# #     history = store.get_chat_history(dataset_id)

# #     try:
# #         answer = chat_with_metadata(metadata, history, req.question)
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))

# #     # Save turn to history
# #     store.append_chat(dataset_id, "user", req.question)
# #     store.append_chat(dataset_id, "assistant", answer)

# #     return {
# #         "question": req.question,
# #         "answer": answer,
# #         "history_length": len(store.get_chat_history(dataset_id)) // 2,
# #     }


# # @app.get("/chat/{dataset_id}/history")
# # def get_chat_history(dataset_id: str):
# #     return {"history": store.get_chat_history(dataset_id)}


# # @app.delete("/chat/{dataset_id}/clear")
# # def clear_chat(dataset_id: str):
# #     store.clear_chat(dataset_id)
# #     return {"success": True, "message": "Chat history cleared."}


# # # ─── Change Detection & Diff ─────────────────────────────────────────────────

# # @app.post("/diff/{dataset_id}")
# # def run_diff(dataset_id: str, token: str = Query(...)):
# #     """
# #     Re-pull metadata and compare against saved version.
# #     Returns change summary + which docs need regeneration.
# #     """
# #     old_metadata = store.get_metadata(dataset_id)
# #     if not old_metadata:
# #         raise HTTPException(status_code=404, detail="No previous metadata. Connect the dataset first.")

# #     try:
# #         # Re-pull fresh metadata
# #         new_metadata = pull_full_metadata(
# #             token=token,
# #             dataset_id=dataset_id,
# #             dataset_name=old_metadata["dataset_name"],
# #             workspace_id=old_metadata.get("workspace_id"),
# #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# #         )

# #         changes = detect_changes(old_metadata, new_metadata)

# #         narrative = ""
# #         if changes["has_changes"]:
# #             narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# #             # Save new version
# #             store.save_metadata(dataset_id, new_metadata)
# #             store.store_version(dataset_id, new_metadata, changes)

# #         return {
# #             "has_changes": changes["has_changes"],
# #             "change_count": changes["change_count"],
# #             "changes": changes,
# #             "display_summary": format_diff_for_display(changes),
# #             "narrative": narrative,
# #             "docs_to_regenerate": changes["docs_to_regenerate"],
# #         }
# #     except Exception as e:
# #         raise HTTPException(status_code=500, detail=str(e))


# # # ─── Version History ─────────────────────────────────────────────────────────

# # @app.get("/versions/{dataset_id}")
# # def get_versions(dataset_id: str):
# #     versions = store.get_versions(dataset_id)
# #     # Return without full metadata snapshots (too large)
# #     summary = [{
# #         "version": v["version"],
# #         "timestamp": v["timestamp"],
# #         "table_count": v["table_count"],
# #         "measure_count": v["measure_count"],
# #         "change_count": v.get("changes", {}).get("change_count", 0),
# #     } for v in versions]
# #     return {"dataset_id": dataset_id, "versions": summary}


# # # ─── Audit Score ─────────────────────────────────────────────────────────────

# # @app.get("/audit/{dataset_id}")
# # def get_audit(dataset_id: str):
# #     score = store.get_audit_score(dataset_id)
# #     if not score:
# #         raise HTTPException(status_code=404, detail="No audit score yet. Run /generate/all first.")
# #     return score


# # # ─── Session Summary ─────────────────────────────────────────────────────────

# # @app.get("/session")
# # def get_session():
# #     return store.session_summary()


# # if __name__ == "__main__":
# #     import uvicorn
# #     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


# # # ─── GitHub Webhook ───────────────────────────────────────────────────────────

# # import hmac
# # import hashlib
# # from fastapi import Request, BackgroundTasks

# # WEBHOOK_LOG: list[dict] = []


# # def _verify_github_signature(payload_bytes: bytes, signature_header: str) -> bool:
# #     secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
# #     if not secret:
# #         return True  # skip verification if no secret set (fine for prototype)
# #     if not signature_header or not signature_header.startswith("sha256="):
# #         return False
# #     expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
# #     return hmac.compare_digest(expected, signature_header)


# # def _do_regeneration(dataset_id: str, docs_to_regen: list, metadata: dict):
# #     """Background task: regenerate only the affected docs after a push."""
# #     from core.ai_client import (
# #         generate_brd, generate_tdd, generate_fdd,
# #         generate_s2t, generate_qa_report, generate_audit_score,
# #     )
# #     gen_map = {
# #         "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
# #         "s2t": generate_s2t, "qa_report": generate_qa_report,
# #     }
# #     existing = _get_all_docs(dataset_id)
# #     for doc_type in docs_to_regen:
# #         if doc_type in gen_map:
# #             try:
# #                 existing[doc_type] = gen_map[doc_type](metadata)
# #             except Exception as e:
# #                 existing[doc_type] = f"[Regeneration error: {e}]"

# #     doc_status = {k: bool(v) for k, v in existing.items() if not k.startswith("_")}
# #     existing["audit_score"] = generate_audit_score(metadata, doc_status)
# #     [_save_doc(dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
# #     store.save_audit_score(dataset_id, existing["audit_score"])


# # @app.post("/webhook/github")
# # async def github_webhook(request: Request, background_tasks: BackgroundTasks):
# #     """
# #     GitHub sends POST here on every push to main/master.
# #     Setup: GitHub repo → Settings → Webhooks → Add webhook
# #       Payload URL : https://YOUR-NGROK-URL.ngrok.io/webhook/github
# #       Content type: application/json
# #       Secret      : same as GITHUB_WEBHOOK_SECRET in .env
# #       Events      : Just the push event
# #     """
# #     import datetime
# #     payload_bytes = await request.body()
# #     signature    = request.headers.get("X-Hub-Signature-256", "")
# #     event_type   = request.headers.get("X-GitHub-Event", "unknown")
# #     delivery_id  = request.headers.get("X-GitHub-Delivery", "unknown")

# #     if not _verify_github_signature(payload_bytes, signature):
# #         raise HTTPException(status_code=401, detail="Invalid webhook signature.")

# #     try:
# #         payload = await request.json()
# #     except Exception:
# #         payload = {}

# #     log_entry = {
# #         "delivery_id" : delivery_id,
# #         "event_type"  : event_type,
# #         "timestamp"   : datetime.datetime.now().isoformat(),
# #         "repository"  : payload.get("repository", {}).get("full_name", "unknown"),
# #         "pusher"      : payload.get("pusher", {}).get("name", "unknown"),
# #         "commits"     : len(payload.get("commits", [])),
# #         "ref"         : payload.get("ref", ""),
# #         "status"      : "received",
# #         "docs_regenerated": [],
# #     }
# #     WEBHOOK_LOG.append(log_entry)

# #     # Only act on pushes to main or master
# #     ref = payload.get("ref", "")
# #     if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
# #         log_entry["status"] = f"ignored ({event_type} / {ref})"
# #         return {"received": True, "action": "ignored", "reason": f"Not a push to main/master"}

# #     # Need an active connected dataset
# #     dataset_id = store.get_active_dataset_id()
# #     if not dataset_id:
# #         log_entry["status"] = "skipped — no active dataset"
# #         return {"received": True, "action": "skipped", "reason": "No dataset connected."}

# #     old_metadata = store.get_metadata(dataset_id)
# #     if not old_metadata:
# #         log_entry["status"] = "skipped — no metadata"
# #         return {"received": True, "action": "skipped"}

# #     # Re-pull PBI metadata using the token stored in .env
# #     pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
# #     if not pbi_token:
# #         log_entry["status"] = "skipped — POWERBI_WEBHOOK_TOKEN not set"
# #         return {
# #             "received": True, "action": "skipped",
# #             "reason": "Add POWERBI_WEBHOOK_TOKEN to .env for auto-refresh.",
# #         }

# #     try:
# #         new_metadata = pull_full_metadata(
# #             token=pbi_token,
# #             dataset_id=dataset_id,
# #             dataset_name=old_metadata["dataset_name"],
# #             workspace_id=old_metadata.get("workspace_id"),
# #             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
# #         )
# #     except Exception as e:
# #         log_entry["status"] = f"error: {e}"
# #         return {"received": True, "action": "error", "reason": str(e)}

# #     changes = detect_changes(old_metadata, new_metadata)

# #     if not changes["has_changes"]:
# #         log_entry["status"] = "no changes detected"
# #         return {"received": True, "action": "no_changes"}

# #     store.save_metadata(dataset_id, new_metadata)
# #     store.store_version(dataset_id, new_metadata, changes)

# #     narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
# #     docs_to_regen = changes.get("docs_to_regenerate", [])
# #     log_entry["docs_regenerated"] = docs_to_regen
# #     log_entry["status"] = "regenerating in background"

# #     # Regenerate affected docs without blocking the response
# #     background_tasks.add_task(_do_regeneration, dataset_id, docs_to_regen, new_metadata)

# #     return {
# #         "received"        : True,
# #         "action"          : "regenerating",
# #         "change_count"    : changes["change_count"],
# #         "changes_summary" : format_diff_for_display(changes),
# #         "narrative"       : narrative,
# #         "docs_to_regen"   : docs_to_regen,
# #         "delivery_id"     : delivery_id,
# #     }


# # @app.get("/webhook/log")
# # def get_webhook_log():
# #     """See all webhook events received — useful for demo / debugging."""
# #     return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


# # @app.delete("/webhook/log")
# # def clear_webhook_log():
# #     WEBHOOK_LOG.clear()
# #     return {"cleared": True}


# # main.py
# # ─────────────────────────────────────────────────────────────────────────────
# # AutoDocAI FastAPI Backend
# # All routes for: metadata ingestion, doc generation, chat, diff, export
# # ─────────────────────────────────────────────────────────────────────────────

# import os
# import sys
# sys.path.insert(0, os.path.dirname(__file__))

# from fastapi import FastAPI, HTTPException, Query
# from fastapi.responses import StreamingResponse, JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional
# import io
# from dotenv import load_dotenv

# load_dotenv()

# from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
# from core.ai_client import (
#     generate_brd, generate_tdd, generate_fdd, generate_s2t,
#     generate_qa_report, generate_audit_score, generate_diff_narrative,
#     chat_with_metadata,
# )
# from core.change_detector import (
#     detect_changes, format_diff_for_display, metadata_hash,
# )
# from core.doc_exporter import to_word, to_pdf, export_all
# from core import session_store as store

# app = FastAPI(title="AutoDocAI", version="1.0.0", description="Automated Documentation for Power BI Projects")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# # ─── Pydantic models ─────────────────────────────────────────────────────────

# class ConnectRequest(BaseModel):
#     token: str
#     dataset_id: str
#     dataset_name: str
#     workspace_id: Optional[str] = None
#     workspace_name: str = "My Workspace"


# class ChatRequest(BaseModel):
#     question: str
#     dataset_id: Optional[str] = None


# class RegenerateRequest(BaseModel):
#     dataset_id: str
#     doc_types: list[str]  # e.g. ["brd", "tdd"]


# # ─── Health ──────────────────────────────────────────────────────────────────

# @app.get("/health")
# def health():
#     return {"status": "ok", "service": "AutoDocAI"}


# # ─── Power BI Connection ─────────────────────────────────────────────────────

# @app.get("/pbi/workspaces")
# def get_workspaces(token: str = Query(..., description="Bearer token from Power BI")):
#     """List all accessible workspaces for the given token."""
#     try:
#         workspaces = list_workspaces(token)
#         return {"workspaces": workspaces}
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# @app.get("/pbi/datasets")
# def get_datasets(
#     token: str = Query(...),
#     workspace_id: Optional[str] = Query(None)
# ):
#     """List all datasets in a workspace."""
#     try:
#         datasets = list_datasets(token, workspace_id)
#         return {"datasets": datasets}
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"PBI API error: {str(e)}")


# @app.post("/connect")
# def connect_dataset(req: ConnectRequest):
#     """
#     Pull full metadata from a Power BI dataset and store in session.
#     This is the main entry point — call this first.
#     """
#     try:
#         metadata = pull_full_metadata(
#             token=req.token,
#             dataset_id=req.dataset_id,
#             dataset_name=req.dataset_name,
#             workspace_id=req.workspace_id,
#             workspace_name=req.workspace_name,
#         )

#         # Check if we already have a previous version for diff
#         previous = store.get_previous_metadata(req.dataset_id)
#         changes = None
#         if previous:
#             changes = detect_changes(previous, metadata)

#         # Save to session
#         store.save_metadata(req.dataset_id, metadata)
#         store.save_version(req.dataset_id, metadata, changes)

#         return {
#             "success": True,
#             "dataset_id": req.dataset_id,
#             "dataset_name": req.dataset_name,
#             "table_count": metadata["table_count"],
#             "measure_count": metadata["measure_count"],
#             "relationship_count": metadata["relationship_count"],
#             "metadata_hash": metadata_hash(metadata),
#             "version": f"v{len(store.get_versions(req.dataset_id))}",
#             "has_previous_version": previous is not None,
#         }
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=str(e))


# # ─── Document Generation ─────────────────────────────────────────────────────

# @app.post("/generate/all")
# def generate_all(dataset_id: str = Query(...)):
#     """
#     Generate all 5 documents + audit score for the connected dataset.
#     Returns all docs in one response.
#     """
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Dataset not connected. Call /connect first.")

#     try:
#         docs = {}
#         docs["brd"] = generate_brd(metadata)
#         docs["tdd"] = generate_tdd(metadata)
#         docs["fdd"] = generate_fdd(metadata)
#         docs["s2t"] = generate_s2t(metadata)
#         docs["qa_report"] = generate_qa_report(metadata)

#         doc_status = {k: bool(v) for k, v in docs.items()}
#         audit = generate_audit_score(metadata, doc_status)
#         docs["audit_score"] = audit

#         [_save_doc(dataset_id, k, v) for k, v in docs.items() if isinstance(v, str) and v]
#         store.save_audit_score(dataset_id, audit)

#         return {
#             "success": True,
#             "dataset_id": dataset_id,
#             "docs_generated": [k for k in docs.keys() if k != "audit_score"],
#             "audit_score": audit.get("overall_score"),
#             "audit_grade": audit.get("grade"),
#             "docs": {k: v for k, v in docs.items() if k != "audit_score"},
#             "audit": audit,
#         }
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# @app.post("/generate/{doc_type}")
# def generate_single(doc_type: str, dataset_id: str = Query(...)):
#     """Generate a single document type. doc_type: brd|tdd|fdd|s2t|qa_report|audit_score"""
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail=f"Dataset '{dataset_id}' not connected. Call /connect first.")

#     generators = {
#         "brd": lambda: generate_brd(metadata),
#         "tdd": lambda: generate_tdd(metadata),
#         "fdd": lambda: generate_fdd(metadata),
#         "s2t": lambda: generate_s2t(metadata),
#         "qa_report": lambda: generate_qa_report(metadata),
#         "audit_score": lambda: generate_audit_score(metadata, _get_all_docs(dataset_id)),
#     }

#     if doc_type not in generators:
#         raise HTTPException(status_code=400, detail=f"Unknown doc type: '{doc_type}'. Choose from: {list(generators.keys())}")

#     try:
#         print(f"[DEBUG] Generating {doc_type} for dataset {dataset_id}...")
#         result = generators[doc_type]()
        
#         if not result or (isinstance(result, str) and len(result) < 10):
#             raise HTTPException(status_code=500, detail=f"Generated {doc_type} is empty or invalid.")

#         # Save to existing docs
#         existing = _get_all_docs(dataset_id)
#         existing[doc_type] = result
#         [_save_doc(dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
        
#         print(f"[DEBUG] Successfully generated {doc_type}. Content length: {len(result)} chars")

#         if doc_type == "audit_score":
#             store.save_audit_score(dataset_id, result)
#             return {"success": True, "doc_type": doc_type, "audit": result}

#         return {
#             "success": True,
#             "doc_type": doc_type,
#             "content": result,
#             "content_length": len(result),
#         }
#     except HTTPException:
#         raise
#     except Exception as e:
#         print(f"[ERROR] Failed to generate {doc_type}: {str(e)}")
#         raise HTTPException(status_code=500, detail=f"Generation error for {doc_type}: {str(e)}")


# @app.post("/regenerate")
# def regenerate_docs(req: RegenerateRequest):
#     """Regenerate specific doc types (called after change detection)."""
#     metadata = store.get_metadata(req.dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Dataset not connected.")

#     results = {}
#     existing = _get_all_docs(req.dataset_id)

#     for doc_type in req.doc_types:
#         try:
#             resp = generate_single.__wrapped__(doc_type, req.dataset_id) if hasattr(generate_single, '__wrapped__') else None
#             # Call generator directly
#             from core.ai_client import generate_brd, generate_tdd, generate_fdd, generate_s2t, generate_qa_report, generate_audit_score
#             gen_map = {
#                 "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
#                 "s2t": generate_s2t, "qa_report": generate_qa_report,
#             }
#             if doc_type in gen_map:
#                 results[doc_type] = gen_map[doc_type](metadata)
#                 existing[doc_type] = results[doc_type]
#         except Exception as e:
#             results[doc_type] = f"Error: {str(e)}"

#     [_save_doc(req.dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
#     return {"success": True, "regenerated": list(results.keys()), "docs": results}


# # ─── Retrieve docs ────────────────────────────────────────────────────────────

# @app.get("/docs/{dataset_id}")
# def get_all_docs(dataset_id: str):
#     """Get all generated documents for a dataset."""
#     docs = _get_all_docs(dataset_id)
#     if not docs:
#         raise HTTPException(status_code=404, detail="No documents generated yet. Call /generate/all first.")
#     return {"dataset_id": dataset_id, "docs": docs}


# @app.get("/docs/{dataset_id}/{doc_type}")
# def get_doc(dataset_id: str, doc_type: str):
#     """Get a specific document."""
#     docs = _get_all_docs(dataset_id)
#     if not docs or doc_type not in docs:
#         raise HTTPException(status_code=404, detail=f"Document '{doc_type}' not found.")
#     return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# # ─── Export ──────────────────────────────────────────────────────────────────

# DOC_LABELS = {
#     "brd": "Business Requirements Document",
#     "tdd": "Technical Design Document",
#     "fdd": "Functional Design Document",
#     "s2t": "Source-to-Target Mapping",
#     "qa_report": "QA Validation Report",
# }

# @app.get("/export/{dataset_id}/{doc_type}")
# def export_doc(
#     dataset_id: str,
#     doc_type: str,
#     fmt: str = Query("word", description="word or pdf"),
# ):
#     """Download a document as Word or PDF."""
#     # Validate doc_type
#     valid_types = list(DOC_LABELS.keys())
#     if doc_type not in valid_types:
#         raise HTTPException(status_code=400, detail=f"Invalid doc_type '{doc_type}'. Must be one of: {valid_types}")
    
#     docs = _get_all_docs(dataset_id)
#     if not docs:
#         raise HTTPException(status_code=404, detail=f"No documents found for dataset '{dataset_id}'. Available datasets: {list(store._docs_store.keys()) if hasattr(store, '_docs_store') else 'none'}")
    
#     # Debug: log what documents are actually stored
#     available_docs = [k for k in docs.keys() if not k.startswith("_")]
#     if doc_type not in docs:
#         raise HTTPException(status_code=404, detail=f"Document type '{doc_type}' not found. Available: {available_docs}")

#     content = docs[doc_type]
#     if not isinstance(content, str):
#         raise HTTPException(status_code=400, detail=f"Content for '{doc_type}' is not a valid text document (type: {type(content).__name__}).")
    
#     if not content or len(content) < 10:
#         raise HTTPException(status_code=400, detail=f"Document '{doc_type}' is empty or too short ({len(content)} chars).")

#     metadata = store.get_metadata(dataset_id)
#     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    
#     # Clean dataset name for filename
#     clean_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip()
#     if not clean_name:
#         clean_name = "Unknown"

#     try:
#         if fmt == "pdf":
#             file_bytes = to_pdf(doc_type, content, dataset_name)
#             media_type = "application/pdf"
#             doc_label = DOC_LABELS.get(doc_type, doc_type.upper())
#             filename = f"{doc_type}_{clean_name}.pdf"
#         else:
#             file_bytes = to_word(doc_type, content, dataset_name)
#             media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
#             doc_label = DOC_LABELS.get(doc_type, doc_type.upper())
#             filename = f"{doc_type}_{clean_name}.docx"

#         return StreamingResponse(
#             io.BytesIO(file_bytes),
#             media_type=media_type,
#             headers={"Content-Disposition": f"attachment; filename={filename}"},
#         )
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Export error: {str(e)}")


# @app.get("/export/{dataset_id}/verify")
# def verify_docs(dataset_id: str):
#     """Verify which documents are stored for a dataset (debug endpoint)."""
#     docs = _get_all_docs(dataset_id)
#     if not docs:
#         return {"dataset_id": dataset_id, "stored_docs": [], "message": "No documents found"}
    
#     doc_status = {}
#     for key, content in docs.items():
#         if not key.startswith("_"):
#             is_valid = isinstance(content, str) and len(content) > 0
#             first_100_chars = content[:100] if isinstance(content, str) else str(content)[:100]
#             doc_status[key] = {
#                 "present": True,
#                 "valid": is_valid,
#                 "length": len(content) if isinstance(content, str) else 0,
#                 "type": type(content).__name__,
#                 "preview": first_100_chars
#             }
    
#     return {
#         "dataset_id": dataset_id,
#         "stored_docs": list(doc_status.keys()),
#         "doc_details": doc_status,
#         "total_documents": len(doc_status),
#         "metadata": store.get_metadata(dataset_id).get("dataset_name") if store.get_metadata(dataset_id) else "Unknown"
#     }


# @app.post("/test/prompt/{doc_type}")
# def test_prompt(doc_type: str, dataset_id: str = Query(...)):
#     """Test endpoint to debug  which prompt is being used."""
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Dataset not connected")
    
#     from prompts.templates import (
#         brd_prompt, tdd_prompt, fdd_prompt,
#         s2t_prompt, qa_report_prompt, audit_score_prompt
#     )
    
#     prompts_map = {
#         "brd": brd_prompt,
#         "tdd": tdd_prompt,
#         "fdd": fdd_prompt,
#         "s2t": s2t_prompt,
#         "qa_report": qa_report_prompt,
#     }
    
#     if doc_type not in prompts_map:
#         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}")
    
#     try:
#         if doc_type == "qa_report":
#             system, user = prompts_map[doc_type](metadata, None)
#         elif doc_type == "audit_score":
#             system, user = prompts_map[doc_type](metadata, {})
#         else:
#             system, user = prompts_map[doc_type](metadata)
        
#         return {
#             "doc_type": doc_type,
#             "system_prompt_first_200": system[:200],
#             "user_prompt_first_200": user[:200],
#             "system_prompt_length": len(system),
#             "user_prompt_length": len(user),
#         }
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# @app.get("/test/generate-sample/{doc_type}")
# def generate_sample(doc_type: str, dataset_id: str = Query(...)):
#     """Generate a small sample to test if different doc types produce different output."""
#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Dataset not connected")
    
#     from core.ai_client import (
#         generate_brd, generate_tdd, generate_fdd,
#         generate_s2t, generate_qa_report
#     )
    
#     generators = {
#         "brd": lambda: generate_brd(metadata),
#         "tdd": lambda: generate_tdd(metadata),
#         "fdd": lambda: generate_fdd(metadata),
#         "s2t": lambda: generate_s2t(metadata),
#         "qa_report": lambda: generate_qa_report(metadata),
#     }
    
#     if doc_type not in generators:
#         raise HTTPException(status_code=400, detail=f"Unknown doc type: {doc_type}")
    
#     try:
#         content = generators[doc_type]()
#         return {
#             "doc_type": doc_type,
#             "generated": True,
#             "content_length": len(content),
#             "first_300_chars": content[:300],
#             "heading_check": {
#                 "starts_with_1_": content.strip().startswith("1."),
#                 "has_brd_keywords": "Business Requirements" in content or "Executive Summary" in content,
#                 "has_tdd_keywords": "Technical" in content or "Architecture" in content or "DAX" in content,
#                 "has_fdd_keywords": "Functional Design" in content,
#             }
#         }
#     except Exception as e:
#         return {"error": str(e)}


# @app.get("/export/{dataset_id}/all/zip")
# def export_all_docs(dataset_id: str, fmt: str = Query("word")):
#     """Download all documents as a ZIP archive."""
#     import zipfile

#     docs = _get_all_docs(dataset_id)
#     if not docs:
#         raise HTTPException(status_code=404, detail="No documents to export.")

#     metadata = store.get_metadata(dataset_id)
#     dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    
#     # Clean dataset name for filename
#     clean_name = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip()
#     if not clean_name:
#         clean_name = "Unknown"

#     zip_buf = io.BytesIO()
#     with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
#         for doc_type, content in docs.items():
#             if doc_type.startswith("_") or not isinstance(content, str):
#                 continue
#             if fmt == "pdf":
#                 file_bytes = to_pdf(doc_type, content, dataset_name)
#                 zf.writestr(f"{doc_type}_{clean_name}.pdf", file_bytes)
#             else:
#                 file_bytes = to_word(doc_type, content, dataset_name)
#                 zf.writestr(f"{doc_type}_{clean_name}.docx", file_bytes)

#     zip_buf.seek(0)
#     return StreamingResponse(
#         zip_buf,
#         media_type="application/zip",
#         headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{clean_name}.zip"},
#     )


# # ─── Chat ────────────────────────────────────────────────────────────────────

# @app.post("/chat")
# def chat(req: ChatRequest):
#     """
#     Chat Q&A powered by metadata context (context-window RAG).
#     Maintains conversation history per dataset.
#     """
#     dataset_id = req.dataset_id or store.get_active_dataset_id()
#     if not dataset_id:
#         raise HTTPException(status_code=400, detail="No active dataset. Connect one first.")

#     metadata = store.get_metadata(dataset_id)
#     if not metadata:
#         raise HTTPException(status_code=404, detail="Dataset metadata not found.")

#     history = store.get_chat_history(dataset_id)

#     try:
#         answer = chat_with_metadata(metadata, history, req.question)
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

#     # Save turn to history
#     store.append_chat(dataset_id, "user", req.question)
#     store.append_chat(dataset_id, "assistant", answer)

#     return {
#         "question": req.question,
#         "answer": answer,
#         "history_length": len(store.get_chat_history(dataset_id)) // 2,
#     }


# @app.get("/chat/{dataset_id}/history")
# def get_chat_history(dataset_id: str):
#     return {"history": store.get_chat_history(dataset_id)}


# @app.delete("/chat/{dataset_id}/clear")
# def clear_chat(dataset_id: str):
#     store.clear_chat(dataset_id)
#     return {"success": True, "message": "Chat history cleared."}


# # ─── Change Detection & Diff ─────────────────────────────────────────────────

# @app.post("/diff/{dataset_id}")
# def run_diff(dataset_id: str, token: str = Query(...)):
#     """
#     Re-pull metadata and compare against saved version.
#     Returns change summary + which docs need regeneration.
#     """
#     old_metadata = store.get_metadata(dataset_id)
#     if not old_metadata:
#         raise HTTPException(status_code=404, detail="No previous metadata. Connect the dataset first.")

#     try:
#         # Re-pull fresh metadata
#         new_metadata = pull_full_metadata(
#             token=token,
#             dataset_id=dataset_id,
#             dataset_name=old_metadata["dataset_name"],
#             workspace_id=old_metadata.get("workspace_id"),
#             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
#         )

#         changes = detect_changes(old_metadata, new_metadata)

#         narrative = ""
#         if changes["has_changes"]:
#             narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
#             # Save new version
#             store.save_metadata(dataset_id, new_metadata)
#             store.save_version(dataset_id, new_metadata, changes)

#         return {
#             "has_changes": changes["has_changes"],
#             "change_count": changes["change_count"],
#             "changes": changes,
#             "display_summary": format_diff_for_display(changes),
#             "narrative": narrative,
#             "docs_to_regenerate": changes["docs_to_regenerate"],
#         }
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))


# # ─── Version History ─────────────────────────────────────────────────────────

# @app.get("/versions/{dataset_id}")
# def get_versions(dataset_id: str):
#     versions = store.get_versions(dataset_id)
#     # Return without full metadata snapshots (too large)
#     summary = [{
#         "version": v["version"],
#         "timestamp": v["timestamp"],
#         "table_count": v["table_count"],
#         "measure_count": v["measure_count"],
#         "change_count": v.get("changes", {}).get("change_count", 0),
#     } for v in versions]
#     return {"dataset_id": dataset_id, "versions": summary}


# # ─── Audit Score ─────────────────────────────────────────────────────────────

# @app.get("/audit/{dataset_id}")
# def get_audit(dataset_id: str):
#     score = store.get_audit_score(dataset_id)
#     if not score:
#         raise HTTPException(status_code=404, detail="No audit score yet. Run /generate/all first.")
#     return score


# # ─── Session Summary ─────────────────────────────────────────────────────────

# @app.get("/session")
# def get_session():
#     return store.session_summary()


# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


# # ─── GitHub Webhook ───────────────────────────────────────────────────────────

# import hmac
# import hashlib
# from fastapi import Request, BackgroundTasks

# WEBHOOK_LOG: list[dict] = []


# def _verify_github_signature(payload_bytes: bytes, signature_header: str) -> bool:
#     secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
#     if not secret:
#         return True  # skip verification if no secret set (fine for prototype)
#     if not signature_header or not signature_header.startswith("sha256="):
#         return False
#     expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
#     return hmac.compare_digest(expected, signature_header)


# def _do_regeneration(dataset_id: str, docs_to_regen: list, metadata: dict):
#     """Background task: regenerate only the affected docs after a push."""
#     from core.ai_client import (
#         generate_brd, generate_tdd, generate_fdd,
#         generate_s2t, generate_qa_report, generate_audit_score,
#     )
#     gen_map = {
#         "brd": generate_brd, "tdd": generate_tdd, "fdd": generate_fdd,
#         "s2t": generate_s2t, "qa_report": generate_qa_report,
#     }
#     existing = _get_all_docs(dataset_id)
#     for doc_type in docs_to_regen:
#         if doc_type in gen_map:
#             try:
#                 existing[doc_type] = gen_map[doc_type](metadata)
#             except Exception as e:
#                 existing[doc_type] = f"[Regeneration error: {e}]"

#     doc_status = {k: bool(v) for k, v in existing.items() if not k.startswith("_")}
#     existing["audit_score"] = generate_audit_score(metadata, doc_status)
#     [_save_doc(dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
#     store.save_audit_score(dataset_id, existing["audit_score"])


# @app.post("/webhook/github")
# async def github_webhook(request: Request, background_tasks: BackgroundTasks):
#     """
#     GitHub sends POST here on every push to main/master.
#     Setup: GitHub repo → Settings → Webhooks → Add webhook
#       Payload URL : https://YOUR-NGROK-URL.ngrok.io/webhook/github
#       Content type: application/json
#       Secret      : same as GITHUB_WEBHOOK_SECRET in .env
#       Events      : Just the push event
#     """
#     import datetime
#     payload_bytes = await request.body()
#     signature    = request.headers.get("X-Hub-Signature-256", "")
#     event_type   = request.headers.get("X-GitHub-Event", "unknown")
#     delivery_id  = request.headers.get("X-GitHub-Delivery", "unknown")

#     if not _verify_github_signature(payload_bytes, signature):
#         raise HTTPException(status_code=401, detail="Invalid webhook signature.")

#     try:
#         payload = await request.json()
#     except Exception:
#         payload = {}

#     log_entry = {
#         "delivery_id" : delivery_id,
#         "event_type"  : event_type,
#         "timestamp"   : datetime.datetime.now().isoformat(),
#         "repository"  : payload.get("repository", {}).get("full_name", "unknown"),
#         "pusher"      : payload.get("pusher", {}).get("name", "unknown"),
#         "commits"     : len(payload.get("commits", [])),
#         "ref"         : payload.get("ref", ""),
#         "status"      : "received",
#         "docs_regenerated": [],
#     }
#     WEBHOOK_LOG.append(log_entry)

#     # Only act on pushes to main or master
#     ref = payload.get("ref", "")
#     if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
#         log_entry["status"] = f"ignored ({event_type} / {ref})"
#         return {"received": True, "action": "ignored", "reason": f"Not a push to main/master"}

#     # Need an active connected dataset
#     dataset_id = store.get_active_dataset_id()
#     if not dataset_id:
#         log_entry["status"] = "skipped — no active dataset"
#         return {"received": True, "action": "skipped", "reason": "No dataset connected."}

#     old_metadata = store.get_metadata(dataset_id)
#     if not old_metadata:
#         log_entry["status"] = "skipped — no metadata"
#         return {"received": True, "action": "skipped"}

#     # Re-pull PBI metadata using the token stored in .env
#     pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
#     if not pbi_token:
#         log_entry["status"] = "skipped — POWERBI_WEBHOOK_TOKEN not set"
#         return {
#             "received": True, "action": "skipped",
#             "reason": "Add POWERBI_WEBHOOK_TOKEN to .env for auto-refresh.",
#         }

#     try:
#         new_metadata = pull_full_metadata(
#             token=pbi_token,
#             dataset_id=dataset_id,
#             dataset_name=old_metadata["dataset_name"],
#             workspace_id=old_metadata.get("workspace_id"),
#             workspace_name=old_metadata.get("workspace_name", "My Workspace"),
#         )
#     except Exception as e:
#         log_entry["status"] = f"error: {e}"
#         return {"received": True, "action": "error", "reason": str(e)}

#     changes = detect_changes(old_metadata, new_metadata)

#     if not changes["has_changes"]:
#         log_entry["status"] = "no changes detected"
#         return {"received": True, "action": "no_changes"}

#     store.save_metadata(dataset_id, new_metadata)
#     store.save_version(dataset_id, new_metadata, changes)

#     narrative = generate_diff_narrative(old_metadata, new_metadata, changes)
#     docs_to_regen = changes.get("docs_to_regenerate", [])
#     log_entry["docs_regenerated"] = docs_to_regen
#     log_entry["status"] = "regenerating in background"

#     # Regenerate affected docs without blocking the response
#     background_tasks.add_task(_do_regeneration, dataset_id, docs_to_regen, new_metadata)

#     return {
#         "received"        : True,
#         "action"          : "regenerating",
#         "change_count"    : changes["change_count"],
#         "changes_summary" : format_diff_for_display(changes),
#         "narrative"       : narrative,
#         "docs_to_regen"   : docs_to_regen,
#         "delivery_id"     : delivery_id,
#     }


# @app.get("/webhook/log")
# def get_webhook_log():
#     """See all webhook events received — useful for demo / debugging."""
#     return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


# @app.delete("/webhook/log")
# def clear_webhook_log():
#     WEBHOOK_LOG.clear()
#     return {"cleared": True}







# main.py
# ─────────────────────────────────────────────────────────────────────────────
# AutoDocAI FastAPI Backend
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import io
from dotenv import load_dotenv

load_dotenv()

from core.pbi_connector import pull_full_metadata, list_workspaces, list_datasets
from core.ai_client import (
    generate_brd, generate_tdd, generate_fdd, generate_s2t,
    generate_qa_report, generate_audit_score, generate_diff_narrative,
    chat_with_metadata,
)
from core.change_detector import detect_changes, format_diff_for_display, metadata_hash
from core.doc_exporter import to_word, to_pdf
from core import session_store as store

# ─── BULLETPROOF in-memory doc store ─────────────────────────────────────────
# Each dataset_id maps to {doc_type: content_string}.
# _save_doc writes ONLY the specified doc_type key — never touches others.
# This guarantees TDD never overwrites BRD, and export always returns the
# correct content for the requested doc_type.
_DOC_STORE: dict = {}

def _save_doc(dataset_id: str, doc_type: str, content: str):
    if dataset_id not in _DOC_STORE:
        _DOC_STORE[dataset_id] = {}
    _DOC_STORE[dataset_id][doc_type] = content
    print(f"[STORE] {doc_type} → {len(content)} chars | store keys: {list(_DOC_STORE[dataset_id].keys())}")

def _get_doc(dataset_id: str, doc_type: str):
    return _DOC_STORE.get(dataset_id, {}).get(doc_type)

def _get_all_docs(dataset_id: str) -> dict:
    return dict(_DOC_STORE.get(dataset_id, {}))
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AutoDocAI",
    version="1.0.0",
    description="Automated Documentation for Power BI Projects",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Pydantic models ─────────────────────────────────────────────────────────

class ConnectRequest(BaseModel):
    token: str
    dataset_id: str
    dataset_name: str
    workspace_id: Optional[str] = None
    workspace_name: str = "My Workspace"


class ChatRequest(BaseModel):
    question: str
    dataset_id: Optional[str] = None


class RegenerateRequest(BaseModel):
    dataset_id: str
    doc_types: list[str]


DOC_LABELS = {
    "brd": "Business Requirements Document",
    "tdd": "Technical Design Document",
    "fdd": "Functional Design Document",
    "s2t": "Source-to-Target Mapping",
    "qa_report": "QA Validation Report",
}

# Map of doc_type -> generator function
# Import at module level to avoid re-importing inside handlers
_GENERATORS = {
    "brd":       generate_brd,
    "tdd":       generate_tdd,
    "fdd":       generate_fdd,
    "s2t":       generate_s2t,
    "qa_report": generate_qa_report,
}


# ─── Health ──────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "AutoDocAI"}


# ─── Power BI ────────────────────────────────────────────────────────────────

@app.get("/pbi/workspaces")
def get_workspaces(token: str = Query(...)):
    try:
        return {"workspaces": list_workspaces(token)}
    except Exception as e:
        raise HTTPException(400, f"PBI API error: {e}")


@app.get("/pbi/datasets")
def get_datasets(token: str = Query(...), workspace_id: Optional[str] = Query(None)):
    try:
        return {"datasets": list_datasets(token, workspace_id)}
    except Exception as e:
        raise HTTPException(400, f"PBI API error: {e}")


@app.post("/connect")
def connect_dataset(req: ConnectRequest):
    try:
        metadata = pull_full_metadata(
            token=req.token,
            dataset_id=req.dataset_id,
            dataset_name=req.dataset_name,
            workspace_id=req.workspace_id,
            workspace_name=req.workspace_name,
        )
        previous = store.get_previous_metadata(req.dataset_id)
        changes = detect_changes(previous, metadata) if previous else None
        store.save_metadata(req.dataset_id, metadata)
        store.save_version(req.dataset_id, metadata, changes)
        return {
            "success": True,
            "dataset_id": req.dataset_id,
            "dataset_name": req.dataset_name,
            "table_count": metadata["table_count"],
            "measure_count": metadata["measure_count"],
            "relationship_count": metadata["relationship_count"],
            "metadata_hash": metadata_hash(metadata),
            "version": f"v{len(store.get_versions(req.dataset_id))}",
            "has_previous_version": previous is not None,
        }
    except Exception as e:
        raise HTTPException(400, str(e))


# ─── Document Generation ─────────────────────────────────────────────────────

@app.post("/generate/{doc_type}")
def generate_single(doc_type: str, dataset_id: str = Query(...)):
    """
    Generate a single document type.
    doc_type: brd | tdd | fdd | s2t | qa_report | audit_score
    Returns: {"success": True, "doc_type": "...", "content": "..."}
    """
    if doc_type not in _GENERATORS and doc_type != "audit_score":
        raise HTTPException(400, f"Unknown doc_type '{doc_type}'. Valid: {list(_GENERATORS.keys()) + ['audit_score']}")

    metadata = store.get_metadata(dataset_id)
    if not metadata:
        raise HTTPException(404, f"Dataset '{dataset_id}' not found. Call /connect first.")

    print(f"[GEN] Starting generation of {doc_type} for dataset {dataset_id}")

    try:
        if doc_type == "audit_score":
            existing_docs = _get_all_docs(dataset_id)
            result = generate_audit_score(metadata, existing_docs)
            # Save audit score
            existing_docs["audit_score"] = result
            [_save_doc(dataset_id, k, v) for k, v in existing_docs.items() if isinstance(v, str) and v]
            store.save_audit_score(dataset_id, result)
            print(f"[GEN] audit_score generated successfully")
            return {"success": True, "doc_type": "audit_score", "audit": result}

        # Generate the document using the mapped function
        gen_fn = _GENERATORS[doc_type]
        if doc_type == "qa_report":
            content = gen_fn(metadata, None)
        else:
            content = gen_fn(metadata)

        if not content or not isinstance(content, str):
            raise ValueError(f"Generator returned empty/invalid content for {doc_type}")

        if len(content) < 50:
            raise ValueError(f"Generated content too short ({len(content)} chars) for {doc_type}")

        print(f"[GEN] {doc_type} generated: {len(content)} chars. First 100: {content[:100]}")

        # Save ONLY this doc_type — never touch other doc types
        _save_doc(dataset_id, doc_type, content)

        return {
            "success": True,
            "doc_type": doc_type,
            "content": content,
            "content_length": len(content),
        }

    except HTTPException:
        raise
    except Exception as e:
        print(f"[GEN ERROR] {doc_type}: {e}")
        raise HTTPException(500, f"Generation failed for {doc_type}: {str(e)}")


@app.post("/generate/all")
def generate_all_post(dataset_id: str = Query(...)):
    """Generate all 5 documents + audit score."""
    metadata = store.get_metadata(dataset_id)
    if not metadata:
        raise HTTPException(404, "Dataset not connected. Call /connect first.")

    docs = {}
    errors = {}

    for doc_type, gen_fn in _GENERATORS.items():
        try:
            print(f"[GEN ALL] Generating {doc_type}...")
            if doc_type == "qa_report":
                content = gen_fn(metadata, None)
            else:
                content = gen_fn(metadata)
            if content and isinstance(content, str) and len(content) > 50:
                docs[doc_type] = content
                print(f"[GEN ALL] {doc_type}: {len(content)} chars")
            else:
                errors[doc_type] = "Empty or too short"
        except Exception as e:
            errors[doc_type] = str(e)
            print(f"[GEN ALL ERROR] {doc_type}: {e}")

    # Audit score
    audit = {}
    try:
        audit = generate_audit_score(metadata, {k: bool(v) for k, v in docs.items()})
        docs["audit_score"] = audit
        store.save_audit_score(dataset_id, audit)
    except Exception as e:
        print(f"[GEN ALL] Audit score error: {e}")

    [_save_doc(dataset_id, k, v) for k, v in docs.items() if isinstance(v, str) and v]

    return {
        "success": len(docs) > 0,
        "dataset_id": dataset_id,
        "docs_generated": [k for k in docs if k != "audit_score"],
        "errors": errors,
        "audit_score": audit.get("overall_score"),
        "audit_grade": audit.get("grade"),
        "docs": {k: v for k, v in docs.items() if k != "audit_score" and isinstance(v, str)},
        "audit": audit,
    }


# Keep GET version for backwards compatibility
@app.get("/generate/all")
def generate_all_get(dataset_id: str = Query(...)):
    return generate_all_post(dataset_id)


@app.post("/regenerate")
def regenerate_docs(req: RegenerateRequest):
    metadata = store.get_metadata(req.dataset_id)
    if not metadata:
        raise HTTPException(404, "Dataset not connected.")

    existing = _get_all_docs(req.dataset_id)
    results = {}

    for doc_type in req.doc_types:
        if doc_type in _GENERATORS:
            try:
                gen_fn = _GENERATORS[doc_type]
                content = gen_fn(metadata, None) if doc_type == "qa_report" else gen_fn(metadata)
                results[doc_type] = content
                existing[doc_type] = content
            except Exception as e:
                results[doc_type] = f"Error: {e}"

    [_save_doc(req.dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
    return {"success": True, "regenerated": list(results.keys()), "docs": results}


# ─── Retrieve docs ────────────────────────────────────────────────────────────

@app.get("/docs/{dataset_id}")
def get_all_docs(dataset_id: str):
    docs = _get_all_docs(dataset_id)
    if not docs:
        raise HTTPException(404, "No documents generated yet.")
    return {"dataset_id": dataset_id, "docs": docs}


@app.get("/docs/{dataset_id}/{doc_type}")
def get_doc(dataset_id: str, doc_type: str):
    docs = _get_all_docs(dataset_id)
    if not docs or doc_type not in docs:
        raise HTTPException(404, f"Document '{doc_type}' not found.")
    return {"dataset_id": dataset_id, "doc_type": doc_type, "content": docs[doc_type]}


# ─── Export ──────────────────────────────────────────────────────────────────

@app.get("/export/{dataset_id}/{doc_type}")
def export_doc(
    dataset_id: str,
    doc_type: str,
    fmt: str = Query("word", description="word or pdf"),
):
    """Export a specific document as Word or PDF."""
    valid_types = list(DOC_LABELS.keys())
    if doc_type not in valid_types:
        raise HTTPException(400, f"Invalid doc_type '{doc_type}'. Must be one of: {valid_types}")

    content = _get_doc(dataset_id, doc_type)
    if not content:
        available = list(_get_all_docs(dataset_id).keys())
        raise HTTPException(404, f"Doc '{doc_type}' not generated yet. Available: {available}")

    if len(content) < 10:
        raise HTTPException(400, f"Content for '{doc_type}' is empty or invalid.")

    metadata = store.get_metadata(dataset_id)
    dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    clean = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip() or "Unknown"

    try:
        if fmt == "pdf":
            file_bytes = to_pdf(doc_type, content, dataset_name)
            media_type = "application/pdf"
            filename = f"{doc_type}_{clean}.pdf"
        else:
            file_bytes = to_word(doc_type, content, dataset_name)
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            filename = f"{doc_type}_{clean}.docx"

        print(f"[EXPORT] {doc_type} as {fmt}: {len(file_bytes)} bytes, dataset={dataset_id}")
        return StreamingResponse(
            io.BytesIO(file_bytes),
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        print(f"[EXPORT ERROR] {doc_type} {fmt}: {e}")
        raise HTTPException(500, f"Export error: {e}")


@app.get("/export/{dataset_id}/all/zip")
def export_all_zip(dataset_id: str, fmt: str = Query("word")):
    import zipfile

    docs = _get_all_docs(dataset_id)
    if not docs:
        raise HTTPException(404, "No documents to export.")

    metadata = store.get_metadata(dataset_id)
    dataset_name = metadata.get("dataset_name", "Unknown") if metadata else "Unknown"
    clean = "".join(c for c in dataset_name if c.isalnum() or c in " _-").strip() or "Unknown"

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for doc_type, content in docs.items():
            if doc_type.startswith("_") or doc_type == "audit_score":
                continue
            if not isinstance(content, str) or not content:
                continue
            if fmt == "pdf":
                zf.writestr(f"{doc_type}_{clean}.pdf", to_pdf(doc_type, content, dataset_name))
            else:
                zf.writestr(f"{doc_type}_{clean}.docx", to_word(doc_type, content, dataset_name))

    zip_buf.seek(0)
    return StreamingResponse(
        zip_buf,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=AutoDocAI_{clean}.zip"},
    )


@app.get("/export/{dataset_id}/verify")
def verify_docs(dataset_id: str):
    """Debug: show what documents are stored for a dataset."""
    docs = _get_all_docs(dataset_id)
    if not docs:
        return {"dataset_id": dataset_id, "stored_docs": [], "message": "No documents found"}
    status = {}
    for k, v in docs.items():
        if not k.startswith("_"):
            status[k] = {
                "present": True,
                "valid": isinstance(v, str) and len(v) > 0,
                "length": len(v) if isinstance(v, str) else 0,
                "type": type(v).__name__,
                "preview": (v[:120] if isinstance(v, str) else str(v)[:120]),
            }
    return {"dataset_id": dataset_id, "doc_details": status}


# ─── Chat ────────────────────────────────────────────────────────────────────

@app.post("/chat")
def chat(req: ChatRequest):
    dataset_id = req.dataset_id or store.get_active_dataset_id()
    if not dataset_id:
        raise HTTPException(400, "No active dataset.")
    metadata = store.get_metadata(dataset_id)
    if not metadata:
        raise HTTPException(404, "Dataset metadata not found.")
    history = store.get_chat_history(dataset_id)
    try:
        answer = chat_with_metadata(metadata, history, req.question)
    except Exception as e:
        raise HTTPException(500, str(e))
    store.append_chat(dataset_id, "user", req.question)
    store.append_chat(dataset_id, "assistant", answer)
    return {"question": req.question, "answer": answer,
            "history_length": len(store.get_chat_history(dataset_id)) // 2}


@app.get("/chat/{dataset_id}/history")
def get_chat_history(dataset_id: str):
    return {"history": store.get_chat_history(dataset_id)}


@app.delete("/chat/{dataset_id}/clear")
def clear_chat(dataset_id: str):
    store.clear_chat(dataset_id)
    return {"success": True}


# ─── Diff ─────────────────────────────────────────────────────────────────────

@app.post("/diff/{dataset_id}")
def run_diff(dataset_id: str, token: str = Query(...)):
    old = store.get_metadata(dataset_id)
    if not old:
        raise HTTPException(404, "No previous metadata.")
    try:
        new = pull_full_metadata(
            token=token, dataset_id=dataset_id,
            dataset_name=old["dataset_name"],
            workspace_id=old.get("workspace_id"),
            workspace_name=old.get("workspace_name", "My Workspace"),
        )
        changes = detect_changes(old, new)
        narrative = ""
        if changes["has_changes"]:
            narrative = generate_diff_narrative(old, new, changes)
            store.save_metadata(dataset_id, new)
            store.save_version(dataset_id, new, changes)
        return {
            "has_changes": changes["has_changes"],
            "change_count": changes["change_count"],
            "changes": changes,
            "display_summary": format_diff_for_display(changes),
            "narrative": narrative,
            "docs_to_regenerate": changes["docs_to_regenerate"],
        }
    except Exception as e:
        raise HTTPException(500, str(e))


# ─── Versions ─────────────────────────────────────────────────────────────────

@app.get("/versions/{dataset_id}")
def get_versions(dataset_id: str):
    versions = store.get_versions(dataset_id)
    return {"dataset_id": dataset_id, "versions": [{
        "version": v["version"], "timestamp": v["timestamp"],
        "table_count": v["table_count"], "measure_count": v["measure_count"],
        "change_count": v.get("changes", {}).get("change_count", 0),
    } for v in versions]}


@app.get("/audit/{dataset_id}")
def get_audit(dataset_id: str):
    score = store.get_audit_score(dataset_id)
    if not score:
        raise HTTPException(404, "No audit score yet.")
    return score


@app.get("/session")
def get_session():
    return store.session_summary()


# ─── GitHub Webhook ───────────────────────────────────────────────────────────

import hmac
import hashlib
from fastapi import Request, BackgroundTasks

WEBHOOK_LOG: list[dict] = []


def _verify_github_signature(payload_bytes: bytes, sig_header: str) -> bool:
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if not secret:
        return True
    if not sig_header or not sig_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig_header)


def _bg_regenerate(dataset_id: str, docs_to_regen: list, metadata: dict):
    existing = _get_all_docs(dataset_id)
    for doc_type in docs_to_regen:
        if doc_type in _GENERATORS:
            try:
                gen_fn = _GENERATORS[doc_type]
                existing[doc_type] = gen_fn(metadata, None) if doc_type == "qa_report" else gen_fn(metadata)
            except Exception as e:
                existing[doc_type] = f"[Error: {e}]"
    existing["audit_score"] = generate_audit_score(metadata, {k: bool(v) for k, v in existing.items() if not k.startswith("_")})
    [_save_doc(dataset_id, k, v) for k, v in existing.items() if isinstance(v, str) and v]
    store.save_audit_score(dataset_id, existing["audit_score"])


@app.post("/webhook/github")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    import datetime
    payload_bytes = await request.body()
    signature   = request.headers.get("X-Hub-Signature-256", "")
    event_type  = request.headers.get("X-GitHub-Event", "unknown")
    delivery_id = request.headers.get("X-GitHub-Delivery", "unknown")

    if not _verify_github_signature(payload_bytes, signature):
        raise HTTPException(401, "Invalid webhook signature.")

    try:
        payload = await request.json()
    except Exception:
        payload = {}

    log_entry = {
        "delivery_id": delivery_id, "event_type": event_type,
        "timestamp": datetime.datetime.now().isoformat(),
        "repository": payload.get("repository", {}).get("full_name", "unknown"),
        "pusher": payload.get("pusher", {}).get("name", "unknown"),
        "commits": len(payload.get("commits", [])),
        "ref": payload.get("ref", ""), "status": "received", "docs_regenerated": [],
    }
    WEBHOOK_LOG.append(log_entry)

    ref = payload.get("ref", "")
    if event_type != "push" or ref not in ("refs/heads/main", "refs/heads/master"):
        log_entry["status"] = f"ignored ({event_type}/{ref})"
        return {"received": True, "action": "ignored"}

    dataset_id = store.get_active_dataset_id()
    if not dataset_id:
        log_entry["status"] = "skipped — no active dataset"
        return {"received": True, "action": "skipped"}

    old_metadata = store.get_metadata(dataset_id)
    pbi_token = os.getenv("POWERBI_WEBHOOK_TOKEN", "")
    if not pbi_token:
        log_entry["status"] = "skipped — no POWERBI_WEBHOOK_TOKEN"
        return {"received": True, "action": "skipped"}

    try:
        new_metadata = pull_full_metadata(
            token=pbi_token, dataset_id=dataset_id,
            dataset_name=old_metadata["dataset_name"],
            workspace_id=old_metadata.get("workspace_id"),
            workspace_name=old_metadata.get("workspace_name", "My Workspace"),
        )
    except Exception as e:
        log_entry["status"] = f"error: {e}"
        return {"received": True, "action": "error", "reason": str(e)}

    changes = detect_changes(old_metadata, new_metadata)
    if not changes["has_changes"]:
        log_entry["status"] = "no changes"
        return {"received": True, "action": "no_changes"}

    store.save_metadata(dataset_id, new_metadata)
    store.save_version(dataset_id, new_metadata, changes)
    docs_to_regen = changes.get("docs_to_regenerate", [])
    log_entry["docs_regenerated"] = docs_to_regen
    log_entry["status"] = "regenerating"
    background_tasks.add_task(_bg_regenerate, dataset_id, docs_to_regen, new_metadata)

    return {"received": True, "action": "regenerating",
            "change_count": changes["change_count"],
            "docs_to_regen": docs_to_regen}


@app.get("/webhook/log")
def get_webhook_log():
    return {"events": list(reversed(WEBHOOK_LOG)), "total": len(WEBHOOK_LOG)}


@app.delete("/webhook/log")
def clear_webhook_log():
    WEBHOOK_LOG.clear()
    return {"cleared": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)