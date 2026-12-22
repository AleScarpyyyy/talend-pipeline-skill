# Documenting a pipeline

## Generate the document

```sh
python scripts/document_job.py export.zip --out documents
```

Creates one Markdown file per Job with these sections:

| Section | Content |
|---|---|
| 1. Summary | purpose, number of components, sources, targets |
| 2. Structure | flow diagram divided by zone |
| 3. Zones | which components are in each zone |
| 4. Links | data flows and triggers |
| 5. Context variables | name, type and value, with secrets hidden |
| 6. Components | settings, schema, conditions, `tMap` details |
| 7. Functions used | Talend routines, custom routines, Java methods, SQL functions, aggregations |
| 8. Operation and notes | schedule, failures, reruns |

The diagram uses Mermaid, which GitHub displays directly.

## Complete it by hand

The script describes **how** the Job is built. The **why** must be written by someone who knows it:

1. **Purpose:** one or two sentences about the result. "Loads the shop's orders into the data warehouse every night", not "reads a CSV and writes to MySQL".
2. **Business rules:** the reason behind filters and calculations ("test orders, customer code 999, are excluded").
3. **Functions:** for each custom routine, what it receives, what it returns, an example.
4. **Operation:** schedule, typical duration, who to notify, how to rerun.

Do not invent this information: if it is missing, ask for it or leave "to be completed".

## Before sharing it

- [ ] No `to be completed` left
- [ ] No confidential data in queries, Java code or paths. The script hides passwords and sensitive variables, but cannot recognise a secret written inside a query or expression
- [ ] Job version is the same as in the Studio
- [ ] Document regenerated after the last change

Regenerating overwrites the file: keep handwritten parts in a separate document, or copy them back.
