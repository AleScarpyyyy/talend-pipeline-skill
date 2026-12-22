# Changelog

## 0.2.0 – unreleased
- The whole project is now in English. Zone notes can still be written in Italian with `--lang it`.
- Guides for creation, review, layout and documentation in `skills/talend-pipeline/references/`.
- `layout_job.py`: tidy arrangement, zone notes and SVG preview.
- `review_job.py`: review of Jobs, folders and connections.
- `document_job.py`: Markdown document with structure, components and functions used.
- `clone_job.py`: `--version` no longer alters the XML header; the `.screenshot` is renamed too; labels equal to the Job name are left alone; stops if the name is ambiguous.
- `check_package.py`: no more false errors on generated folders, routines, SQL patterns and shared ids.
- File format verified on real 8.0.1 Jobs.

## 0.1.0 – unreleased
- `talend-pipeline` skill (workflow based on a reference export).
- `clone_job.py`, `check_package.py`.
- `JobValidation` routine and test CSV files (sample and edge cases).
