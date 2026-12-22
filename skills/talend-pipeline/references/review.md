# Reviewing and cleaning up Jobs, folders and connections

## Procedure

1. **Save a copy:** in the Studio, right-click the Job or folder, **Export Items**, ZIP archive.
2. **Analyse:** `python scripts/review_job.py export.zip --out review.md`.
3. **Share the plan:** what is fixed, moved and deleted. Wait for confirmation before every deletion.
4. **Fix in the Studio** in this order: security, connections, logic, names, drawing.
5. **Compare results:** same input before and after, same output.
6. **Run the review again** and check that no errors remain.

Do not change logic and drawing in the same step: if the output changes, you will not know why.

## Report codes

| Code | Level | How to fix |
|---|---|---|
| `PASSWORD` | Error | Move the password to Metadata or a context variable. Even encrypted, it stays tied to the Job; an encrypted empty password can also be reported |
| `CONTEXT_SECRET` | Error | Change the variable type to **Password** |
| `NO_COMMIT` | Error | Add a commit after the output, or enable **Auto Commit** |
| `OWN_CONNECTION` | Warning | Enable **Use an existing connection** and choose the Job's connection |
| `NOT_CLOSED` | Warning | Add the Close component under `tPostjob` |
| `UNUSED` | Warning | Connect it to the components that need it, or delete it |
| `HARDCODED_HOST`, `HARDCODED_PATH` | Warning | Replace with a context variable |
| `ISOLATED` | Warning | Connect the component or delete it |
| `OVERLAP` | Warning | Run `layout_job.py` |
| `DUPLICATE_NAME` | Warning | Keep one Job, archive the others |
| `OUTSIDE_PREJOB` | Note | Move the connection under `tPrejob` |
| `DISABLED` | Note | Delete it, or explain in a note why it stays |
| `LABEL`, `FLOW_NAMES`, `JOB_NAME`, `TEMPORARY_NAME` | Note | Apply the names in [creation.md](creation.md#2-names) |
| `DEBUG_LOG` | Note | Remove `tLogRow` before production |
| `ERROR_HANDLING` | Note | Add `tLogCatcher` or an error branch |
| `BACKWARD_FLOW`, `NO_ZONES` | Note | Run `layout_job.py` |
| `FOLDER`, `EMPTY_JOB` | Note | Move or delete from the Repository |

A `FILE` error means the file could not be read as a Job.

The script reads the structure, not the data. Check by hand: join keys, join type, table actions, queries, null handling.

## Repository folders

Recommended structure under **Job Designs > Standard**:

```
00_MAIN        main Jobs that orchestrate the others
10_INGESTION   reading from the sources
20_TRANSFORM   cleaning, joins, calculations
30_LOAD        writing to the targets
80_UTILITIES   checks, logs, notifications
99_ARCHIVE     old versions and tests, to delete after confirmation
```

With several business areas, create the area folder first (`SALES/10_INGESTION`). Three levels at most.

**Always move items from the Studio**, by dragging them in the Repository. Each `.properties` file holds the folder path (`ItemState path`) and a relative reference to `talend.project`: moving files in the file manager breaks both.

Before moving or renaming a Job, check which Jobs call it with `tRunJob` (right-click, **Impact Analysis** if available, or search for the name in the generated documents).

## Connections

1. List the connections in **Metadata** and those typed into components (codes `PASSWORD`, `HARDCODED_HOST`, `OWN_CONNECTION`).
2. Keep **one connection per system** and merge duplicates that point to the same host and database.
3. Open the remaining connection, **Export as context**, and create the `DEV`, `TEST` and `PROD` environments.
4. In the components set **Property Type: Repository**.
5. Delete a duplicate only when no Job uses it any more.
6. Use **Test connection** in every environment.

If a password was saved in a shared or published Job, change it on the system too: removing it from the Job is not enough.
