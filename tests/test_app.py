import os,tempfile,unittest
from pathlib import Path
import app
class LabTests(unittest.TestCase):
    def test_chapters(self):
        self.assertEqual(len(app.BANK),7)
        for c in app.BANK:
            self.assertEqual(len(c["questions"]),4)
            self.assertNotIn("questions",app.public_chapter(c))
            for q in app.public_questions(c["id"]):
                self.assertNotIn("answer",q)
                self.assertNotIn("explanation",q)
    def test_grading(self):
        for c in app.BANK:
            self.assertEqual(app.grade(c["id"],[q["answer"] for q in c["questions"]])["score"],100)
            self.assertEqual(app.grade(c["id"],[None]*4)["score"],0)
        for invalid in [[],[True]*4,[-1]*4,[100]*4]:
            with self.assertRaises(ValueError): app.grade("software",invalid)
    def test_database(self):
        old=app.DB
        with tempfile.TemporaryDirectory() as d:
            try:
                app.DB=Path(d)/"test.sqlite"
                app.init()
                with app.db() as c:
                    self.assertEqual(c.execute("SELECT COUNT(*) FROM attempts").fetchone()[0],0)
            finally: app.DB=old
