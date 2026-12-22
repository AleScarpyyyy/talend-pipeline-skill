"""Reads Talend Open Studio for Big Data Jobs (.item files) and assigns components to zones.

Shared by layout_job.py, review_job.py and document_job.py.
Structure verified on Jobs saved with Studio 8.0.1.
"""
import os, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import namedtuple

# Trigger links separate subjobs. Every other link carries data.
TRIGGERS = {"SUBJOB_OK", "SUBJOB_ERROR", "COMPONENT_OK", "COMPONENT_ERROR", "RUN_IF",
            "PARALLELIZE", "SYNCHRONIZE"}
REJECTS = {"REJECT", "DUPLICATE"}

ZONES = {
    "CONNECTION": "Job start and opening of connections",
    "INPUT": "Reading data from the sources",
    "TRANSFORM": "Mappings, joins, calculations and aggregations",
    "FILTER": "Filters, deduplication and quality checks",
    "OUTPUT": "Writing data to the targets",
    "CONTROL": "Logs, warnings, errors and orchestration",
    "CLOSING": "Commit, rollback, closing connections and Job end",
}
ZONE_ORDER = list(ZONES)

# The first rule matching the component name decides the zone.
RULES = [
    ("CLOSING", r"tPostjob$|t\w+(Commit|Rollback|Close)$"),
    ("CONNECTION", r"tPrejob$|t\w+Connection$|tContextLoad$|tLibraryLoad$|tSetEnv$|tSetKeystore$|tSetProxy$"),
    ("CONTROL", r"tLogRow$|tLogCatcher$|tStatCatcher$|tFlowMeter|tWarn$|tDie$|tAssert|tMsgBox$|tSendMail$"
                  r"|tRunJob$|tSleep$|tLoop$|tForeach$|tInfiniteLoop$|tParallelize$|tWaitFor|tSystem$|tSSH$|tChronometer"),
    ("FILTER", r"tFilterRow$|tFilterColumns$|tUniqRow$|tSchemaComplianceCheck$|tSampleRow$|tDataMasking|tMatch|tIntervalMatch$"),
    ("OUTPUT", r"t\w*Output\w*$|t\w+(Put|BulkExec|SCD|SCDELT|Delete|Copy|Rename|Truncate|BucketCreate|Touch|Archive"
               r"|CreateTable|CreateTopic|Load|SqoopExport)$|tSqoopExport$"),
    ("INPUT", r"t\w*Input\w*$|t\w+(Get|List|Exist|Properties|RowCount)$|tRowGenerator$|tFixedFlow|tSqoopImport|tREST|tHttpRequest$|tSOAP"),
]
DEFAULT_ZONE = "TRANSFORM"

FAMILIES = [
    ("GoogleDrive", "Google Drive"), ("BigQuery", "BigQuery"), ("tGS", "Google Cloud Storage"),
    ("Mysql", "MySQL"), ("PostgresPlus", "PostgreSQL"), ("Postgresql", "PostgreSQL"), ("Oracle", "Oracle"),
    ("MSSql", "SQL Server"), ("MongoDB", "MongoDB"), ("HDFS", "HDFS"), ("Hive", "Hive"), ("HBase", "HBase"),
    ("Sqoop", "Sqoop"), ("Kafka", "Kafka"), ("tS3", "Amazon S3"), ("Azure", "Azure"), ("Snowflake", "Snowflake"),
    ("Salesforce", "Salesforce"), ("SFTP", "SFTP"), ("FTP", "FTP"), ("JDBC", "JDBC"), ("Excel", "Excel"),
    ("JSON", "JSON"), ("XML", "XML"), ("Delimited", "CSV"), ("tFile", "File"), ("tDB", "Database"),
]
# Parameter or context variable names whose value must never be shown.
SECRET = re.compile(r"pass(word|phrase|wd)?$|pwd|secret|token|api_?key|access_?key|private_?key|credential", re.I)

Link = namedtuple("Link", "kind label source target")
Job = namedtuple("Job", "name nodes links notes contexts subjobs")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def zone_of(component):
    for zone, rx in RULES:
        if re.match(rx, component):
            return zone
    return DEFAULT_ZONE


def family_of(component):
    return next((label for key, label in FAMILIES if key in component), None)


class Node:
    def __init__(self, el):
        self.el = el
        self.type = el.get("componentName")
        self.x, self.y = int(el.get("posX", 0)), int(el.get("posY", 0))
        self.params, self.fields, self.tables, self.hidden = {}, {}, {}, set()
        for p in el:
            if local(p.tag) != "elementParameter":
                continue
            n = p.get("name")
            self.params[n] = p.get("value") or ""
            self.fields[n] = p.get("field")
            if p.get("show") == "false":
                self.hidden.add(n)
            if len(p):
                self.tables[n] = _rows(p)
        self.id = self.params.get("UNIQUE_NAME") or self.type
        self.zone = zone_of(self.type)
        self.active = self.params.get("ACTIVATE", "true") != "false"

    @property
    def label(self):
        v = self.params.get("LABEL", "").strip().strip('"')
        return "" if v in ("", "__UNIQUE_NAME__") else v

    def is_secret(self, name):
        return self.fields.get(name) == "PASSWORD" or bool(SECRET.search(name))

    def schema(self):
        for m in self.el:
            if local(m.tag) == "metadata" and m.get("connector") in ("FLOW", "MAIN", None):
                return [c for c in m if local(c.tag) == "column"]
        return []


def _rows(param):
    """Groups the elementValue entries of a table: a new row starts at the first elementRef."""
    rows, first = [], None
    for v in param:
        ref = v.get("elementRef")
        first = first or ref
        if ref == first or not rows:
            rows.append({})
        rows[-1][ref] = v.get("value") or ""
    return rows


def parse(data, name="job"):
    root = ET.fromstring(data)
    if local(root.tag) != "ProcessType":
        raise ValueError(f"{name}: not a Talend Job (root element {local(root.tag)})")
    by = lambda t: [c for c in root if local(c.tag) == t]
    links = [Link(c.get("connectorName"), c.get("label") or "", c.get("source"), c.get("target"))
             for c in by("connection")]
    return Job(name, [Node(n) for n in by("node")], links, by("note"), by("context"), by("subjob"))


IGNORED = re.compile(r"(^|/)(poms|temp|\.metadata|\.Java|\.settings|configuration)/")
JOB_FILE = re.compile(r"(^|/)process/(.*/)?[^/]+\.item$")


def load(path):
    """Returns [(path, bytes)] for the Jobs in an .item file, a folder or a ZIP."""
    if os.path.isdir(path):
        out = []
        for d, _, files in os.walk(path):
            for f in sorted(files):
                full = os.path.join(d, f)
                rel = os.path.relpath(full, path).replace(os.sep, "/")
                probe = os.path.abspath(full).replace(os.sep, "/")
                if JOB_FILE.search(probe) and not IGNORED.search(rel):
                    with open(full, "rb") as h:
                        out.append((rel, h.read()))
        return sorted(out)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return [(n, z.read(n)) for n in sorted(z.namelist()) if JOB_FILE.search(n) and not IGNORED.search(n)]
    with open(path, "rb") as h:
        return [(os.path.basename(path), h.read())]


def job_name(path):
    return re.sub(r"_\d+\.\d+$", "", os.path.basename(path)[:-5])


def subjobs(job):
    """Sets of components joined by data links, in file order."""
    parent = {n.id: n.id for n in job.nodes}

    def find(a):
        while parent[a] != a:
            a = parent[a]
        return a
    for l in job.links:
        if l.kind not in TRIGGERS and l.source in parent and l.target in parent:
            parent[find(l.target)] = find(l.source)
    groups = {}
    for n in job.nodes:
        groups.setdefault(find(n.id), []).append(n)
    return list(groups.values())


def utf8_console():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
