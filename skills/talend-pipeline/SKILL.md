---
name: talend-pipeline
description: "Creates, reviews, tidies and documents Jobs and pipelines for Talend Open Studio for Big Data 8.0.1. Use to create or clone a Job, prepare a ZIP for Import Items, clean up Jobs, folders and connections, arrange components in labelled zones (connection, input, transform, filter, output), or write the document that explains the components and functions of a pipeline."
---

# Talend Open Studio for Big Data pipelines

## Choose the guide

| Request | Read | Script |
|---|---|---|
| Create a Job or pipeline | [references/creation.md](references/creation.md) | `clone_job.py`, `check_package.py` |
| Review and clean up Jobs, folders, connections | [references/review.md](references/review.md) | `review_job.py` |
| Tidy the drawing and mark the zones | [references/layout.md](references/layout.md) | `layout_job.py` |
| Explain how a pipeline is built | [references/documentation.md](references/documentation.md) | `document_job.py` |

Read only the guides you need. For a complete job the order is: creation, review, layout, documentation.

## Rules that always apply

1. **Never invent the native format.** A new Job starts from a real Studio export. If there is none, ask for it and stop.
2. **Never touch the original.** Work on a copy or on an Export Items ZIP. Never write to the workspace while the Studio is open.
3. **Move, rename or delete Jobs, folders and connections only from the Studio.** The files contain relative paths and cross-references that the Studio updates itself.
4. **Before deleting, list the items and ask for confirmation.** An isolated or disabled component may be there for a reason.
5. **No secrets in clear text.** Passwords, tokens and keys never appear in Jobs, documents or replies.
6. **Claim success only after testing in the Studio:** import, open, compile, run. Until then the result is "statically checked".

## Commands

Paths are relative to the skill folder. Requires Python 3.8 or later, no extra libraries.

```sh
python scripts/review_job.py   export.zip --out review.md
python scripts/layout_job.py   export.zip --out tidy.zip --svg previews
python scripts/document_job.py export.zip --out documents
python scripts/clone_job.py    reference.zip --old REF_NAME --new NEW_NAME --out new.zip
python scripts/check_package.py new.zip reference.zip
```

`review_job.py` and `document_job.py` also accept an `.item` file or a project folder. `layout_job.py` accepts an `.item` file or a ZIP. Zone notes are in English by default; use `--lang it` for Italian.
