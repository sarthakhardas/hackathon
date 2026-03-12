# # app.py  —  AutoDocAI Streamlit Prototype
# # ─────────────────────────────────────────────────────────────────────────────
# # Run with: streamlit run app.py
# # This calls the FastAPI backend at localhost:8000
# # Start backend first: python main.py
# # ─────────────────────────────────────────────────────────────────────────────

# import streamlit as st
# import requests
# import json
# import time
# from datetime import datetime

# API = "http://localhost:8000"

# st.set_page_config(
#     page_title="AutoDocAI",
#     page_icon="📄",
#     layout="wide",
#     initial_sidebar_state="expanded",
# )

# # ─── Styles ──────────────────────────────────────────────────────────────────
# st.markdown("""
# <style>
#     .main-header { font-size: 2.2rem; font-weight: 800; color: #C0392B; margin-bottom: 0; }
#     .sub-header  { font-size: 1rem; color: #64748B; margin-top: 0; margin-bottom: 1.5rem; }
#     .metric-card { background: #F4F6F8; border-left: 4px solid #C0392B;
#                    padding: 0.8rem 1rem; border-radius: 4px; margin-bottom: 0.5rem; }
#     .doc-card    { background: #fff; border: 1px solid #E2E8F0; border-radius: 8px;
#                    padding: 1rem; margin-bottom: 1rem; }
#     .score-high  { color: #16A34A; font-weight: 800; font-size: 2rem; }
#     .score-mid   { color: #EA580C; font-weight: 800; font-size: 2rem; }
#     .score-low   { color: #C0392B; font-weight: 800; font-size: 2rem; }
#     .change-add  { color: #16A34A; }
#     .change-rem  { color: #C0392B; }
#     .change-mod  { color: #EA580C; }
#     .chat-user   { background: #EFF6FF; padding: 0.6rem 1rem; border-radius: 8px; margin: 4px 0; }
#     .chat-bot    { background: #F4F6F8; padding: 0.6rem 1rem; border-radius: 8px; margin: 4px 0; }
#     .stButton > button { background-color: #C0392B !important; color: white !important;
#                          border: none !important; font-weight: 600 !important; }
# </style>
# """, unsafe_allow_html=True)


# # ─── Session state init ──────────────────────────────────────────────────────
# for key in ["connected", "dataset_id", "dataset_name", "token",
#             "docs", "audit_score", "chat_history", "versions", "diff_result"]:
#     if key not in st.session_state:
#         st.session_state[key] = None if key not in ["connected"] else False


# def api_post(endpoint: str, **kwargs):
#     try:
#         r = requests.post(f"{API}{endpoint}", **kwargs, timeout=120)
#         r.raise_for_status()
#         return r.json()
#     except requests.exceptions.ConnectionError:
#         st.error("❌ Cannot reach backend. Start it with: `python main.py`")
#         return None
#     except Exception as e:
#         st.error(f"API error: {e}")
#         return None


# def api_get(endpoint: str, **kwargs):
#     try:
#         r = requests.get(f"{API}{endpoint}", **kwargs, timeout=60)
#         r.raise_for_status()
#         return r.json()
#     except requests.exceptions.ConnectionError:
#         st.error("❌ Cannot reach backend. Start it with: `python main.py`")
#         return None
#     except Exception as e:
#         st.error(f"API error: {e}")
#         return None


# # ─── Sidebar ─────────────────────────────────────────────────────────────────
# with st.sidebar:
#     st.markdown('<div class="main-header">AutoDocAI</div>', unsafe_allow_html=True)
#     st.markdown('<div class="sub-header">Automated Documentation for Data Projects</div>', unsafe_allow_html=True)

#     st.divider()

#     page = st.radio(
#         "Navigate",
#         ["🔌 Connect", "📄 Generate Docs", "💬 Chat Q&A",
#          "🔍 Change Detector", "📊 Audit Score", "📜 Version History"],
#         label_visibility="collapsed",
#     )

#     st.divider()

#     if st.session_state.connected:
#         st.success(f"✅ Connected")
#         st.caption(f"**Dataset:** {st.session_state.dataset_name}")
#         if st.session_state.docs:
#             doc_count = len([k for k in st.session_state.docs
#                              if not k.startswith("_") and k != "audit_score"])
#             st.caption(f"**Docs generated:** {doc_count}")
#         if st.session_state.audit_score:
#             score = st.session_state.audit_score.get("overall_score", 0)
#             grade = st.session_state.audit_score.get("grade", "?")
#             st.caption(f"**Audit score:** {score}/100 ({grade})")
#     else:
#         st.warning("⚠️ Not connected")
#         st.caption("Go to Connect tab first")

#     st.divider()
#     st.caption("AutoDocAI Prototype  •  iLink Digital")


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: CONNECT
# # ─────────────────────────────────────────────────────────────────────────────
# if "Connect" in page:
#     st.header("🔌 Connect to Power BI")
#     st.caption("Provide your Power BI Bearer token and dataset details to pull metadata.")

#     with st.expander("📖 How to get your Bearer token", expanded=False):
#         st.markdown("""
# 1. Open [app.powerbi.com](https://app.powerbi.com) in Chrome
# 2. Press **F12** → go to **Network** tab
# 3. Click on any dataset or workspace in the UI
# 4. In Network tab, find any request to `api.powerbi.com`
# 5. Click the request → **Headers** → find `Authorization: Bearer <token>`
# 6. Copy everything after `Bearer ` — that's your token
# 7. Token is valid for ~1 hour
#         """)

#     col1, col2 = st.columns(2)

#     with col1:
#         token = st.text_input(
#             "Bearer Token",
#             type="password",
#             placeholder="Paste your Power BI Bearer token here",
#             value=st.session_state.token or "",
#         )

#     with col2:
#         workspace_id = st.text_input(
#             "Workspace ID (optional)",
#             placeholder="Leave blank for My Workspace",
#         )

#     if token:
#         if st.button("🔍 Browse Workspaces & Datasets"):
#             with st.spinner("Fetching workspaces and datasets..."):
#                 ws_data = api_get("/pbi/workspaces", params={"token": token})
#                 if ws_data:
#                     workspaces = ws_data.get("workspaces", [])
#                     if workspaces:
#                         st.success(f"Found {len(workspaces)} workspaces")
#                         for ws in workspaces[:10]:
#                             ws_id   = ws.get("id")
#                             ws_name = ws.get("name")
#                             st.markdown(f"**📁 {ws_name}**")
#                             st.code(f"Workspace ID: {ws_id}", language=None)
#                             ds_data = api_get("/pbi/datasets", params={"token": token, "workspace_id": ws_id})
#                             if ds_data:
#                                 datasets = ds_data.get("datasets", [])
#                                 if datasets:
#                                     for ds in datasets:
#                                         st.markdown(f"&nbsp;&nbsp;↳ 📊 **{ds.get('name')}**")
#                                         st.code(f"Dataset ID: {ds.get('id')}", language=None)
#                                 else:
#                                     st.caption("  (no datasets in this workspace)")
#                     else:
#                         st.info("No group workspaces found. Checking My Workspace...")
#                         ds_data = api_get("/pbi/datasets", params={"token": token})
#                         if ds_data:
#                             for ds in ds_data.get("datasets", []):
#                                 st.markdown(f"📊 **{ds.get('name')}**")
#                                 st.code(f"Dataset ID: {ds.get('id')}", language=None)

#     st.divider()

#     col3, col4 = st.columns(2)
#     with col3:
#         dataset_id = st.text_input("Dataset ID *", placeholder="e.g. f1234abc-...")
#     with col4:
#         dataset_name = st.text_input("Dataset Name *", placeholder="e.g. Sales Analytics")

#     workspace_name = st.text_input("Workspace Name", value="My Workspace")

#     if st.button("🔌 Connect & Pull Metadata", use_container_width=True):
#         if not token or not dataset_id or not dataset_name:
#             st.error("Token, Dataset ID, and Dataset Name are required.")
#         else:
#             with st.spinner("Connecting to Power BI and pulling metadata..."):
#                 result = api_post(
#                     "/connect",
#                     json={
#                         "token": token,
#                         "dataset_id": dataset_id,
#                         "dataset_name": dataset_name,
#                         "workspace_id": workspace_id or None,
#                         "workspace_name": workspace_name,
#                     }
#                 )

#             if result and result.get("success"):
#                 st.session_state.connected = True
#                 st.session_state.dataset_id = dataset_id
#                 st.session_state.dataset_name = dataset_name
#                 st.session_state.token = token
#                 # Clear any stale cached export bytes from a previous session
#                 for k in list(st.session_state.keys()):
#                     if k.startswith("_bytes_"):
#                         del st.session_state[k]

#                 st.success("✅ Connected successfully!")

#                 col_a, col_b, col_c = st.columns(3)
#                 col_a.metric("Tables", result["table_count"])
#                 col_b.metric("Measures", result["measure_count"])
#                 col_c.metric("Relationships", result["relationship_count"])

#                 st.caption(f"Metadata hash: `{result['metadata_hash'][:16]}...`")
#                 st.caption(f"Version: **{result['version']}**")

#                 if result.get("has_previous_version"):
#                     st.info("📌 Previous version detected — go to **Change Detector** to see what changed.")


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: GENERATE DOCS
# # ─────────────────────────────────────────────────────────────────────────────
# elif "Generate" in page:
#     st.header("📄 Generate Documents")

#     if not st.session_state.connected:
#         st.warning("Connect to a dataset first.")
#         st.stop()

#     st.caption(f"Dataset: **{st.session_state.dataset_name}**")

#     DOC_LABELS = {
#         "brd":       "📋 Business Requirements Document",
#         "tdd":       "⚙️ Technical Design Document",
#         "fdd":       "🗂️ Functional Design Document",
#         "s2t":       "🔁 Source-to-Target Mapping",
#         "qa_report": "✅ QA Validation Report",
#     }

#     col1, col2 = st.columns([2, 1])

#     with col1:
#         if st.button("⚡ Generate ALL Documents", use_container_width=True):
#             progress = st.progress(0, text="Starting generation...")
#             with st.spinner("Generating all 5 documents + audit score..."):
#                 progress.progress(10, text="Calling AI engine...")
#                 docs_result = api_get("/generate/all", params={"dataset_id": st.session_state.dataset_id})
#                 progress.progress(100, text="Complete!")

#             if docs_result and docs_result.get("success"):
#                 st.session_state.docs = docs_result["docs"]
#                 st.session_state.audit_score = docs_result.get("audit")
#                 # Clear stale cached export bytes so new ones are fetched for each doc
#                 for k in list(st.session_state.keys()):
#                     if k.startswith("_bytes_"):
#                         del st.session_state[k]
#                 st.success(f"✅ Generated {len(docs_result['docs_generated'])} documents!")
#                 st.metric("Audit Score", f"{docs_result['audit_score']}/100 ({docs_result['audit_grade']})")

#     with col2:
#         st.caption("Or generate individually:")
#         for doc_type, label in [
#             ("brd", "BRD"), ("tdd", "TDD"), ("fdd", "FDD"),
#             ("s2t", "S2T Map"), ("qa_report", "QA Report")
#         ]:
#             if st.button(f"Generate {label}"):
#                 with st.spinner(f"Generating {label}..."):
#                     try:
#                         r = requests.post(
#                             f"{API}/generate/{doc_type}",
#                             params={"dataset_id": st.session_state.dataset_id},
#                             timeout=120
#                         ).json()
#                     except Exception as e:
#                         st.error(f"API Error: {str(e)}")
#                         r = None

#                 if r and r.get("success"):
#                     if not st.session_state.docs:
#                         st.session_state.docs = {}
#                     st.session_state.docs[doc_type] = r.get("content", "")
#                     # Clear cached bytes for this specific doc type
#                     for fmt in ("word", "pdf"):
#                         bkey = f"_bytes_{doc_type}_{fmt}"
#                         if bkey in st.session_state:
#                             del st.session_state[bkey]
#                     st.success(f"✅ {label} generated!")
#                     st.rerun()
#                 elif r:
#                     st.error(f"Generation failed: {r.get('detail', 'Unknown error')}")
#                 else:
#                     st.error(f"Failed to generate {label}")

#     # ── Display generated docs ────────────────────────────────────────────────
#     if st.session_state.docs:
#         st.divider()
#         st.subheader("📂 Generated Documents")

#         # Only string docs (skip audit_score dict and internal _ keys)
#         doc_items = [
#             (k, v) for k, v in st.session_state.docs.items()
#             if not k.startswith("_")
#             and k != "audit_score"
#             and isinstance(v, str)
#             and v
#         ]

#         if not doc_items:
#             st.warning("No text documents found. Try generating again.")
#         else:
#             tab_labels = [DOC_LABELS.get(k, k.upper()) for k, _ in doc_items]
#             tabs = st.tabs(tab_labels)

#             clean_ds = "".join(
#                 c for c in (st.session_state.dataset_name or "dataset")
#                 if c.isalnum() or c in " _-"
#             ).strip() or "dataset"

#             for tab, (doc_type, content) in zip(tabs, doc_items):
#                 with tab:
#                     # Show content preview
#                     st.text_area(
#                         "",
#                         value=content,
#                         height=400,
#                         key=f"doc_content_{doc_type}",
#                         label_visibility="collapsed"
#                     )
#                     st.caption(f"Length: {len(content):,} characters")

#                     # ── Pre-fetch and cache export bytes per doc_type ─────────
#                     # Bytes are cached in session_state under unique keys.
#                     # This prevents Streamlit from re-fetching on every render
#                     # and guarantees each doc_type gets its own file bytes.
#                     word_cache_key = f"_bytes_{doc_type}_word"
#                     pdf_cache_key  = f"_bytes_{doc_type}_pdf"

#                     if word_cache_key not in st.session_state:
#                         try:
#                             resp = requests.get(
#                                 f"{API}/export/{st.session_state.dataset_id}/{doc_type}",
#                                 params={"fmt": "word"},
#                                 timeout=60
#                             )
#                             st.session_state[word_cache_key] = resp.content if resp.ok else None
#                             if not resp.ok:
#                                 st.warning(f"Word export error ({resp.status_code}): {resp.text[:200]}")
#                         except Exception as e:
#                             st.session_state[word_cache_key] = None
#                             st.warning(f"Word export fetch failed: {e}")

#                     if pdf_cache_key not in st.session_state:
#                         try:
#                             resp = requests.get(
#                                 f"{API}/export/{st.session_state.dataset_id}/{doc_type}",
#                                 params={"fmt": "pdf"},
#                                 timeout=60
#                             )
#                             st.session_state[pdf_cache_key] = resp.content if resp.ok else None
#                             if not resp.ok:
#                                 st.warning(f"PDF export error ({resp.status_code}): {resp.text[:200]}")
#                         except Exception as e:
#                             st.session_state[pdf_cache_key] = None
#                             st.warning(f"PDF export fetch failed: {e}")

#                     col_w, col_p = st.columns(2)

#                     with col_w:
#                         word_bytes = st.session_state.get(word_cache_key)
#                         if word_bytes:
#                             st.download_button(
#                                 label="⬇️ Download Word",
#                                 data=word_bytes,
#                                 file_name=f"{doc_type}_{clean_ds}.docx",
#                                 mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
#                                 key=f"dl_word_{doc_type}",
#                             )
#                         else:
#                             if st.button(f"🔄 Retry Word export", key=f"retry_word_{doc_type}"):
#                                 if word_cache_key in st.session_state:
#                                     del st.session_state[word_cache_key]
#                                 st.rerun()

#                     with col_p:
#                         pdf_bytes = st.session_state.get(pdf_cache_key)
#                         if pdf_bytes:
#                             st.download_button(
#                                 label="⬇️ Download PDF",
#                                 data=pdf_bytes,
#                                 file_name=f"{doc_type}_{clean_ds}.pdf",
#                                 mime="application/pdf",
#                                 key=f"dl_pdf_{doc_type}",
#                             )
#                         else:
#                             if st.button(f"🔄 Retry PDF export", key=f"retry_pdf_{doc_type}"):
#                                 if pdf_cache_key in st.session_state:
#                                     del st.session_state[pdf_cache_key]
#                                 st.rerun()

#         # ── Bulk ZIP downloads ────────────────────────────────────────────────
#         st.divider()
#         col_z1, col_z2 = st.columns(2)

#         with col_z1:
#             try:
#                 zip_word = requests.get(
#                     f"{API}/export/{st.session_state.dataset_id}/all/zip",
#                     params={"fmt": "word"},
#                     timeout=120
#                 ).content
#                 st.download_button(
#                     "⬇️ Download ALL as Word ZIP",
#                     data=zip_word,
#                     file_name=f"AutoDocAI_{clean_ds}_word.zip",
#                     mime="application/zip",
#                     key="dl_zip_word"
#                 )
#             except Exception as e:
#                 st.error(f"ZIP Word export failed: {e}")

#         with col_z2:
#             try:
#                 zip_pdf = requests.get(
#                     f"{API}/export/{st.session_state.dataset_id}/all/zip",
#                     params={"fmt": "pdf"},
#                     timeout=120
#                 ).content
#                 st.download_button(
#                     "⬇️ Download ALL as PDF ZIP",
#                     data=zip_pdf,
#                     file_name=f"AutoDocAI_{clean_ds}_pdf.zip",
#                     mime="application/zip",
#                     key="dl_zip_pdf"
#                 )
#             except Exception as e:
#                 st.error(f"ZIP PDF export failed: {e}")


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: CHAT Q&A
# # ─────────────────────────────────────────────────────────────────────────────
# elif "Chat" in page:
#     st.header("💬 Chat with Your Data Model")

#     if not st.session_state.connected:
#         st.warning("Connect to a dataset first.")
#         st.stop()

#     st.caption(f"Ask anything about **{st.session_state.dataset_name}** — powered by metadata context")

#     st.subheader("💡 Suggested questions")
#     suggestions = [
#         "What tables are in this model?",
#         "What does the largest table contain?",
#         "Explain the key measures and what they calculate",
#         "What are the relationships between tables?",
#         "Which tables are fact tables and which are dimensions?",
#         "What data sources feed into this model?",
#     ]
#     cols = st.columns(3)
#     for i, sug in enumerate(suggestions):
#         if cols[i % 3].button(sug, key=f"sug_{i}"):
#             st.session_state._pending_question = sug

#     st.divider()

#     if st.session_state.chat_history:
#         st.subheader("Conversation")
#         for msg in st.session_state.chat_history:
#             if msg["role"] == "user":
#                 st.markdown(f'<div class="chat-user">👤 **You:** {msg["content"]}</div>', unsafe_allow_html=True)
#             else:
#                 st.markdown(f'<div class="chat-bot">🤖 **AutoDocAI:** {msg["content"]}</div>', unsafe_allow_html=True)

#     question = st.text_input(
#         "Ask a question",
#         placeholder="e.g. What does the Sales_Fact table contain?",
#         value=getattr(st.session_state, "_pending_question", ""),
#         key="chat_input",
#     )
#     if hasattr(st.session_state, "_pending_question"):
#         del st.session_state._pending_question

#     col_ask, col_clear = st.columns([3, 1])
#     with col_ask:
#         ask_clicked = st.button("Ask", use_container_width=True)
#     with col_clear:
#         if st.button("Clear chat"):
#             requests.delete(f"{API}/chat/{st.session_state.dataset_id}/clear")
#             st.session_state.chat_history = []
#             st.rerun()

#     if ask_clicked and question:
#         with st.spinner("Thinking..."):
#             result = api_post("/chat", json={
#                 "question": question,
#                 "dataset_id": st.session_state.dataset_id,
#             })

#         if result:
#             if not st.session_state.chat_history:
#                 st.session_state.chat_history = []
#             st.session_state.chat_history.append({"role": "user", "content": question})
#             st.session_state.chat_history.append({"role": "assistant", "content": result["answer"]})
#             st.rerun()


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: CHANGE DETECTOR
# # ─────────────────────────────────────────────────────────────────────────────
# elif "Change" in page:
#     st.header("🔍 Change Detector")

#     if not st.session_state.connected:
#         st.warning("Connect to a dataset first.")
#         st.stop()

#     st.caption("Re-pull metadata from Power BI and compare against the saved version to detect changes.")
#     st.info("💡 In production: this runs automatically via Git/DevOps webhooks on every deploy.")

#     token_for_diff = st.text_input(
#         "Bearer Token (for re-pull)",
#         type="password",
#         value=st.session_state.token or "",
#     )

#     if st.button("🔄 Check for Changes", use_container_width=True):
#         if not token_for_diff:
#             st.error("Provide your token to re-pull metadata.")
#         else:
#             with st.spinner("Re-pulling metadata and comparing versions..."):
#                 result = api_post(
#                     f"/diff/{st.session_state.dataset_id}",
#                     params={"token": token_for_diff},
#                 )
#             if result:
#                 st.session_state.diff_result = result

#     if st.session_state.diff_result:
#         diff = st.session_state.diff_result

#         if not diff["has_changes"]:
#             st.success("✅ No changes detected — all documents are up to date.")
#         else:
#             st.warning(f"⚠️ {diff['change_count']} changes detected!")
#             st.subheader("What Changed")
#             st.markdown(diff["display_summary"])

#             if diff.get("narrative"):
#                 st.subheader("📝 AI Change Narrative")
#                 st.markdown(diff["narrative"])

#             if diff.get("docs_to_regenerate"):
#                 st.subheader("📄 Documents Needing Regeneration")
#                 st.write(", ".join([d.upper() for d in diff["docs_to_regenerate"]]))

#                 if st.button("⚡ Regenerate Affected Documents"):
#                     with st.spinner("Regenerating..."):
#                         regen_result = api_post(
#                             "/regenerate",
#                             json={
#                                 "dataset_id": st.session_state.dataset_id,
#                                 "doc_types": diff["docs_to_regenerate"],
#                             }
#                         )
#                     if regen_result and regen_result.get("success"):
#                         if not st.session_state.docs:
#                             st.session_state.docs = {}
#                         st.session_state.docs.update(regen_result.get("docs", {}))
#                         # Clear cached bytes for regenerated docs
#                         for dt in regen_result.get("regenerated", []):
#                             for fmt in ("word", "pdf"):
#                                 bkey = f"_bytes_{dt}_{fmt}"
#                                 if bkey in st.session_state:
#                                     del st.session_state[bkey]
#                         st.success(f"✅ Regenerated: {', '.join(regen_result['regenerated'])}")


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: AUDIT SCORE
# # ─────────────────────────────────────────────────────────────────────────────
# elif "Audit" in page:
#     st.header("📊 Audit-Readiness Score")

#     if not st.session_state.connected:
#         st.warning("Connect to a dataset first.")
#         st.stop()

#     if not st.session_state.audit_score:
#         st.info("Generate all documents first to compute the audit score.")
#         if st.button("Generate Audit Score Now"):
#             with st.spinner("Computing audit score..."):
#                 result = api_post(f"/generate/audit_score", params={"dataset_id": st.session_state.dataset_id})
#             if result and result.get("success"):
#                 st.session_state.audit_score = result.get("audit")
#                 st.rerun()
#     else:
#         audit = st.session_state.audit_score
#         score = audit.get("overall_score", 0)
#         grade = audit.get("grade", "?")

#         score_class = "score-high" if score >= 75 else ("score-mid" if score >= 50 else "score-low")
#         col1, col2, col3 = st.columns(3)
#         with col1:
#             st.markdown(f'<div class="metric-card"><div class="{score_class}">{score}/100</div><div>Overall Score</div></div>', unsafe_allow_html=True)
#         with col2:
#             st.markdown(f'<div class="metric-card"><div class="{score_class}">{grade}</div><div>Grade</div></div>', unsafe_allow_html=True)
#         with col3:
#             st.markdown(f'<div class="metric-card"><div style="font-size:1.5rem;font-weight:700">{st.session_state.dataset_name}</div><div>Dataset</div></div>', unsafe_allow_html=True)

#         st.subheader("Category Breakdown")
#         categories = audit.get("categories", {})
#         for cat_key, cat_data in categories.items():
#             cat_score = cat_data.get("score", 0)
#             label = cat_key.replace("_", " ").title()
#             col_l, col_b, col_s = st.columns([2, 5, 1])
#             with col_l:
#                 st.caption(label)
#             with col_b:
#                 st.progress(cat_score / 100)
#             with col_s:
#                 st.caption(f"**{cat_score}**")

#             if cat_data.get("gaps"):
#                 with st.expander(f"Gaps in {label}"):
#                     for gap in cat_data["gaps"]:
#                         st.caption(f"⚠️ {gap}")

#         col_r, col_rec = st.columns(2)
#         with col_r:
#             st.subheader("🚨 Top Risks")
#             for risk in audit.get("top_risks", []):
#                 st.markdown(f"- 🔴 {risk}")
#         with col_rec:
#             st.subheader("✅ Recommendations")
#             for rec in audit.get("recommendations", []):
#                 st.markdown(f"- 💡 {rec}")


# # ─────────────────────────────────────────────────────────────────────────────
# # PAGE: VERSION HISTORY
# # ─────────────────────────────────────────────────────────────────────────────
# elif "Version" in page:
#     st.header("📜 Version History")

#     if not st.session_state.connected:
#         st.warning("Connect to a dataset first.")
#         st.stop()

#     versions_data = api_get(f"/versions/{st.session_state.dataset_id}")

#     if versions_data:
#         versions = versions_data.get("versions", [])
#         if not versions:
#             st.info("No version history yet. Connect the dataset at least twice to see history.")
#         else:
#             st.caption(f"{len(versions)} version(s) recorded for **{st.session_state.dataset_name}**")

#             for v in reversed(versions):
#                 is_latest = v["version"] == versions[-1]["version"]
#                 badge = "🟢 **LATEST**" if is_latest else "🔵"
#                 with st.expander(f"{badge} {v['version']} — {v['timestamp'][:16].replace('T', ' ')}"):
#                     col1, col2, col3 = st.columns(3)
#                     col1.metric("Tables", v["table_count"])
#                     col2.metric("Measures", v["measure_count"])
#                     col3.metric("Changes from prev", v.get("change_count", 0))





# app.py  —  AutoDocAI Streamlit Prototype
# ─────────────────────────────────────────────────────────────────────────────
# Run with: streamlit run app.py
# This calls the FastAPI backend at localhost:8000
# Start backend first: python main.py
# ─────────────────────────────────────────────────────────────────────────────

import streamlit as st
import requests
import json
import time
from datetime import datetime

API = "http://localhost:8000"

st.set_page_config(
    page_title="AutoDocAI",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Styles ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 800; color: #C0392B; margin-bottom: 0; }
    .sub-header  { font-size: 1rem; color: #64748B; margin-top: 0; margin-bottom: 1.5rem; }
    .metric-card { background: #F4F6F8; border-left: 4px solid #C0392B;
                   padding: 0.8rem 1rem; border-radius: 4px; margin-bottom: 0.5rem; }
    .doc-card    { background: #fff; border: 1px solid #E2E8F0; border-radius: 8px;
                   padding: 1rem; margin-bottom: 1rem; }
    .score-high  { color: #16A34A; font-weight: 800; font-size: 2rem; }
    .score-mid   { color: #EA580C; font-weight: 800; font-size: 2rem; }
    .score-low   { color: #C0392B; font-weight: 800; font-size: 2rem; }
    .change-add  { color: #16A34A; }
    .change-rem  { color: #C0392B; }
    .change-mod  { color: #EA580C; }
    .chat-user   { background: #EFF6FF; padding: 0.6rem 1rem; border-radius: 8px; margin: 4px 0; }
    .chat-bot    { background: #F4F6F8; padding: 0.6rem 1rem; border-radius: 8px; margin: 4px 0; }
    .stButton > button { background-color: #C0392B !important; color: white !important;
                         border: none !important; font-weight: 600 !important; }
</style>
""", unsafe_allow_html=True)


# ─── Session state init ──────────────────────────────────────────────────────
for key in ["connected", "dataset_id", "dataset_name", "token",
            "docs", "audit_score", "chat_history", "versions", "diff_result"]:
    if key not in st.session_state:
        st.session_state[key] = None if key not in ["connected"] else False


def api_post(endpoint: str, **kwargs):
    try:
        r = requests.post(f"{API}{endpoint}", **kwargs, timeout=120)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot reach backend. Start it with: `python main.py`")
        return None
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_get(endpoint: str, **kwargs):
    try:
        r = requests.get(f"{API}{endpoint}", **kwargs, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot reach backend. Start it with: `python main.py`")
        return None
    except Exception as e:
        st.error(f"API error: {e}")
        return None


# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="main-header">AutoDocAI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Automated Documentation for Data Projects</div>', unsafe_allow_html=True)

    st.divider()

    page = st.radio(
        "Navigate",
        ["🔌 Connect", "📄 Generate Docs", "💬 Chat Q&A",
         "🔍 Change Detector", "📊 Audit Score", "📜 Version History"],
        label_visibility="collapsed",
    )

    st.divider()

    if st.session_state.connected:
        st.success(f"✅ Connected")
        st.caption(f"**Dataset:** {st.session_state.dataset_name}")
        if st.session_state.docs:
            doc_count = len([k for k in st.session_state.docs
                             if not k.startswith("_") and k != "audit_score"])
            st.caption(f"**Docs generated:** {doc_count}")
        if st.session_state.audit_score:
            score = st.session_state.audit_score.get("overall_score", 0)
            grade = st.session_state.audit_score.get("grade", "?")
            st.caption(f"**Audit score:** {score}/100 ({grade})")
    else:
        st.warning("⚠️ Not connected")
        st.caption("Go to Connect tab first")

    st.divider()
    st.caption("AutoDocAI Prototype  •  iLink Digital")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: CONNECT
# ─────────────────────────────────────────────────────────────────────────────
if "Connect" in page:
    st.header("🔌 Connect to Power BI")
    st.caption("Provide your Power BI Bearer token and dataset details to pull metadata.")

    with st.expander("📖 How to get your Bearer token", expanded=False):
        st.markdown("""
1. Open [app.powerbi.com](https://app.powerbi.com) in Chrome
2. Press **F12** → go to **Network** tab
3. Click on any dataset or workspace in the UI
4. In Network tab, find any request to `api.powerbi.com`
5. Click the request → **Headers** → find `Authorization: Bearer <token>`
6. Copy everything after `Bearer ` — that's your token
7. Token is valid for ~1 hour
        """)

    col1, col2 = st.columns(2)

    with col1:
        token = st.text_input(
            "Bearer Token",
            type="password",
            placeholder="Paste your Power BI Bearer token here",
            value=st.session_state.token or "",
        )

    with col2:
        workspace_id = st.text_input(
            "Workspace ID (optional)",
            placeholder="Leave blank for My Workspace",
        )

    if token:
        if st.button("🔍 Browse Workspaces & Datasets"):
            with st.spinner("Fetching workspaces and datasets..."):
                ws_data = api_get("/pbi/workspaces", params={"token": token})
                if ws_data:
                    workspaces = ws_data.get("workspaces", [])
                    if workspaces:
                        st.success(f"Found {len(workspaces)} workspaces")
                        for ws in workspaces[:10]:
                            ws_id   = ws.get("id")
                            ws_name = ws.get("name")
                            st.markdown(f"**📁 {ws_name}**")
                            st.code(f"Workspace ID: {ws_id}", language=None)
                            ds_data = api_get("/pbi/datasets", params={"token": token, "workspace_id": ws_id})
                            if ds_data:
                                datasets = ds_data.get("datasets", [])
                                if datasets:
                                    for ds in datasets:
                                        st.markdown(f"&nbsp;&nbsp;↳ 📊 **{ds.get('name')}**")
                                        st.code(f"Dataset ID: {ds.get('id')}", language=None)
                                else:
                                    st.caption("  (no datasets in this workspace)")
                    else:
                        st.info("No group workspaces found. Checking My Workspace...")
                        ds_data = api_get("/pbi/datasets", params={"token": token})
                        if ds_data:
                            for ds in ds_data.get("datasets", []):
                                st.markdown(f"📊 **{ds.get('name')}**")
                                st.code(f"Dataset ID: {ds.get('id')}", language=None)

    st.divider()

    col3, col4 = st.columns(2)
    with col3:
        dataset_id = st.text_input("Dataset ID *", placeholder="e.g. f1234abc-...")
    with col4:
        dataset_name = st.text_input("Dataset Name *", placeholder="e.g. Sales Analytics")

    workspace_name = st.text_input("Workspace Name", value="My Workspace")

    if st.button("🔌 Connect & Pull Metadata", use_container_width=True):
        if not token or not dataset_id or not dataset_name:
            st.error("Token, Dataset ID, and Dataset Name are required.")
        else:
            with st.spinner("Connecting to Power BI and pulling metadata..."):
                result = api_post(
                    "/connect",
                    json={
                        "token": token,
                        "dataset_id": dataset_id,
                        "dataset_name": dataset_name,
                        "workspace_id": workspace_id or None,
                        "workspace_name": workspace_name,
                    }
                )

            if result and result.get("success"):
                st.session_state.connected = True
                st.session_state.dataset_id = dataset_id
                st.session_state.dataset_name = dataset_name
                st.session_state.token = token
                # Clear any stale cached export bytes from a previous session
                for k in list(st.session_state.keys()):
                    if k.startswith("_bytes_"):
                        del st.session_state[k]

                st.success("✅ Connected successfully!")

                col_a, col_b, col_c = st.columns(3)
                col_a.metric("Tables", result["table_count"])
                col_b.metric("Measures", result["measure_count"])
                col_c.metric("Relationships", result["relationship_count"])

                st.caption(f"Metadata hash: `{result['metadata_hash'][:16]}...`")
                st.caption(f"Version: **{result['version']}**")

                if result.get("has_previous_version"):
                    st.info("📌 Previous version detected — go to **Change Detector** to see what changed.")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: GENERATE DOCS
# ─────────────────────────────────────────────────────────────────────────────
elif "Generate" in page:
    st.header("📄 Generate Documents")

    if not st.session_state.connected:
        st.warning("Connect to a dataset first.")
        st.stop()

    st.caption(f"Dataset: **{st.session_state.dataset_name}**")

    DOC_TYPES = [
        ("brd",       "📋 BRD",        "Business Requirements Document"),
        ("tdd",       "⚙️ TDD",         "Technical Design Document"),
        ("fdd",       "🗂️ FDD",         "Functional Design Document"),
        ("s2t",       "🔁 S2T Map",     "Source-to-Target Mapping"),
        ("qa_report", "✅ QA Report",   "QA Validation Report"),
    ]

    DOC_LABELS = {k: f"{emoji} {label}" for k, emoji, label in DOC_TYPES}

    clean_ds = "".join(
        c for c in (st.session_state.dataset_name or "dataset")
        if c.isalnum() or c in " _-"
    ).strip() or "dataset"

    # ── Generate ALL ──────────────────────────────────────────────────────────
    if st.button("⚡ Generate ALL 5 Documents", use_container_width=True, key="gen_all_btn"):
        progress = st.progress(0, text="Starting...")
        if not st.session_state.docs:
            st.session_state.docs = {}
        # Clear ALL cached bytes before generating fresh
        for k in list(st.session_state.keys()):
            if k.startswith("_bytes_"):
                del st.session_state[k]

        for i, (doc_type, short_label, full_label) in enumerate(DOC_TYPES):
            progress.progress(i * 20, text=f"Generating {full_label}...")
            try:
                resp = requests.post(
                    f"{API}/generate/{doc_type}",
                    params={"dataset_id": st.session_state.dataset_id},
                    timeout=180,
                )
                if resp.ok:
                    data = resp.json()
                    if data.get("success") and data.get("content"):
                        st.session_state.docs[doc_type] = data["content"]
                        st.toast(f"✅ {full_label} done")
                    else:
                        st.error(f"{doc_type}: {data.get('detail','empty response')}")
                else:
                    st.error(f"{doc_type}: HTTP {resp.status_code}")
            except Exception as e:
                st.error(f"{doc_type} error: {e}")

        progress.progress(100, text="All done!")
        st.rerun()

    st.divider()
    st.caption("Or generate each document individually:")

    # ── Individual generate buttons — each with unique key ────────────────────
    btn_cols = st.columns(5)
    for col, (doc_type, short_label, full_label) in zip(btn_cols, DOC_TYPES):
        already = "✓ " if (st.session_state.docs or {}).get(doc_type) else ""
        if col.button(f"{already}{short_label}", key=f"gen_btn_{doc_type}", use_container_width=True):
            with st.spinner(f"Generating {full_label}..."):
                try:
                    resp = requests.post(
                        f"{API}/generate/{doc_type}",
                        params={"dataset_id": st.session_state.dataset_id},
                        timeout=180,
                    )
                    if resp.ok:
                        data = resp.json()
                        if data.get("success") and data.get("content"):
                            if not st.session_state.docs:
                                st.session_state.docs = {}
                            # Store ONLY this doc_type — never touch other keys
                            st.session_state.docs[doc_type] = data["content"]
                            # Clear cached export bytes for this doc_type only
                            for fmt in ("word", "pdf"):
                                bkey = f"_bytes_{doc_type}_{fmt}"
                                if bkey in st.session_state:
                                    del st.session_state[bkey]
                            st.success(f"✅ {full_label} generated! ({len(data['content']):,} chars)")
                            st.rerun()
                        else:
                            st.error(f"Failed: {data.get('detail', 'empty response')}")
                    else:
                        st.error(f"HTTP {resp.status_code}: {resp.text[:200]}")
                except Exception as e:
                    st.error(f"Error: {e}")

    # ── Display tabs ──────────────────────────────────────────────────────────
    docs = st.session_state.docs or {}
    doc_items = [
        (doc_type, full_label, docs[doc_type])
        for doc_type, short_label, full_label in DOC_TYPES
        if doc_type in docs and isinstance(docs[doc_type], str) and docs[doc_type]
    ]

    if not doc_items:
        st.info("No documents generated yet. Click a button above.")
    else:
        st.divider()
        st.subheader(f"📂 Generated Documents ({len(doc_items)}/5)")

        tab_labels = [full_label for _, full_label, _ in doc_items]
        tabs = st.tabs(tab_labels)

        for tab, (doc_type, full_label, content) in zip(tabs, doc_items):
            with tab:
                st.caption(f"**{full_label}** · {len(content):,} characters")

                # Display content — unique key per doc_type
                st.text_area(
                    "Content",
                    value=content,
                    height=420,
                    key=f"preview_{doc_type}",
                    label_visibility="collapsed",
                )

                st.divider()
                col_w, col_p = st.columns(2)

                # ── Word download — fetch fresh for THIS doc_type ─────────────
                with col_w:
                    word_key = f"_bytes_{doc_type}_word"
                    if word_key not in st.session_state:
                        try:
                            r = requests.get(
                                f"{API}/export/{st.session_state.dataset_id}/{doc_type}",
                                params={"fmt": "word"},
                                timeout=60,
                            )
                            st.session_state[word_key] = r.content if r.ok else None
                        except Exception:
                            st.session_state[word_key] = None

                    if st.session_state.get(word_key):
                        st.download_button(
                            label=f"⬇️ Download {doc_type.upper()} — Word",
                            data=st.session_state[word_key],
                            file_name=f"{doc_type}_{clean_ds}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            key=f"dl_word_{doc_type}",
                        )
                    else:
                        if st.button("🔄 Retry Word", key=f"retry_word_{doc_type}"):
                            if word_key in st.session_state:
                                del st.session_state[word_key]
                            st.rerun()

                # ── PDF download — fetch fresh for THIS doc_type ──────────────
                with col_p:
                    pdf_key = f"_bytes_{doc_type}_pdf"
                    if pdf_key not in st.session_state:
                        try:
                            r = requests.get(
                                f"{API}/export/{st.session_state.dataset_id}/{doc_type}",
                                params={"fmt": "pdf"},
                                timeout=60,
                            )
                            st.session_state[pdf_key] = r.content if r.ok else None
                        except Exception:
                            st.session_state[pdf_key] = None

                    if st.session_state.get(pdf_key):
                        st.download_button(
                            label=f"⬇️ Download {doc_type.upper()} — PDF",
                            data=st.session_state[pdf_key],
                            file_name=f"{doc_type}_{clean_ds}.pdf",
                            mime="application/pdf",
                            key=f"dl_pdf_{doc_type}",
                        )
                    else:
                        if st.button("🔄 Retry PDF", key=f"retry_pdf_{doc_type}"):
                            if pdf_key in st.session_state:
                                del st.session_state[pdf_key]
                            st.rerun()

        # ── ZIP all ───────────────────────────────────────────────────────────
        if len(doc_items) > 1:
            st.divider()
            col_z1, col_z2 = st.columns(2)
            with col_z1:
                try:
                    zw = requests.get(
                        f"{API}/export/{st.session_state.dataset_id}/all/zip",
                        params={"fmt": "word"}, timeout=120
                    ).content
                    st.download_button("⬇️ All Docs — Word ZIP", data=zw,
                                       file_name=f"AutoDocAI_{clean_ds}_word.zip",
                                       mime="application/zip", key="dl_zip_word")
                except Exception as e:
                    st.error(f"ZIP error: {e}")
            with col_z2:
                try:
                    zp = requests.get(
                        f"{API}/export/{st.session_state.dataset_id}/all/zip",
                        params={"fmt": "pdf"}, timeout=120
                    ).content
                    st.download_button("⬇️ All Docs — PDF ZIP", data=zp,
                                       file_name=f"AutoDocAI_{clean_ds}_pdf.zip",
                                       mime="application/zip", key="dl_zip_pdf")
                except Exception as e:
                    st.error(f"ZIP error: {e}")

elif "Chat" in page:
    st.header("💬 Chat with Your Data Model")

    if not st.session_state.connected:
        st.warning("Connect to a dataset first.")
        st.stop()

    st.caption(f"Ask anything about **{st.session_state.dataset_name}** — powered by metadata context")

    st.subheader("💡 Suggested questions")
    suggestions = [
        "What tables are in this model?",
        "What does the largest table contain?",
        "Explain the key measures and what they calculate",
        "What are the relationships between tables?",
        "Which tables are fact tables and which are dimensions?",
        "What data sources feed into this model?",
    ]
    cols = st.columns(3)
    for i, sug in enumerate(suggestions):
        if cols[i % 3].button(sug, key=f"sug_{i}"):
            st.session_state._pending_question = sug

    st.divider()

    if st.session_state.chat_history:
        st.subheader("Conversation")
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(f'<div class="chat-user">👤 **You:** {msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="chat-bot">🤖 **AutoDocAI:** {msg["content"]}</div>', unsafe_allow_html=True)

    question = st.text_input(
        "Ask a question",
        placeholder="e.g. What does the Sales_Fact table contain?",
        value=getattr(st.session_state, "_pending_question", ""),
        key="chat_input",
    )
    if hasattr(st.session_state, "_pending_question"):
        del st.session_state._pending_question

    col_ask, col_clear = st.columns([3, 1])
    with col_ask:
        ask_clicked = st.button("Ask", use_container_width=True)
    with col_clear:
        if st.button("Clear chat"):
            requests.delete(f"{API}/chat/{st.session_state.dataset_id}/clear")
            st.session_state.chat_history = []
            st.rerun()

    if ask_clicked and question:
        with st.spinner("Thinking..."):
            result = api_post("/chat", json={
                "question": question,
                "dataset_id": st.session_state.dataset_id,
            })

        if result:
            if not st.session_state.chat_history:
                st.session_state.chat_history = []
            st.session_state.chat_history.append({"role": "user", "content": question})
            st.session_state.chat_history.append({"role": "assistant", "content": result["answer"]})
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: CHANGE DETECTOR
# ─────────────────────────────────────────────────────────────────────────────
elif "Change" in page:
    st.header("🔍 Change Detector")

    if not st.session_state.connected:
        st.warning("Connect to a dataset first.")
        st.stop()

    st.caption("Re-pull metadata from Power BI and compare against the saved version to detect changes.")
    st.info("💡 In production: this runs automatically via Git/DevOps webhooks on every deploy.")

    token_for_diff = st.text_input(
        "Bearer Token (for re-pull)",
        type="password",
        value=st.session_state.token or "",
    )

    if st.button("🔄 Check for Changes", use_container_width=True):
        if not token_for_diff:
            st.error("Provide your token to re-pull metadata.")
        else:
            with st.spinner("Re-pulling metadata and comparing versions..."):
                result = api_post(
                    f"/diff/{st.session_state.dataset_id}",
                    params={"token": token_for_diff},
                )
            if result:
                st.session_state.diff_result = result

    if st.session_state.diff_result:
        diff = st.session_state.diff_result

        if not diff["has_changes"]:
            st.success("✅ No changes detected — all documents are up to date.")
        else:
            st.warning(f"⚠️ {diff['change_count']} changes detected!")
            st.subheader("What Changed")
            st.markdown(diff["display_summary"])

            if diff.get("narrative"):
                st.subheader("📝 AI Change Narrative")
                st.markdown(diff["narrative"])

            if diff.get("docs_to_regenerate"):
                st.subheader("📄 Documents Needing Regeneration")
                st.write(", ".join([d.upper() for d in diff["docs_to_regenerate"]]))

                if st.button("⚡ Regenerate Affected Documents"):
                    with st.spinner("Regenerating..."):
                        regen_result = api_post(
                            "/regenerate",
                            json={
                                "dataset_id": st.session_state.dataset_id,
                                "doc_types": diff["docs_to_regenerate"],
                            }
                        )
                    if regen_result and regen_result.get("success"):
                        if not st.session_state.docs:
                            st.session_state.docs = {}
                        st.session_state.docs.update(regen_result.get("docs", {}))
                        # Clear cached bytes for regenerated docs
                        for dt in regen_result.get("regenerated", []):
                            for fmt in ("word", "pdf"):
                                bkey = f"_bytes_{dt}_{fmt}"
                                if bkey in st.session_state:
                                    del st.session_state[bkey]
                        st.success(f"✅ Regenerated: {', '.join(regen_result['regenerated'])}")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: AUDIT SCORE
# ─────────────────────────────────────────────────────────────────────────────
elif "Audit" in page:
    st.header("📊 Audit-Readiness Score")

    if not st.session_state.connected:
        st.warning("Connect to a dataset first.")
        st.stop()

    if not st.session_state.audit_score:
        st.info("Generate all documents first to compute the audit score.")
        if st.button("Generate Audit Score Now"):
            with st.spinner("Computing audit score..."):
                result = api_post(f"/generate/audit_score", params={"dataset_id": st.session_state.dataset_id})
            if result and result.get("success"):
                st.session_state.audit_score = result.get("audit")
                st.rerun()
    else:
        audit = st.session_state.audit_score
        score = audit.get("overall_score", 0)
        grade = audit.get("grade", "?")

        score_class = "score-high" if score >= 75 else ("score-mid" if score >= 50 else "score-low")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f'<div class="metric-card"><div class="{score_class}">{score}/100</div><div>Overall Score</div></div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="metric-card"><div class="{score_class}">{grade}</div><div>Grade</div></div>', unsafe_allow_html=True)
        with col3:
            st.markdown(f'<div class="metric-card"><div style="font-size:1.5rem;font-weight:700">{st.session_state.dataset_name}</div><div>Dataset</div></div>', unsafe_allow_html=True)

        st.subheader("Category Breakdown")
        categories = audit.get("categories", {})
        for cat_key, cat_data in categories.items():
            cat_score = cat_data.get("score", 0)
            label = cat_key.replace("_", " ").title()
            col_l, col_b, col_s = st.columns([2, 5, 1])
            with col_l:
                st.caption(label)
            with col_b:
                st.progress(cat_score / 100)
            with col_s:
                st.caption(f"**{cat_score}**")

            if cat_data.get("gaps"):
                with st.expander(f"Gaps in {label}"):
                    for gap in cat_data["gaps"]:
                        st.caption(f"⚠️ {gap}")

        col_r, col_rec = st.columns(2)
        with col_r:
            st.subheader("🚨 Top Risks")
            for risk in audit.get("top_risks", []):
                st.markdown(f"- 🔴 {risk}")
        with col_rec:
            st.subheader("✅ Recommendations")
            for rec in audit.get("recommendations", []):
                st.markdown(f"- 💡 {rec}")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: VERSION HISTORY
# ─────────────────────────────────────────────────────────────────────────────
elif "Version" in page:
    st.header("📜 Version History")

    if not st.session_state.connected:
        st.warning("Connect to a dataset first.")
        st.stop()

    versions_data = api_get(f"/versions/{st.session_state.dataset_id}")

    if versions_data:
        versions = versions_data.get("versions", [])
        if not versions:
            st.info("No version history yet. Connect the dataset at least twice to see history.")
        else:
            st.caption(f"{len(versions)} version(s) recorded for **{st.session_state.dataset_name}**")

            for v in reversed(versions):
                is_latest = v["version"] == versions[-1]["version"]
                badge = "🟢 **LATEST**" if is_latest else "🔵"
                with st.expander(f"{badge} {v['version']} — {v['timestamp'][:16].replace('T', ' ')}"):
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Tables", v["table_count"])
                    col2.metric("Measures", v["measure_count"])
                    col3.metric("Changes from prev", v.get("change_count", 0))