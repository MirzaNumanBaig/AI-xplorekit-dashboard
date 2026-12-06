"""End-to-end smoke test of writer/write_posts.py main() with a stub Claude CLI (no network, no tokens)."""
import json, os, stat, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "writer"))
import write_posts as W  # noqa: E402

BODY = ("TITLE: Acme releases open source model for coders\nDESCRIPTION: Acme released an open source model for coders; here is what it means for developers and why it matters this week.\n"
        "SEO_TITLE: Acme open source model for coders\nFOCUS_KEYWORD: open source model\nTAGS: acme, coding\nCATEGORY: Open Source\n---\n"
        "Acme released an open source model, TechCrunch reported. " + "It is aimed at coding work and was shared publicly. " * 12 +
        "\n\n## Key takeaways\n\n- One fact.\n\n## Open source model details\n\nMore text here.\n\n## Why it matters\n\nBecause.\n\n## What to watch\n\nNext.\n\n"
        "## Frequently asked questions\n\n**Is it free?**\nYes, per TechCrunch.\n")


class E2E(unittest.TestCase):
    def test_run_writes_post_with_seo_and_never_crashes(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); data = t / "data"; data.mkdir()
            item = dict(id="1", title="Acme releases open source coding model", url="https://techcrunch.com/a", summary="s", source="TechCrunch", source_id="tc",
                        group="news", lang="en", published="2026-12-06T10:00:00+00:00", topics=["models"])
            (data / "feed.json").write_text(json.dumps(dict(items=[item])))
            (data / "meta.json").write_text(json.dumps(dict(top=dict(_all=["1"]))))
            (data / "posts_index.json").write_text(json.dumps(dict(posts=[dict(file="2026-12-05-old.md", title="Acme coding model earlier", tags=["acme"], category="Open Source", status="live")])))
            stub = t / "claude"
            stub.write_text("#!/bin/sh\ncat >/dev/null\ncat <<'EOF'\n" + BODY + "EOF\n"); stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
            out = t / "posts"
            old = (W.DATA, dict(os.environ))
            W.DATA = data
            os.environ.update(CLAUDE_TOKEN_1="tok", CLAUDE_BIN=str(stub), OUT_DIR=str(out), SITE_URL="https://s.io", MAX_POSTS="1")
            try:
                rc = W.main()
            finally:
                W.DATA = old[0]; os.environ.clear(); os.environ.update(old[1])
            self.assertEqual(rc, 0)
            f = next(out.glob("*.md")); txt = f.read_text()
            self.assertIn("jsonld:", txt); self.assertIn('rel="nofollow', txt); self.assertIn("/p/2026-12-05-old", txt)
            self.assertTrue((data / "pipeline.json").exists())
            self.assertFalse(list(data.glob("*.tmp")))


if __name__ == "__main__":
    unittest.main()
