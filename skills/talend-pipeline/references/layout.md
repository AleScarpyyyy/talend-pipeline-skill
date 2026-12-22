# Tidy drawing and zones

## The zones

Above each group of components there is a note with the zone name and the systems used, for example `CONNECTION ZONE` and below it `MySQL, Google Drive`.

| Zone | Contains | Typical components |
|---|---|---|
| CONNECTION | Job start and opening connections | `tPrejob`, `tMysqlConnection`, `tGoogleDriveConnection`, `tHDFSConnection`, `tContextLoad` |
| INPUT | reading | `tFileInput*`, `tMysqlInput`, `tGoogleDriveGet`, `tHDFSInput`, `tRowGenerator` |
| TRANSFORM | mappings, joins, calculations | `tMap`, `tJoin`, `tAggregateRow`, `tSortRow`, `tConvertType`, `tJavaRow` |
| FILTER | filters and quality | `tFilterRow`, `tUniqRow`, `tSchemaComplianceCheck` |
| OUTPUT | writing | `tFileOutput*`, `tMysqlOutput`, `tGoogleDrivePut`, `tHDFSOutput` |
| CONTROL | logs, errors, orchestration | `tLogRow`, `tLogCatcher`, `tWarn`, `tDie`, `tRunJob`, `tSendMail` |
| CLOSING | Job end | `tPostjob`, commit, rollback, close |
| ISOLATED COMPONENTS | without links | to connect or remove |

A zone appears where it is needed: if a sort follows the filter, the TRANSFORM zone appears twice. The order of the flow matters more than the order of the zones.

## Drawing rules

1. The flow runs **left to right**, never backwards.
2. One **horizontal band per subjob**: `tPrejob` at the top, flows in the middle, `tPostjob` at the bottom.
3. The **main flow is on the first row** of the band. Lookups, rejects and branches go below.
4. A column holds components of **one zone only**.
5. Everything sits on the 32-pixel grid: 192 between columns, 128 between rows.
6. Zone notes sit **above** the components, never over them.

## With the script

```sh
python scripts/layout_job.py export.zip --out tidy.zip --svg previews
python scripts/layout_job.py export.zip --out tidy.zip --job SAL_LOAD_ORDERS --lang it
```

1. Open the SVG previews in a browser and check the arrangement.
2. Import `tidy.zip` into the Studio, **into an empty project first**.
3. Open the Job, save it, run it.

The script changes only coordinates and notes. Before saving it compares the Job with the original and stops if it finds any other difference. Handwritten notes are kept and moved below the drawing, ready to be repositioned. Running it again only regenerates the zone notes, in either language.

`--lang it` writes the zone notes in Italian (`ZONA CONNESSIONE`). The default is English.

Colours appear in the preview, not in the Studio, where notes start with the default colour.

To change the zone of a component, edit `RULES` in `scripts/talend_item.py`. For spacing, edit the constants at the top of `scripts/layout_job.py`.

## By hand in the Studio

1. Palette, **Misc > Note**: one note per zone, above the components.
2. Select the note and choose its colour in its properties: blue connection, green input, yellow transform, orange filter, purple output, grey control, red closing.
3. Give the subjob a title: click its frame, **Component** tab, **Show subjob title**.
4. Turn on the grid and snapping by right-clicking the canvas.

## Final check

- [ ] You can tell what the Job does without opening the components
- [ ] No line crosses a component
- [ ] Every connection is in the CONNECTION zone
- [ ] Rejects have a visible output
- [ ] No isolated components are left
