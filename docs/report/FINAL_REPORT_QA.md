# Final report QA

Verified 15 October 2026. Final source baseline: `abd86e96a479cf608d9db52b6597565c7c795b53` on `codex/day-10-ui-redesign`.

## Delivery result

| Check | Actual result |
|---|---|
| Final editable document | `final/DevPilot_Final_Year_Project_Report.docx` |
| Final PDF | `final/DevPilot_Final_Year_Project_Report.pdf` |
| Final page count | **65 physical pages** |
| Main structure | Eight prescribed chapters, References, Publications and Certifications, Appendices A–C |
| Figures | **26**: 14 technical diagrams and 12 application captures |
| Numbered tables | **17**, including appendix tables A.1 and B.1 |
| Other tables | Original-style acknowledgement name table, abbreviations and nomenclature |
| Abstract | **128 words**, italic body; within the 150-word maximum |
| References | 14 numbered entries; primary papers, official documentation and attributed internal evidence |
| Word indexes | One TOC and two caption-generated lists, refreshed and cached by native Word |
| Page-reference checks | **118 checked; zero failures** |
| Empty accidental pages | None |
| Text outside printable bounds | None in numbered sections; whitespace glyphs excluded from the coordinate check |
| Unresolved fields/sample placeholders | None found |

## College format and institutional preservation

The report was built from a working copy of the resources master, not the previous draft. The available master is named `Project_Report_Format_new.docx`; the `(1)` variant was not found. The master remains unchanged with SHA-256 `977dcbf227e27f6852a6004169469dfd52b36e9c111305ef624076c939e07bdf`.

The original college logo is retained **byte-for-byte**. Its original anchored placement, offsets and dimensions are unchanged: approximately 1.7403 × 0.9833 inches. Cover and certificate were compared with the original rendered template. The original cover/certificate body content is unchanged except legitimate project-title, guide and three student-name/roll-number substitutions; the fixed-text comparison passed. Empty fourth/fifth student paragraphs remain to preserve layout. The acknowledgement's original borderless spacer/name table is retained and adapted to three rows and the explicit printable width.

The certificate retains its original college/department headings, certification wording, Date blank, Place: Jalgaon, and HoD/Guide approval areas. No signatures, approval date or unknown HoD name were invented. The supplied roll numbers appear correctly; no additional personal identifier or PRN field is included in the submitted report.

Compliance is assessed against the **explicit template instructions with the documented institutional exceptions**, not a generic Word theme. A4 and top/bottom/left/right margins of 1/1.15/1.5/0.6 inches apply to new preliminary and technical sections. Original cover geometry (1/1/1.3/0.7) and certificate geometry (1.5/1.3/1.3/0.7) are preserved to protect the institutional design. The template's conflicting chapter instructions are resolved using its Page Index and the user's eight-chapter sequence, as explained in `TEMPLATE_AUDIT.md`.

Body text is Times New Roman 12 pt, justified, 1.5-spaced, with 1 cm first-line indentation except the first paragraph after a heading. Heading levels are 20/18/14 pt bold Times New Roman; the right-aligned chapter label is 16 pt bold. Chapter rules are retained. Captions are centered Garamond 12 pt bold, above tables and below figures. Technical tables remain 12 pt with single-spaced cell text, readable padding, repeated header rows and non-splitting rows. Indexes are Times New Roman 12 pt with single spacing and aligned page-number tabs/dot leaders. Short code extracts use Courier New 9 pt and single spacing. These compact table/index/code treatments do not change the body-text rules.

Native Word reserializes numbering, font-table and separator-only note parts when saving. Their ZIP bytes are not claimed unchanged. Both note parts retain two separators and no note text; numbering retains 22 child definitions. Original logo, theme and retained custom XML bytes remain unchanged.

## Numbering and index verification

Cover and certificate are unnumbered. Acknowledgement starts Roman I on physical page 3; preliminary numbering continues through VI on physical page 8. The template's explicit instruction starts Arabic numbering at **Abstract**, which is Arabic 1 on physical page 9. Chapter 1 begins at Arabic 2 on physical page 10. Arabic numbering continues without restart through Arabic 57 on physical page 65.

The two-page Page Index, List of Figures and List of Tables were refreshed after final pagination. The verification script resolves all 118 cached PAGEREF results to their heading/caption text in the rendered PDF and compares the actual logical footer number. All passed. Chapter-scoped SEQ captions and appendix A/B captions are retained as editable Word fields. No duplicate figure/table entries or broken reference messages were observed. The remaining publication/certification entry lines are intentional institutional blanks.

## Visual inspection

The original 19-page template and every report page were inspected as individual page images, alongside overview contact sheets during earlier passes. Final coverage is **physical pages 1–65 inclusive**. Individual review covered the cover/certificate, preliminary indexes, all eight chapters, every diagram and screenshot, continued tables, references, signature/entry blanks and the last appendix page.

Final page images were generated at 120 dpi (approximately 993 × 1404 pixels) from the Microsoft Word PDF with bundled Poppler. Across revisions, unchanged page bodies were carried forward only after pixel-hash comparison with previously inspected images; changed bodies and refreshed indexes were reinspected. After the last bibliography correction, 64 complete page images were byte-identical to the preceding reviewed render; physical page 22 was reinspected individually. Footers/page sequences and all index references were independently checked against the final PDF.

Resolved during review: a sparse TOC continuation, Word's default index font, a split nomenclature table, short chapter-overflow pages, clipped diagram labels, an ambiguous agent connector, a blank configuration capture, a cropped diff capture, a caption describing content outside its screenshot, and a wrapped API-table header. Final review found no clipped/overlapping content, missing captions, distorted logo, footer collisions, orphaned headings or accidental blank pages. Longer endpoint/entity identifiers wrap within cells rather than overflowing.

Review artifacts remain locally in ignored `work/` directories; final images are inventoried in `work/submission-pages.json`. Read-only automated checks and their detailed field results are in `work/verification.json`. These checks supplement the visual review; they are not presented as a substitute for it.

## Diagram inventory

Editable SVG and PNG sources are in `diagrams/`: system architecture, module architecture, context DFD, level-one DFD, developer use cases, OAuth/onboarding, analysis/planning, agent/dependency handoff, identity ER, workflow ER, coding lifecycle, publication sequence, workflow states and testing/review. See `diagrams/README.md` for figure numbers and file stems.

The complete-user sequence/activity topics are consolidated into the publication, dependency and proposal figures. No calendar Gantt was invented without an agreed dated allocation. ER entities/keys derive from the fourteen actual SQLAlchemy models; tasks/proposals/findings are JSONB, not fabricated tables. Diagram backgrounds and colors are restrained for academic printing.

## Technical content verification and limits

The content matrix maps claims to requirements, active source, models/migrations, actual route decorators and sprint evidence. The report preserves the layered API/service/repository architecture, LangGraph/state/agent/client/provider path, confirmed Redis authentication usage, bounded repository reads, current task classification, trusted patch baselines and separate publication approval. No undocumented cloud service, queue or vector database is asserted.

Historical results are attributed to their original scopes: latest focused AI 201 passed/4 optional Docker skips, API 50 passed, frontend 18 passed; earlier broad suite 403 passed/9 opt-in live GitHub skips. These overlapping counts are not summed. No application test suite, generated-code runtime test, Gemini request or live publication was executed to author this report.

The documented Day 9.1 PR #2 is a historical one-file Markdown publication outcome, not a new live verification, merged feature, or Kotlin runtime acceptance result. Current runner source supports constrained Python checks, but optional Docker execution and Kotlin/Android runtime success remain unverified in the retained evidence. Planned knowledge learning and outstanding private-repository/live-effectiveness validation remain qualified.

Only available actual application captures are used; the repository-selection fixture is labeled, older captures retain context, and the full saved Markdown diff is shown. Missing current dashboard/reports/notifications, a usable configuration capture, and a current PR screenshot are documented rather than fabricated. Screenshot values do not become benchmark results.

## Remaining actions and known limits

- The college must complete the original date/signature/approval areas. Publication/certification entries remain blank unless authentic evidence is supplied.
- Microsoft Word PDF output was verified. Physical printing/binding and other Word-rendering engines were not tested; refresh fields after future document edits.
- Project limitations and missing screenshot/runtime evidence listed above are intentionally preserved in the report. They are not formatting failures or claims of completed work.

Only `docs/report/` was added. No application dependencies/source, database, original template, remote branch or publication state was changed. No commit, push, merge or deployment was performed. Git status/diff checks and independent UTF-8/whitespace, ZIP, SVG and PDF-package checks accompany delivery.

## Final file checksums

- DOCX: `e229f0511687e2840ba3b86faf6307c0338eb19c96c3dd1eed6211df5dcd8edc`
- PDF: `61b7f29e451ae84d10defa7a34742ef9d41576e8329a64ede4d352b82b418469`
