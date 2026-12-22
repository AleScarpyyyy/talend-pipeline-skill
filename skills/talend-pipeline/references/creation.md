# Creating a clean, working pipeline

## 1. Specification

Write down these answers before opening the Studio:

| Question | Example |
|---|---|
| Where does the data come from? | CSV files in a folder, a MySQL table, a file on Google Drive |
| Which rules apply? | quantity > 0, code is mandatory |
| Where do valid rows go? | `orders` table |
| Where do rejects go, and with what reason? | `orders_rejects.csv`, `reason` column |
| Can the Job be rerun without duplicates? | yes: insert or update on the key |
| Who is told when it fails? | mail to the owner |

## 2. Names

| Object | Rule | Example |
|---|---|---|
| Job | `AREA_ACTION_OBJECT` | `SAL_LOAD_ORDERS` |
| Main Job that calls others | `AREA_MAIN_PROCESS` | `SAL_MAIN_DAILY` |
| Component label | verb or content, 1-3 words | `read orders` |
| Flow | content of the data | `valid_orders`, not `row7` |
| Metadata connection | `TYPE_SYSTEM_ENVIRONMENT` | `MYSQL_SHOP_DEV` |
| Context variable | lowercase with underscores | `input_dir`, `db_host` |

Set the label in the component's **View** tab, **Label format** field.

## 3. Reference structure

```
tPrejob ──OnComponentOk──> connections (database, Google Drive, HDFS...)

input ──> transform ──> filter ──> output ──OnComponentOk──> commit
                              └──> rejects

tPostjob ──OnComponentOk──> close connections
```

- **Connections under `tPrejob`**, opened once. Other components reuse them with **Use an existing connection**.
- **Closing under `tPostjob`**, which runs even if the main flow fails.
- **Commit only after a successful write**; rollback on the error branch. `tMysqlCommit` normally closes the connection too: clear **Close Connection** if it is still needed.
- **One subjob, one task.** Link subjobs with `OnSubjobOk`: without triggers the order is not guaranteed.
- **Beyond 15-20 components**, split into several Jobs called with `tRunJob`.

## 4. Choosing components

| Need | Component | Watch out for |
|---|---|---|
| Joins, calculations, several outputs | `tMap` | lookups are held in memory: for large tables filter in the query or use **Store temp data** |
| Simple filter | `tFilterRow` | connect the Reject output too |
| Remove duplicates | `tUniqRow` | choose the keys, not every column |
| Check types, lengths and nulls | `tSchemaComplianceCheck` | place it right after the input |
| Totals and grouping | `tAggregateRow` | if the data comes from a database, the query is often better |
| Sorting | `tSortRow` | with a lot of data enable **Sort on disk** |
| Copy the same flow | `tReplicate` | |
| Merge flows with the same schema | `tUnite` | |
| Google Drive files | `tGoogleDriveConnection`, `Get`, `Put` | a single connection component |
| Big Data | `tHDFS*`, `tHive*`, `tHBase*`, `tSqoop*`, `tKafka*` | cluster distribution and version belong in the **Hadoop Cluster** Metadata |
| Errors | `tLogCatcher`, `tWarn`, `tDie` | record Job, component and message |

Talend Open Studio for Big Data builds **Standard** Jobs. Spark and MapReduce Jobs, Joblets and Git integration belong to the subscription editions.

## 5. Configuration

- Hosts, users, passwords and paths go in the **context**; passwords use the **Password** type.
- One context group per system, with `DEV`, `TEST` and `PROD` environments.
- Schemas live in the Repository Metadata, not retyped in each component.
- Encoding, separator and header are always explicit for delimited files.
- For complex calculations use a tested Java routine instead of long `tMap` expressions. Example: `assets/JobValidation.java`.

## 6. Building the package to import

1. Ask for an **Export Items** ZIP with a minimal Job similar to the one wanted, made with the same Studio version.
2. Clone it: `python scripts/clone_job.py reference.zip --old REF_NAME --new NEW_NAME --out new.zip [--version 0.1]`.
3. Edit components and schemas in the extracted content, copying the structure found in the reference.
4. Check it: `python scripts/check_package.py new.zip reference.zip`.
5. Apply the [layout](layout.md), then import into an empty project.

A routine is a pair of files in `code/routines/`: the `.item` holds Java code, the `.properties` is XML.

## 7. Final test in the Studio

- [ ] The import reports no errors and the Designer opens the Job
- [ ] The Job compiles without manual fixes
- [ ] The output matches the expected one (sample and edge cases in `assets/` and `examples/`)
- [ ] Rows read = valid rows + rejected rows
- [ ] A second run creates no duplicates
- [ ] With a missing input the Job fails clearly and closes its connections
- [ ] The Job can be edited, saved and reopened

If manual work was needed, record it in the Job document.
