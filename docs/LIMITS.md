# Validation status and limits

| Item | Status |
|---|---|
| Structure of `.item` and `.properties` | Verified on Jobs saved with Talend Open Studio for Big Data 8.0.1 |
| Reading, review, layout and documentation | Tried on real 8.0.1 Jobs, as well as in the tests |
| The layout does not change the logic | Checked on every run: the script stops if any other data changes |
| **Importing, opening and compiling the generated files in the Studio** | **Not yet verified** |
| `clone_job.py` / `check_package.py` | Tried on real project ZIPs; import of the clone not yet verified |
| `JobValidation` logic (sample and edge cases) | Verified outside the Studio with Java 17 |

## Known limits

- The Studio computes the subjob frames: the SVG preview does not show them.
- The thumbnail (`.screenshot`) stays the old one until the Job is saved in the Studio.
- The review is static: it opens no connections and reads no data.
- The zone depends on the component name. `tMysqlRow` or `tJava` go to TRANSFORM even when they do something else.
- In Jobs with many branches a line may pass close to another component: check the preview.
- Talend Open Studio has received no updates since 31 January 2024. Other versions have not been tried.
