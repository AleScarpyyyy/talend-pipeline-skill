"""Tests on a synthetic Job with the same structure as files saved by Studio 8.0.1."""
import os, subprocess, sys, tempfile, unittest, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "skills", "talend-pipeline", "scripts")
sys.path.insert(0, SC)
import document_job, layout_job, review_job
import talend_item as T


def node(kind, uid, x, y, extra=""):
    return (f'  <node componentName="{kind}" componentVersion="0.102" offsetLabelX="0" offsetLabelY="0" posX="{x}" posY="{y}">\r\n'
            f'    <elementParameter field="TEXT" name="UNIQUE_NAME" value="{uid}" show="false"/>\r\n{extra}  </node>\r\n')


def link(kind, label, a, b, style=0):
    return (f'  <connection connectorName="{kind}" label="{label}" lineStyle="{style}" metaname="{a}" offsetLabelX="0" '
            f'offsetLabelY="0" source="{a}" target="{b}">\r\n    <elementParameter field="TEXT" name="UNIQUE_NAME" '
            f'value="{label}" show="false"/>\r\n  </connection>\r\n')


HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\r\n<talendfile:ProcessType xmi:version="2.0" xmlns:xmi="http://www.omg.org/XMI" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:TalendMapper="http://www.talend.org/mapper" '
        'xmlns:talendfile="platform:/resource/org.talend.model/model/TalendFile.xsd" defaultContext="Default" jobType="Standard">\r\n'
        '  <context confirmationNeeded="false" name="Default">\r\n'
        '    <contextParameter name="db_password" type="id_String" value="T0pS3cret"/>\r\n  </context>\r\n')
PWD = '    <elementParameter field="PASSWORD" name="PASS" value="enc:abc123"/>\r\n'
MAP = ('    <nodeData xsi:type="TalendMapper:MapperData">\r\n      <inputTables name="orders"/>\r\n'
       '      <inputTables name="customers"><mapperTableEntries name="id" expression="orders.customer"/></inputTables>\r\n'
       '      <outputTables name="lines" expressionFilter="orders.qty &gt; 0" activateExpressionFilter="true">\r\n'
       '        <mapperTableEntries name="name" expression="StringHandling.UPCASE(customers.name.trim())"/>\r\n'
       '      </outputTables>\r\n    </nodeData>\r\n')
NOTE = '  <note opaque="true" posX="0" posY="0" sizeHeight="64" sizeWidth="160" text="my note &amp; more"/>\r\n'
JOB = (HEAD + node("tMysqlOutput", "tDBOutput_1", 10, 10) + node("tMap", "tMap_1", 10, 20, MAP)
       + node("tMysqlInput", "tDBInput_2", 500, 0) + node("tMysqlInput", "tDBInput_1", 500, 300)
       + node("tFilterRow", "tFilterRow_1", 0, 0) + node("tFileOutputDelimited", "tFileOutputDelimited_1", 0, 0)
       + node("tPrejob", "tPrejob_1", 900, 900) + node("tMysqlConnection", "tDBConnection_1", 0, 900, PWD)
       + node("tPostjob", "tPostjob_1", 0, 0) + node("tMysqlClose", "tDBClose_1", 0, 0)
       + node("tMysqlCommit", "tDBCommit_1", 0, 0) + node("tJava", "tJava_1", 5, 5) + node("tSleep", "tSleep_1", 5, 5)
       + link("FLOW", "orders", "tDBInput_1", "tMap_1") + link("FLOW", "customers", "tDBInput_2", "tMap_1", 8)
       + link("FLOW", "lines", "tMap_1", "tFilterRow_1") + link("FILTER", "valid", "tFilterRow_1", "tDBOutput_1")
       + link("REJECT", "rejects", "tFilterRow_1", "tFileOutputDelimited_1")
       + link("COMPONENT_OK", "OnComponentOk", "tPrejob_1", "tDBConnection_1", 3)
       + link("COMPONENT_OK", "OnComponentOk", "tPostjob_1", "tDBClose_1", 3)
       + link("COMPONENT_OK", "OnComponentOk", "tDBOutput_1", "tDBCommit_1", 3)
       + NOTE + '  <subjob>\r\n    <elementParameter field="TEXT" name="UNIQUE_NAME" value="tPrejob_1" show="false"/>\r\n  </subjob>\r\n'
       + '</talendfile:ProcessType>\r\n').encode("utf-8")


class Layout(unittest.TestCase):
    def setUp(self):
        self.new, self.job, self.pos, self.notes = layout_job.apply(JOB, "SAL_LOAD_ORDERS")

    def test_flow_goes_left_to_right_on_grid(self):
        for l in self.job.links:
            self.assertLess(self.pos[l.source][0], self.pos[l.target][0], l)
        self.assertTrue(all(v % 32 == 0 for p in self.pos.values() for v in p))

    def test_no_overlap(self):
        self.assertEqual(len(set(self.pos.values())), len(self.pos))
        boxes = [(x, y, x + 32, y + 32) for x, y in self.pos.values()] + [(x, y, x + w, y + h) for x, y, w, h, _ in self.notes]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (a, b))

    def test_main_row_lookup_reject_and_order(self):
        y = lambda i: self.pos[i][1]
        self.assertEqual(len({y(i) for i in ("tDBInput_1", "tMap_1", "tFilterRow_1", "tDBOutput_1", "tDBCommit_1")}), 1)
        self.assertGreater(y("tDBInput_2"), y("tDBInput_1"))
        self.assertGreater(y("tFileOutputDelimited_1"), y("tDBOutput_1"))
        self.assertLess(y("tPrejob_1"), y("tDBInput_1"))
        self.assertGreater(y("tPostjob_1"), y("tDBInput_2"))

    def test_every_component_is_under_its_zone(self):
        for n in self.job.nodes:
            x, y = self.pos[n.id]
            over = [t for nx, ny, w, h, t in self.notes if nx <= x < nx + w and ny < y]
            want = layout_job.title(layout_job.ISOLATED if n.id in ("tJava_1", "tSleep_1") else n.zone)
            self.assertIn(want, max(((ny, t) for nx, ny, w, h, t in self.notes
                                              if nx <= x < nx + w and ny < y), default=(0, ""))[1], over)

    def test_user_note_kept_and_rerun_is_stable(self):
        self.assertIn(b"my note &amp; more", self.new)
        again = layout_job.apply(self.new, "x")[0]
        self.assertEqual(again, self.new)

    def test_italian_notes_and_language_switch(self):
        it = layout_job.apply(JOB, "x", "it")[0]
        self.assertIn(b'text="ZONA CONNESSIONE&#xD;&#xA;MySQL"', it)
        self.assertEqual(layout_job.apply(it, "x")[0], self.new)

    def test_verify_blocks_logic_changes(self):
        with self.assertRaises(RuntimeError):
            layout_job.verify(JOB, self.new.replace(b"orders.qty &gt; 0", b"true"))


class Review(unittest.TestCase):
    def codes(self, data):
        return {(c, w) for _, c, w, _ in review_job.review(T.parse(data, "SAL_LOAD_ORDERS"))}

    def test_findings(self):
        c = self.codes(JOB)
        self.assertIn(("PASSWORD", "tDBConnection_1.PASS"), c)
        self.assertIn(("CONTEXT_SECRET", "db_password"), c)
        self.assertIn(("ISOLATED", "tJava_1"), c)
        self.assertIn("OVERLAP", {x for x, _ in c})
        self.assertNotIn("NOT_CLOSED", {x for x, _ in c})

    def test_layout_fixes_drawing(self):
        c = {x for x, _ in self.codes(layout_job.apply(JOB)[0])}
        self.assertFalse(c & {"OVERLAP", "BACKWARD_FLOW", "NO_ZONES"})


class Document(unittest.TestCase):
    def test_content_and_no_secrets(self):
        d = document_job.document(T.parse(JOB, "SAL_LOAD_ORDERS"))
        for s in ("StringHandling.UPCASE()", ".trim()", "orders.qty > 0", "left join", "FILTER ZONE", "tDBCommit_1"):
            self.assertIn(s, d)
        self.assertNotIn("T0pS3cret", d)
        self.assertNotIn("enc:abc123", d)


class CommandLine(unittest.TestCase):
    def test_zip_keeps_other_files(self):
        d = tempfile.mkdtemp()
        src, out = os.path.join(d, "a.zip"), os.path.join(d, "b.zip")
        with zipfile.ZipFile(src, "w") as z:
            z.writestr("PRJ/talend.project", "x")
            z.writestr("PRJ/process/VEN/SAL_LOAD_ORDERS_0.1.item", JOB)
        run = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True, encoding="utf-8")
        r = run(os.path.join(SC, "layout_job.py"), src, "--out", out, "--svg", os.path.join(d, "svg"))
        self.assertEqual(r.returncode, 0, r.stderr)
        with zipfile.ZipFile(src) as a, zipfile.ZipFile(out) as b:
            self.assertEqual(a.namelist(), b.namelist())
            self.assertEqual(b.read("PRJ/talend.project"), b"x")
            self.assertEqual(a.read(a.namelist()[1]), JOB)
        self.assertEqual(run(os.path.join(SC, "review_job.py"), out).returncode, 1)
        self.assertEqual(run(os.path.join(SC, "document_job.py"), out, "--out", os.path.join(d, "doc")).returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(d, "doc", "SAL_LOAD_ORDERS.md")))


if __name__ == "__main__":
    unittest.main()
