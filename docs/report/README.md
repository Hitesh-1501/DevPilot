# DevPilot final-year report

The editable submission document and its Microsoft Word PDF export are in `final/`.
`TEMPLATE_AUDIT.md` records the original college format and resolved template conflicts.
`PROJECT_CONTENT_MATRIX.md` maps technical descriptions to current source and retained evidence.
`FINAL_REPORT_QA.md` records final pagination, field checks and visual review.

## Reproduction

The report is assembled by editing a copy of the original resources template; the master is never overwritten. The master filename available on this machine is `Project_Report_Format_new.docx`, without the `(1)` suffix mentioned in the request. Its checksum is enforced by the builder.

1. Use the bundled Python runtime with python-docx and Pillow to run `work/make_diagrams.py` from the repository root.
2. Run `work/build_report.py`. Its content source is `work/report_content.md`; schema, route and figure inventories are retained alongside it.
3. Run `work/finalize_word.ps1` with Microsoft Word available. This refreshes the actual built-in index styles, repeatedly updates fields and pagination, saves the DOCX, and exports the PDF. A builder-only DOCX has unrefreshed indexes and is not the delivery artifact.
4. Run `work/verify_report.py` for read-only package, typography, margin, caption and cached-page-reference checks.
5. Render every PDF page with Poppler and visually inspect all pages after layout changes. Automated checks do not replace visual inspection.

Scripts contain this machine's resource paths. The earlier issue-detail capture is in the resources directory; the other captures are retained application screenshots under `docs/sprint/day-10/`. All images are embedded in the final DOCX, so viewing the finished report does not depend on those source paths.

The bundled LibreOffice renderer was attempted but no bundled soffice executable was available. Native Microsoft Word was used for reliable field refresh and PDF export; Poppler supplied the raster review pages. Temporary renders and extracted resource text are ignored in `work/`. Reproducible authoring sources and verification results remain available.

No application dependencies, source files, database records or remote repository state were changed by report authoring. Test counts in the report are attributed historical evidence, not newly executed tests.
