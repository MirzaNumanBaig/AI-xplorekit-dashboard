import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "writer"))
import images as I  # noqa: E402


class Images(unittest.TestCase):
    def test_licences(self):
        for ok in ("CC BY-SA 4.0", "CC0", "Public domain", "CC BY 2.0"):
            self.assertTrue(I.licence_ok(ok), ok)
        for bad in ("CC BY-NC 4.0", "CC BY-ND 2.0", "Fair use", "", "All rights reserved"):
            self.assertFalse(I.licence_ok(bad), bad)

    def test_source_image_is_never_auto(self):
        html = b'<meta property="og:image" content="/a.png">'
        with mock.patch.object(I, "_get", return_value=(html, "text/html")):
            c = I.source_page_image("https://x.com/story", "X")
        self.assertFalse(c["auto"])
        self.assertEqual(c["url"], "https://x.com/a.png")

    def test_pick_skips_used_and_credits(self):
        c1 = dict(provider="Wikimedia Commons", title="T", url="u1", thumb="u1", author="A", license="CC BY 4.0", license_url="", page="p1", auto=True)
        c2 = dict(c1, url="u2", page="p2")
        src = dict(c1, provider="Source article", page="p3", auto=False)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(I, "candidates", return_value=[c1, c2, src]), \
                mock.patch.object(I, "download", return_value="s.jpg"):
            got, cands = I.pick_and_save(["q"], [], Path(d), "s", used={"p1"})
        self.assertEqual(got["page"], "p2")
        self.assertEqual(got["image"], "/img/posts/s.jpg")
        self.assertIn("CC BY 4.0", got["credit"])
        self.assertEqual(len(cands), 3)


if __name__ == "__main__":
    unittest.main()


class Crop(unittest.TestCase):
    def test_crop_ratio(self):
        import io
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("no Pillow")
        b = io.BytesIO(); Image.new("RGB", (2000, 2000), "red").save(b, "PNG")
        out = I.crop_to_frame(b.getvalue())
        w, h = Image.open(io.BytesIO(out)).size
        self.assertAlmostEqual(w / h, 1.7, delta=0.02)
