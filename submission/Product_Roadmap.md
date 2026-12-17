# BriefReady — Product Roadmap

**Team:** Team Cipher  
**Product:** BriefReady — Expectation Alignment Engine  

This roadmap separates future development phases into Short Term, Medium Term, and Long Term goals. None of the items below are claimed as implemented in the current release.

---

## Short Term (Post-Competition Polish)

- **Improving Requirement Extraction:** Expand domain-specific extraction patterns and LLM structured-output tuning across software, design, marketing, and consulting briefs.
- **Better Ambiguity Detection:** Detect subtle implicit assumptions (e.g., browser support, localization, compliance, data migration) and multi-sentence contradictions.
- **More Explainable Risk Prioritisation:** Allow teams to tune category weights (timeline vs. budget vs. technical risk) and surface dependency impact summaries on each risk item.
- **Stronger Scope Comparison:** Improve semantic matching between paraphrased follow-up emails and multi-line brief items in deterministic mode.
- **Improved Export Formats:** Add structured JSON export and clean downloadable PDF brief export directly from the browser.

---

## Medium Term (Workspace & Lifecycle)

- **Persistent Project Workspaces:** Add optional database storage (e.g., PostgreSQL / Supabase) so users can manage multiple client projects instead of a single browser `localStorage` session.
- **Version History for Approved Briefs:** Track immutable brief snapshots (v1.0, v1.1) whenever a Scope Guard change is manually accepted by the user.
- **Better Document Import/Export:** Support importing `.txt`, `.md`, `.pdf`, or `.docx` discovery notes alongside paste input, and exporting formatted Notion/Linear/Jira task packs.
- **Advanced Requirement Dependency Analysis:** Interactive dependency mapping showing how unresolved architectural or content decisions cascade across deliverables and milestones.

---

## Long Term (Collaboration & Ecosystem)

- **Team Collaboration:** Multi-member agency review allowing PMs, designers, and engineers to comment on interpretations and risk priorities together.
- **Client Approval Workflows:** Shareable read/confirm links where clients can directly review Interpretation Lab options and sign off on *"To be confirmed"* items in-app.
- **Project Management Integrations:** Sync confirmed deliverables checklists and approved scope changes with Linear, Jira, Notion, or Asana.
- **Advanced Project Change Tracking:** Multi-week scope drift analytics comparing initial agreed briefs against cumulative change orders across a project lifecycle.
