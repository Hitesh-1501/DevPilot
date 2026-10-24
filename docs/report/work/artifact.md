# College template audit

Master located: `C:/Users/Asus/Documents/DevPilotAI_resouces/Project_Report_Format_new.docx`.
The `(1)` filename in the brief was not found in the repository, Documents or Downloads. A same-named Downloads copy is open/locked; the resources copy is readable and contains the described institutional material.

Original SHA-256: `977dcbf227e27f6852a6004169469dfd52b36e9c111305ef624076c939e07bdf`.
Read-only Microsoft Word render: 19 pages. Package inventory: `work/template-package.json`; extracted slot inventory: `work/template_text.txt`. No modification to the master is authorized or planned.

## Preserved front matter and slots

1. Original first-page report cover: fixed degree, institution, department, submission wording, academic year and original floating college logo. Replace only title, three student names/roll numbers and guide; clear unused fourth/fifth sample text while retaining its paragraph slots.
2. Original certificate: college/department headers, CERTIFICATE, certification wording, Date blank, Place Jalgaon, HoD and Guide signature areas. Replace title/student variables only. No signatures, approval dates or unknown HoD name supplied.
3. Acknowledgement and student-name table; adapt project/guide variables and three-student group.
4. Page Index, List of Figures, List of Tables, Abbreviations, Nomenclature, Abstract and keywords.
5. Eight chapters, References, Publications and Certifications; appendices allowed by instruction pages.

The template's Page Index prescribes Introduction; Literature Review; Project Planning and Management; System Analysis and Design; Coding and Implementation; Testing; Results and Discussion; Conclusion and Future Scope. This matches the user's explicit eight-chapter brief. The later legacy Sem-II guidance instead splits Analysis/Design and omits Literature Review. The Page Index/current user chapter order governs; legacy mandatory subjects are covered inside the corresponding chapters. Original subsection topics 1.1–1.4, 3.1–3.3, 4.1–4.5, 5.1–5.2 and 6.1–6.2 are retained. Additional subsections extend them without replacing prescribed subjects.

Instruction/sample-only pages beginning “Format of PROJECT Report” and wireless-network prose/sample references/index rows are replaced or omitted from the submitted report. Institutional certification text is not sample technical content and is retained.

## Package, media and page system

Seven original section properties; body child boundaries at 35, 64, 85, 105, 139, 187 and final sectPr. Three footer parts and one header part. Original `word/media/image1.png` is the sole image (15,953 bytes). Its anchored drawing at body child 24 is approximately 1.7403 × 0.9833 inches, behind text, horizontally margin-relative offset 2.0667 inches and vertically paragraph-relative offset 0.1153 inches. Preserve image bytes, relationship, extent/aspect and anchored placement. No watermark was detected. No rich-text content controls were detected. Existing fields are only a sample internal hyperlink; indices/page values are static sample content, not working TOC/TOF fields.

Recorded original geometry: A4-like 8.2708 × 11.6944 inches; cover margins 1/1/1.3/0.7 inches (top/bottom/left/right); later sections 1.5/1.3/1.3/0.7. Cover header/footer 0.5/0.5; later header 0, footer approximately 0.498 or 0.8 inches. Original section numbering is lower Roman then restarted Arabic and conflicts with explicit instructions.

The explicit formatting pages override these inconsistent sample defaults for new technical content: A4; top 1, bottom 1.15, left 1.5, right 0.6 inches. Preserve cover/certificate source geometry to avoid altering the institutional design; record this intentional institutional exception. Use original footer institutional text with an actual centered PAGE field on numbered sections. Cover and certificate remain unnumbered; Roman preliminary pages precede Abstract; Arabic numbering begins at Abstract as the explicit instructions specify, continuing through references/appendices.

## Typography and layout rules

Body Times New Roman 12 pt, 1.5 lines, justified; first-line indent 1 cm except first paragraph after a heading. First/second/third heading levels Times New Roman bold 20/18/14 pt with 12 pt before. Chapter label Times New Roman bold 16 pt, right aligned; 2.25 pt horizontal rule after chapter name. Abstract heading 14 pt bold; body italic 12 pt, ≤150 words. Captions Garamond bold 12 pt centered; table captions above and figure captions below. References numbered, 1.5 lines, URLs/publication details italic.

Original styles are inconsistent with these instructions (Normal inherits Calibri; Heading 1 24.5 pt, Heading 2 17 pt with negative indent). Preserve institutional direct formatting and implement the explicit requirements through scoped report styles/heading styles. Do not impose a generic theme.

Original tables: acknowledgement 2 columns (blank spacer and student name), Page Index 2 columns, figure/table indexes 3 columns, abbreviation table 2 columns. The acknowledgement table is cloned and adapted to three student rows and the explicit printable width. Mostly borderless index presentation. Reuse index layout with automatic fields, right-aligned page tabs and dot leaders; technical tables use simple restrained grids, repeated headers, wrapped text, bounded widths and no fixed row heights. Original static sample numbering is replaced by actual chapter-scoped captions and Word fields.

## Rendering and fidelity gates

Packaged `render_docx.py` was attempted; no `soffice.exe` is available. Native Microsoft Word successfully exported a read-only template PDF. Use Word for final field refresh and PDF export, then bundled Poppler for page images. No desktop LibreOffice fallback is used.

Preserve original logo bytes and certificate fixed text; compare cover/certificate renders, confirm original template hash, inspect all final page images, and verify Word-generated TOC/TOF page references against PDF text and physical page positions. Preserve required blanks. No personal identifier beyond the supplied roll numbers is permitted.

Native Word reserializes numbering, font-table and separator-only footnote/endnote XML during save. These are not byte-identical after field refresh: both note parts still contain their two separators and no note text; the numbering part retains 22 child definitions. The original logo, theme and retained custom XML remain byte-identical. The final ZIP package is intentionally not claimed to be binary-identical to the master.

Final authored content slots: report_content.md; builder: build_report.py. Institutional cover/certificate body children 0-64 and acknowledgement name table are retained and adapted only in variable slots. Word fields are refreshed by finalize_word.ps1. See FINAL_REPORT_QA.md for delivery verification.
