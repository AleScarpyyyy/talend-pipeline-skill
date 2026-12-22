import os, subprocess, sys, tempfile, unittest, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "skills", "talend-pipeline", "scripts")
NS = 'xmlns:xmi="http://www.omg.org/XMI"'
PROP = f'<?xml version="1.0" encoding="UTF-8"?>\n<Property {NS} xmi:id="_AAAAAAAAAAAAAAAAAAAAAA" id="_BBBBBBBBBBBBBBBBBBBBBB" label="REF_JOB" version="0.1"><item href="REF_JOB_0.1.item#/"/></Property>'
ITEM = f'<?xml version="1.0" encoding="UTF-8"?>\n<ProcessItem {NS} xmi:id="_CCCCCCCCCCCCCCCCCCCCCC"><property href="REF_JOB_0.1.properties#_AAAAAAAAAAAAAAAAAAAAAA"/></ProcessItem>'


def run(*a):
    return subprocess.run([sys.executable, *a], capture_output=True, text=True, cwd=ROOT)


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.ref = os.path.join(self.d, "ref.zip")
        with zipfile.ZipFile(self.ref, "w") as z:
            z.writestr("PRJ/process/REF_JOB_0.1.properties", PROP)
            z.writestr("PRJ/process/REF_JOB_0.1.item", ITEM)

    def test_clone_and_check(self):
        out = os.path.join(self.d, "new.zip")
        r = run(os.path.join(SC, "clone_job.py"), self.ref, "--old", "REF_JOB", "--new", "POC_X", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        z = zipfile.ZipFile(out)
        self.assertIn("PRJ/process/POC_X_0.1.item", z.namelist())
        txt = z.read("PRJ/process/POC_X_0.1.item").decode()
        self.assertNotIn("REF_JOB", txt)
        self.assertNotIn("_AAAAAAAAAAAAAAAAAAAAAA", txt)
        c = run(os.path.join(SC, "check_package.py"), out, self.ref)
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        self.assertNotIn("uguali al riferimento", c.stdout)

    def test_invalid_name_rejected(self):
        r = run(os.path.join(SC, "clone_job.py"), self.ref, "--old", "REF_JOB", "--new", "1 bad", "--out", os.path.join(self.d, "x.zip"))
        self.assertNotEqual(r.returncode, 0)

    def test_check_detects_unresolved_ref(self):
        bad = os.path.join(self.d, "bad.zip")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("PRJ/process/A_0.1.properties", PROP)
            z.writestr("PRJ/process/A_0.1.item", ITEM)
        self.assertNotEqual(run(os.path.join(SC, "check_package.py"), bad).returncode, 0)


if __name__ == "__main__":
    unittest.main()
