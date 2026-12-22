# talend-pipeline-skill

Guides and scripts to create, clean up, tidy and document pipelines for **Talend Open Studio for Big Data 8.0.1**.

![Job arranged in zones](docs/layout-example.svg)

## What it does

| Feature | Result | Guide |
|---|---|---|
| **Creation** | Jobs with consistent structure, names and error handling, starting from a reference export | [creation.md](skills/talend-pipeline/references/creation.md) |
| **Review and clean-up** | Report on Jobs, folders and connections, with a fix for each problem | [review.md](skills/talend-pipeline/references/review.md) |
| **Layout** | Components aligned and split into labelled zones: connection, input, transform, filter, output, control, closing | [layout.md](skills/talend-pipeline/references/layout.md) |
| **Documentation** | Document with diagram, components, schemas, `tMap` rules and functions used | [documentation.md](skills/talend-pipeline/references/documentation.md) |

## Requirements

- Talend Open Studio for Big Data 8.0.1
- Python 3.8 or later, no extra libraries
- Java 8 or later, only for the tests of the sample routine

## Installation

```sh
git clone https://github.com/AleScarpyyyy/talend-pipeline-skill.git
cd talend-pipeline-skill
```

The scripts work straight from the command line. To use it as a skill, copy `skills/talend-pipeline` into your tool's skills folder: the entry point is `SKILL.md`.

## Quick start

1. In the Studio: right-click the Job, **Export Items**, ZIP archive.
2. From the repository folder:

   ```sh
   cd skills/talend-pipeline
   python scripts/review_job.py   export.zip --out review.md
   python scripts/layout_job.py   export.zip --out tidy.zip --svg previews
   python scripts/document_job.py export.zip --out documents
   ```

3. Read `review.md` and open the SVG previews in a browser.
4. Import `tidy.zip` into an **empty project**, open the Job and run it. Only then import it into the real project.

The scripts never modify the source file. Zone notes are in English; add `--lang it` to `layout_job.py` for Italian.

### Create a Job from a reference

```sh
python scripts/clone_job.py reference.zip --old REF_NAME --new NEW_NAME --out new.zip
python scripts/check_package.py new.zip reference.zip
```

## Contents

```
skills/talend-pipeline/
  SKILL.md                   entry point and general rules
  references/                the four guides
  scripts/
    review_job.py            review
    layout_job.py            arrangement and zones
    document_job.py          documentation
    clone_job.py             copy of a Job with new identifiers
    check_package.py         check of the package to import
    talend_item.py           .item file reader shared by the scripts
  assets/                    sample Java routine and CSV files
examples/                    test CSV files with expected results
tests/                       Python and Java tests
docs/LIMITS.md               what is verified and what is not
```

## Status

Reading, review, layout and documentation have been tried on real 8.0.1 Jobs. Importing the generated files into the Studio has not been verified yet: see [docs/LIMITS.md](docs/LIMITS.md).

## Tests

```sh
python -m unittest discover tests
sh tests/java/run_java_tests.sh
```

## Security

- Do not publish real exports: they may contain credentials and metadata. `.gitignore` excludes `*.zip` files.
- Reports and documents hide passwords, but read them again before sharing.

## License

MIT, see [LICENSE](LICENSE). Talend is a trademark of its respective owners; this project is not affiliated with it.
