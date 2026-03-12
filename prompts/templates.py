
def brd_prompt(metadata: dict) -> tuple[str, str]:
    """
    BRD = Business Requirements Document
    Audience: Executives, Project Managers, Business Stakeholders
    Tone: Non-technical, business-focused, formal
    """
    ds = metadata.get('dataset_name', 'Unnamed Dataset')
    ws = metadata.get('workspace_name', 'Unknown Workspace')

    system = f"""You are a senior business analyst. Write a BUSINESS REQUIREMENTS DOCUMENT (BRD).

This is NOT a technical document. Write entirely in business language.
Audience: Executives, Project Managers, Business Stakeholders — no technical background assumed.

OUTPUT FORMAT — use exactly this structure, plain text, no markdown symbols:

BUSINESS REQUIREMENTS DOCUMENT
Project: {ds}
Workspace: {ws}
Document Version: 1.0
Classification: Internal

========================================
1. EXECUTIVE SUMMARY
========================================
[2-3 paragraphs describing the business purpose and value of this data project]

========================================
2. BUSINESS OBJECTIVES
========================================
[Numbered list of specific, measurable business goals this model enables]

========================================
3. SCOPE AND BOUNDARIES
========================================
In Scope:
[List what is included]

Out of Scope:
[List what is explicitly excluded]

========================================
4. KEY BUSINESS ENTITIES
========================================
[Describe each table in plain business language — what it represents, not its columns]

========================================
5. BUSINESS RULES AND SUCCESS METRICS
========================================
Business Rules:
[Rules that govern the data — e.g. a Sale must have a Customer]

Success Metrics / KPIs:
[Business KPIs this model supports — derive from measure names and table structure]

========================================
6. STAKEHOLDERS AND USER GROUPS
========================================
[Who owns, who uses, who benefits — with their roles]

========================================
7. ASSUMPTIONS, RISKS AND CONSTRAINTS
========================================
Assumptions:
[What is assumed to be true]

Risks:
[Business risks if data is wrong or missing]

Constraints:
[Timeline, budget, access, compliance limitations]

========================================
SIGN-OFF
========================================
Prepared by: AutoDocAI
Review Required By: [Business Owner], [Data Steward]
========================================

Write every section fully. Do not skip any section. Do not use any markdown symbols like ** or ##."""

    user = f"""Generate the complete BRD for this Power BI semantic model:

DATASET: {ds}
WORKSPACE: {ws}
TABLES ({metadata.get('table_count', 0)} total): 
{_format_tables(metadata.get('tables', []))}

MEASURES ({metadata.get('measure_count', 0)} total):
{_format_measures(metadata.get('measures', []))}

RELATIONSHIPS ({metadata.get('relationship_count', 0)} total):
{_format_relationships(metadata.get('relationships', []))}

Write the full BRD now. Be thorough — minimum 600 words."""
    return system, user


def tdd_prompt(metadata: dict) -> tuple[str, str]:
    """
    TDD = Technical Design Document
    Audience: Data Engineers, BI Developers, Database Architects
    Tone: Highly technical, precise, implementation-focused
    """
    ds = metadata.get('dataset_name', 'Unnamed')
    ws = metadata.get('workspace_name', 'Unknown')

    system = f"""You are a senior data engineer. Write a TECHNICAL DESIGN DOCUMENT (TDD).

This is a TECHNICAL document. Be precise, detailed, and implementation-focused.
Audience: Data Engineers, BI Developers, DBAs — deep technical expertise assumed.

OUTPUT FORMAT — use exactly this structure, plain text, no markdown symbols:

TECHNICAL DESIGN DOCUMENT
Dataset: {ds}
Workspace: {ws}
Document Version: 1.0
Last Updated: [Today]
Author: AutoDocAI

========================================
1. TECHNICAL OVERVIEW AND ARCHITECTURE
========================================
[Describe the overall data architecture: storage mode (Import/DirectQuery/Composite), 
 refresh strategy, deployment environment, capacity/licensing tier]

========================================
2. DATA MODEL SCHEMA — TABLE CATALOGUE
========================================
[For EACH table, provide:]
  TABLE NAME: [name]
  Storage Type: [Fact / Dimension / Bridge / Calculated]
  Row Estimate: [approximate based on context]
  Primary Key: [identify the key column]
  COLUMNS:
    [column name] | [data type] | [nullable Y/N] | [description/purpose]
    ... (all columns)

========================================
3. RELATIONSHIP MATRIX
========================================
[For EACH relationship:]
  FROM: [Table].[Column]  -->  TO: [Table].[Column]
  Cardinality: [One-to-Many / Many-to-One / One-to-One]
  Cross-filter Direction: [Single / Both]
  Active: [Yes / No]
  Purpose: [why this relationship exists]

========================================
4. DAX MEASURES — TECHNICAL SPECIFICATION
========================================
[For EACH measure:]
  MEASURE: [Name]
  Table: [Home table]
  DAX Expression:
    [full expression]
  Return Type: [Integer / Decimal / Text / Boolean]
  Dependencies: [other measures or columns this references]
  Performance Notes: [any CALCULATE, FILTER, iterator concerns]

========================================
5. DATA LINEAGE AND FLOW
========================================
[Describe how data flows from source to this model:
 Source System -> Power Query -> Data Model -> Reports]

========================================
6. PERFORMANCE DESIGN NOTES
========================================
[Column cardinality concerns, hide unused columns, aggregation opportunities,
 composite model recommendations, incremental refresh candidates]

========================================
7. TECHNICAL CONSTRAINTS AND DEPENDENCIES
========================================
[API versions, gateway requirements, dataset size limits, row-level security needs]

========================================
REVISION HISTORY
========================================
v1.0 | Initial draft | AutoDocAI
========================================

Be extremely detailed on the schema section — list every column with its data type."""

    user = f"""Generate the complete TDD for this Power BI semantic model:

DATASET: {ds}
WORKSPACE: {ws}

FULL TABLE SCHEMA:
{_format_tables_detailed(metadata.get('tables', []))}

ALL DAX MEASURES:
{_format_measures_detailed(metadata.get('measures', []))}

ALL RELATIONSHIPS:
{_format_relationships(metadata.get('relationships', []))}

Write the complete TDD. Be exhaustive on schema details — every column, every measure, every relationship."""
    return system, user


def fdd_prompt(metadata: dict) -> tuple[str, str]:
    """
    FDD = Functional Design Document
    Audience: Business Analysts, QA Teams, functional consultants
    Tone: Functional, process-oriented, bridges business and technical
    """
    ds = metadata.get('dataset_name', 'Unnamed')
    ws = metadata.get('workspace_name', 'Unknown')

    system = f"""You are a senior business analyst bridging business and IT. Write a FUNCTIONAL DESIGN DOCUMENT (FDD).

This is a FUNCTIONAL document — it describes WHAT the system does, not HOW it does it technically.
Audience: Business Analysts, QA Engineers, Functional Consultants, Product Owners.

OUTPUT FORMAT — use exactly this structure, plain text, no markdown symbols:

FUNCTIONAL DESIGN DOCUMENT
Dataset: {ds}
Workspace: {ws}
Document Version: 1.0
Status: Draft for Review

========================================
1. FUNCTIONAL OVERVIEW
========================================
[Describe the purpose of this model from a functional perspective:
 what business processes does it support? What questions does it answer?]

========================================
2. DATA SOURCES AND INPUT SPECIFICATION
========================================
[For each logical data domain (Sales, Customer, Product, etc.):]
  Domain: [Name]
  Source System: [infer from table/column names]
  Refresh Frequency: [Daily / Weekly / Real-time — infer from context]
  Data Owner: [Business team responsible]
  Key Input Fields: [most important columns in plain language]

========================================
3. BUSINESS LOGIC AND TRANSFORMATION RULES
========================================
[Document how raw data is transformed into business-meaningful information:]
  Rule ID: BL-001
  Rule Name: [descriptive name]
  Input: [source fields]
  Logic: [what transformation happens]
  Output: [resulting field/metric]
  Example: [concrete example with sample values]

[Repeat for each significant transformation — derive from measures and column names]

========================================
4. CALCULATED METRICS — FUNCTIONAL DESCRIPTION
========================================
[For EACH measure, describe in plain business language:]
  METRIC: [Measure Name]
  Business Definition: [what does this number mean to a business user]
  Calculation Method: [describe the logic without DAX syntax]
  Used In: [which reports or dashboards use this]
  Business Owner: [who is accountable for this metric]

========================================
5. FUNCTIONAL USE CASES
========================================
[Describe specific analytical scenarios this model enables:]
  USE CASE: UC-001 — [Name]
  User: [who performs this]
  Goal: [what they want to achieve]
  Steps: [how they interact with the data]
  Output: [what insight they get]

[List at least 5 use cases derived from the tables and measures available]

========================================
6. DATA VALIDATION AND ACCEPTANCE CRITERIA
========================================
[For each major data entity:]
  Entity: [Table name in plain language]
  Completeness Rule: [e.g., all orders must have a customer]
  Accuracy Rule: [e.g., price cannot be negative]
  Timeliness Rule: [e.g., data must be current as of previous business day]
  Acceptance Test: [how to verify the rule is satisfied]

========================================
7. FUNCTIONAL CONSTRAINTS AND DEPENDENCIES
========================================
[What external factors affect the functional behaviour:
 access permissions, data refresh windows, downstream report dependencies]

========================================
OPEN ITEMS AND DECISIONS REQUIRED
========================================
[List any functional questions that need business confirmation]
========================================

Make this practical and specific to the dataset. Derive real use cases from the table and measure names."""

    user = f"""Generate the complete FDD for this Power BI semantic model:

DATASET: {ds}
WORKSPACE: {ws}

TABLES AND COLUMNS:
{_format_tables(metadata.get('tables', []))}

MEASURES:
{_format_measures(metadata.get('measures', []))}

RELATIONSHIPS:
{_format_relationships(metadata.get('relationships', []))}

Write the complete FDD with all 7 sections fully populated. Minimum 700 words."""
    return system, user


def s2t_prompt(metadata: dict) -> tuple[str, str]:
    """
    S2T = Source-to-Target Mapping
    Audience: ETL Developers, Data Integration Engineers
    Tone: Very structured, tabular, precise
    """
    ds = metadata.get('dataset_name', 'Unnamed')
    ws = metadata.get('workspace_name', 'Unknown')

    system = f"""You are a data integration specialist. Write a SOURCE-TO-TARGET MAPPING DOCUMENT (S2T).

This is a DATA MAPPING document — the primary output is a detailed column-level mapping table.
Audience: ETL Developers, Data Integration Engineers, Data Warehouse Architects.

OUTPUT FORMAT — use exactly this structure:

SOURCE-TO-TARGET MAPPING DOCUMENT
Dataset: {ds}
Workspace: {ws}
Document Version: 1.0
Mapping Type: Power BI Semantic Model

========================================
1. DOCUMENT PURPOSE
========================================
[Brief paragraph explaining what this mapping document covers and how to use it]

========================================
2. SOURCE SYSTEMS INVENTORY
========================================
[List each inferred source system:]
  Source ID: SRC-001
  System Name: [inferred name e.g. "Sales Transaction System", "CRM", "ERP"]
  Type: [Relational DB / File / API / Warehouse]
  Tables Sourced: [which target tables come from this source]

========================================
3. TARGET MODEL OVERVIEW
========================================
[Describe the target Power BI semantic model structure:
 number of tables, fact/dimension split, relationships count]

========================================
4. COLUMN-LEVEL MAPPING TABLE
========================================
[THIS IS THE MAIN SECTION — be exhaustive, map EVERY column]

Use this exact pipe-delimited format:

SOURCE SYSTEM | SOURCE TABLE | SOURCE COLUMN | DATA TYPE | TARGET TABLE | TARGET COLUMN | TARGET TYPE | TRANSFORMATION RULE | NOTES
------------- | ------------ | ------------- | --------- | ------------ | ------------- | ----------- | ------------------- | -----

[Map every single column from every table. If source is unknown, write "Inferred: [system name]"]
[Transformation rules: Direct Mapping / Type Cast / Concatenation / Lookup / Calculated / Rename]

========================================
5. MEASURE DERIVATION MAPPING
========================================
[For each DAX measure, show what source columns feed into it:]

MEASURE NAME | SOURCE COLUMNS | AGGREGATION TYPE | DAX LOGIC SUMMARY | BUSINESS RULE
------------ | -------------- | ---------------- | ----------------- | -------------

========================================
6. RELATIONSHIP MAPPING
========================================
[Show how foreign keys connect tables:]

PARENT TABLE | PARENT KEY | CHILD TABLE | FOREIGN KEY | JOIN TYPE | FILTER DIRECTION
------------ | ---------- | ----------- | ----------- | --------- | ----------------

========================================
7. DATA LINEAGE NARRATIVE
========================================
[Write 2-3 paragraphs describing the end-to-end data flow:
 from source systems through to the Power BI semantic model]

========================================
8. MAPPING EXCEPTIONS AND UNMAPPED FIELDS
========================================
[List any columns that could not be mapped or require clarification]
========================================

The mapping table in section 4 MUST include every single column from every table."""

    user = f"""Create the complete S2T mapping document for this Power BI semantic model.

DATASET: {ds}
WORKSPACE: {ws}

ALL TABLES AND COLUMNS TO MAP:
{_format_tables_detailed(metadata.get('tables', []))}

MEASURES TO MAP:
{_format_measures_detailed(metadata.get('measures', []))}

RELATIONSHIPS:
{_format_relationships(metadata.get('relationships', []))}

Generate the complete S2T document. The column mapping table must cover every single column."""
    return system, user


def qa_report_prompt(metadata: dict, validation_results: dict | None = None) -> tuple[str, str]:
    """
    QA Report = Quality Assurance / Data Validation Report
    Audience: QA Engineers, Data Stewards, Governance Teams
    Tone: Analytical, findings-focused, with severity ratings
    """
    ds = metadata.get('dataset_name', 'Unnamed')
    ws = metadata.get('workspace_name', 'Unknown')

    system = f"""You are a QA lead and data quality engineer. Write a DATA QUALITY AND VALIDATION REPORT.

This is a QA ASSESSMENT document — it identifies data quality issues, risks, and recommendations.
Audience: QA Engineers, Data Governance Teams, Data Stewards.

OUTPUT FORMAT — use exactly this structure:

DATA QUALITY AND VALIDATION REPORT
Dataset: {ds}
Workspace: {ws}
Assessment Date: [Today]
Report Version: 1.0
Overall Rating: [PASS / CONDITIONAL PASS / FAIL — determine from findings]

========================================
EXECUTIVE FINDINGS SUMMARY
========================================
Overall Data Quality Score: [X/100]
Critical Issues Found: [count]
Warnings Found: [count]
Recommendations: [count]

[One paragraph summarising the quality posture of this dataset]

========================================
1. MODEL COMPLETENESS ASSESSMENT
========================================
1.1 Table Coverage
  Total Tables: {metadata.get('table_count', 0)}
  Tables with Descriptions: [assess from metadata]
  Tables without Descriptions: [list them — FINDING]
  Hidden Tables: [list any — note if appropriate]

1.2 Column Coverage
  [For each table, assess:]
  Table: [name] | Columns: [count] | Missing Types: [Y/N] | Hidden Cols: [count]

1.3 Measure Coverage
  Total Measures: {metadata.get('measure_count', 0)}
  Measures with Descriptions: [assess]
  Measures without Descriptions: [list — FINDING if any]

========================================
2. NAMING CONVENTION COMPLIANCE
========================================
[Assess each table and measure against standard naming conventions:]

  Check: Table names use PascalCase or consistent casing
  Status: [PASS / FAIL]
  Violations: [list any violations]

  Check: No spaces in column names
  Status: [PASS / FAIL]
  Violations: [list any violations]

  Check: Measures follow Verb_Noun pattern (e.g. Total_Sales, Count_Customers)
  Status: [PASS / FAIL]
  Violations: [list any]

  Check: No duplicate table names or near-duplicates
  Status: [PASS / FAIL]
  Violations: [list if found]

========================================
3. RELATIONSHIP INTEGRITY ANALYSIS
========================================
[For each relationship:]
  Relationship: [From] -> [To]
  Cardinality: [expected]
  Risk: [Orphan rows possible? Fan trap? Chasm trap?]
  Status: [OK / WARNING / CRITICAL]

Overall Relationship Health: [assessment]
Missing Relationships: [identify tables with no relationships — potential isolation issue]

========================================
4. DAX MEASURE QUALITY REVIEW
========================================
[For each measure, analyse the expression:]
  MEASURE: [name]
  Expression Complexity: [Simple / Moderate / Complex]
  Uses CALCULATE: [Y/N]
  Uses iterators (SUMX, etc.): [Y/N]
  Performance Risk: [Low / Medium / High]
  Logic Issue Detected: [Y/N — describe any suspicious patterns]
  Recommendation: [specific improvement if needed]

========================================
5. DATA MODEL BEST PRACTICE CHECKS
========================================
[Check against Power BI best practices:]

  BP-001: Star schema design
  Status: [PASS / WARNING / FAIL]
  Finding: [what was found]

  BP-002: Fact tables contain no descriptive text columns
  Status: [PASS / WARNING / FAIL]
  Finding: [what was found]

  BP-003: Date table is marked as date table
  Status: [PASS / WARNING / FAIL]
  Finding: [what was found]

  BP-004: Bidirectional relationships used sparingly
  Status: [PASS / WARNING / FAIL]
  Finding: [what was found]

  BP-005: No calculated columns where measures would suffice
  Status: [PASS / WARNING / FAIL]
  Finding: [what was found]

========================================
6. RISK REGISTER
========================================
[List each identified risk:]
  RISK ID | SEVERITY | DESCRIPTION | IMPACT | RECOMMENDED ACTION
  -------- | -------- | ----------- | ------ | ------------------

========================================
7. RECOMMENDATIONS — PRIORITISED ACTION LIST
========================================
Priority 1 — Critical (Fix Before Production):
[numbered list]

Priority 2 — Important (Fix in Next Sprint):
[numbered list]

Priority 3 — Nice to Have (Technical Debt):
[numbered list]

========================================
OVERALL DATA QUALITY RATING: [HIGH / MEDIUM / LOW]
Justification: [one paragraph]
========================================

Be specific and reference actual table names, column names, and measure names in your findings."""

    validation_str = ""
    if validation_results:
        validation_str = f"\nVALIDATION TEST RESULTS:\n{validation_results}\n"

    user = f"""Generate the complete QA Validation Report for this Power BI semantic model:

DATASET: {ds}
WORKSPACE: {ws}
{validation_str}
TABLES TO ASSESS:
{_format_tables_detailed(metadata.get('tables', []))}

MEASURES TO ASSESS:
{_format_measures_detailed(metadata.get('measures', []))}

RELATIONSHIPS TO ASSESS:
{_format_relationships(metadata.get('relationships', []))}

Write the complete QA report. Be critical and specific. Reference actual names in findings."""
    return system, user


def audit_score_prompt(metadata: dict, generated_docs: dict) -> tuple[str, str]:
    system = """You are a data governance auditor scoring documentation completeness.
Be critical and objective. Score each category out of 100.
Return your response as valid JSON matching this exact schema:
{
  "overall_score": <int 0-100>,
  "grade": "<A/B/C/D/F>",
  "categories": {
    "data_model_documentation": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]},
    "business_context": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]},
    "technical_completeness": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]},
    "naming_conventions": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]},
    "relationship_documentation": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]},
    "measure_documentation": {"score": <int>, "findings": "<string>", "gaps": ["<string>"]}
  },
  "top_risks": ["<string>", "<string>", "<string>"],
  "recommendations": ["<string>", "<string>", "<string>"]
}
Return ONLY valid JSON, no markdown, no preamble."""

    docs_summary = {k: "generated" if v else "missing" for k, v in generated_docs.items()}

    user = f"""Score the audit-readiness of this Power BI project documentation:

DATASET: {metadata.get('dataset_name', 'Unnamed')}
TABLE COUNT: {len(metadata.get('tables', []))}
MEASURE COUNT: {len(metadata.get('measures', []))}
RELATIONSHIP COUNT: {len(metadata.get('relationships', []))}

DOCUMENTS GENERATED: {docs_summary}

TABLES:
{_format_tables(metadata.get('tables', []))}

MEASURES:
{_format_measures(metadata.get('measures', []))}

Score the documentation now. Return JSON only."""
    return system, user


def chat_prompt(metadata: dict, conversation_history: list[dict], user_question: str) -> tuple[str, str]:
    system = f"""You are AutoDocAI Assistant — an expert on this specific Power BI project.
You have complete knowledge of the data model below. Answer questions accurately and concisely.
If asked about something not in the metadata, say so clearly.

=== PROJECT METADATA ===
DATASET: {metadata.get('dataset_name', 'Unnamed')}
WORKSPACE: {metadata.get('workspace_name', 'Unknown')}

TABLES:
{_format_tables_detailed(metadata.get('tables', []))}

MEASURES:
{_format_measures_detailed(metadata.get('measures', []))}

RELATIONSHIPS:
{_format_relationships(metadata.get('relationships', []))}
=== END METADATA ===

Be specific. Reference actual table/column/measure names in your answers."""

    return system, user_question


def diff_narrative_prompt(old_metadata: dict, new_metadata: dict, diff_summary: dict) -> tuple[str, str]:
    system = """You are a technical writer explaining what changed in a Power BI model between two versions.

Write a clear change narrative in plain text with 3 sections:
1. SUMMARY OF CHANGES
2. DETAILED CHANGES
3. IMPACT ASSESSMENT

Be specific about table names, column names, and measure names.
Do not use markdown symbols."""

    user = f"""Explain the changes between these two versions of a Power BI model:

DATASET: {old_metadata.get('dataset_name', 'Unnamed')}

CHANGES DETECTED:
{diff_summary}

OLD VERSION: {len(old_metadata.get('tables', []))} tables, {len(old_metadata.get('measures', []))} measures
NEW VERSION: {len(new_metadata.get('tables', []))} tables, {len(new_metadata.get('measures', []))} measures

Write the change narrative now."""
    return system, user


# ─── Private formatting helpers ─────────────────────────────────────────────

def _format_tables(tables: list) -> str:
    if not tables:
        return "No tables found."
    lines = []
    for t in tables:
        col_names = [c.get('name', '') for c in t.get('columns', [])]
        lines.append(
            f"  - {t.get('name', 'Unknown')} "
            f"({len(col_names)} cols): {', '.join(col_names[:8])}"
            f"{'...' if len(col_names) > 8 else ''}"
        )
    return "\n".join(lines)


def _format_tables_detailed(tables: list) -> str:
    if not tables:
        return "No tables found."
    lines = []
    for t in tables:
        lines.append(f"\nTABLE: {t.get('name', 'Unknown')}")
        cols = t.get('columns', [])
        if cols:
            for col in cols:
                dtype = col.get('dataType', 'unknown')
                hidden = " [hidden]" if col.get('isHidden') else ""
                desc = f" -- {col.get('description','')}" if col.get('description') else ""
                lines.append(f"    - {col.get('name', '?')} [{dtype}]{hidden}{desc}")
        else:
            lines.append("    (no columns)")
    return "\n".join(lines)


def _format_measures(measures: list) -> str:
    if not measures:
        return "No measures found."
    lines = []
    for m in measures[:30]:
        expr = m.get('expression', 'N/A')
        lines.append(f"  - {m.get('name', '?')} = {expr[:100]}{'...' if len(expr) > 100 else ''}")
    if len(measures) > 30:
        lines.append(f"  ... and {len(measures) - 30} more measures")
    return "\n".join(lines)


def _format_measures_detailed(measures: list) -> str:
    if not measures:
        return "No measures found."
    lines = []
    for m in measures[:25]:
        lines.append(f"\nMEASURE: {m.get('name', '?')}")
        lines.append(f"  Home Table: {m.get('table', 'Unknown')}")
        lines.append(f"  Format: {m.get('formatString', 'none')}")
        expr = m.get('expression', 'N/A')
        lines.append(f"  DAX: {expr[:300]}{'...' if len(expr) > 300 else ''}")
        if m.get('description'):
            lines.append(f"  Description: {m.get('description')}")
    if len(measures) > 25:
        lines.append(f"\n... and {len(measures) - 25} more measures")
    return "\n".join(lines)


def _format_relationships(relationships: list) -> str:
    if not relationships:
        return "No relationships found."
    lines = []
    for r in relationships:
        lines.append(
            f"  - {r.get('fromTable', '?')}[{r.get('fromColumn', '?')}] "
            f"-> {r.get('toTable', '?')}[{r.get('toColumn', '?')}] "
            f"| Filter: {r.get('crossFilteringBehavior', 'single')}"
        )
    return "\n".join(lines)