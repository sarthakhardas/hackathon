# # from .templates import (
# #     brd_prompt, tdd_prompt, fdd_prompt,
# #     s2t_prompt, qa_report_prompt, audit_score_prompt,
# #     chat_prompt, diff_narrative_prompt
# # )


# # core/__init__.py
# from .ai_client import (
#     generate_brd,
#     generate_tdd,
#     generate_fdd,
#     generate_s2t,
#     generate_qa_report,
#     generate_audit_score,
#     generate_diff_narrative,
#     chat_with_metadata,
# )
# from . import session_store


# prompts/__init__.py
from .templates import (
    brd_prompt,
    tdd_prompt,
    fdd_prompt,
    s2t_prompt,
    qa_report_prompt,
    audit_score_prompt,
    chat_prompt,
    diff_narrative_prompt,
)