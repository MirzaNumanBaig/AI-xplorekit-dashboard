import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "writer"))
import write_posts as w  # noqa: E402

TWO = [{"name": "A"}, {"name": "B"}]


class AutoCheck(unittest.TestCase):
    def test_clean_post_has_no_flags(self):
        self.assertEqual(w.risk_flags("Plain facts.", TWO, {"image": "x"}, "Enterprise", ""), [])

    def test_flags(self):
        f = w.risk_flags("X reportedly did it, and was allegedly paid.", [{"name": "A"}], None, "", "Robots")
        self.assertEqual(f, ["single source", "no image", "secondhand or unconfirmed claims", "new category needs approval"])

    def test_meta_filter_no_false_positives(self):
        for ok in ("World War I ended.", "Part I of the series", "The report has been updated.", "the i key"):
            self.assertEqual(w.meta_leaks(ok), [], ok)
        for bad in ("I have the text", "Based on the excerpt", "I think so", "my sources say"):
            self.assertTrue(w.meta_leaks(bad), bad)

    def test_alt_text(self):
        a = w.make_alt("Vulnerable Keyboard at RSA (6799052200).jpg", "Story")
        self.assertEqual(a, "Vulnerable Keyboard at RSA - illustration for: Story")

    def test_primary_source_single_is_ok(self):
        self.assertEqual(w.risk_flags("Plain facts.", [{"name": "OpenAI", "group": "lab"}], {"image": "x"}, "Enterprise", ""), [])
        self.assertIn("single source", w.risk_flags("Plain facts.", [{"name": "Blog", "group": "news"}], {"image": "x"}, "Enterprise", ""))


if __name__ == "__main__":
    unittest.main()
