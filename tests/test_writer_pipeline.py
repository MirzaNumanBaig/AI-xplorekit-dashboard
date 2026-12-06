import datetime as dt, json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "agents"))
import argparse  # noqa: E402
import article_done, build_writer_prompt, check_article, fetch_sources, outlets, pending_briefs, record_usage, stamp_article  # noqa: E402
from common import load_config, parse_front_matter, set_fields  # noqa: E402

NOW = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.timezone.utc)


def story(*outs):
    return {"headline": "h", "outlets": [{"name": n, "url": u} for n, u in outs]}


R = ("Reuters", "https://www.reuters.com/a")
B = ("BBC News", "https://www.bbc.co.uk/b")
V = ("The Verge", "https://www.theverge.com/c")


class Gate(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(outlets.outlet_key({"name": "x", "url": "https://www.bbc.co.uk/n"}), "bbc")
        self.assertEqual(outlets.outlet_key("BBC News"), "bbc")
        self.assertEqual(outlets.outlet_key("reuters.com"), "reuters")
        self.assertEqual(outlets.outlet_key({"name": "Reuters"}), "reuters")

    def test_two_outlets_pass_one_fails(self):
        self.assertTrue(outlets.qualifies({"stories": [story(R, B)]}, 2, []))
        self.assertFalse(outlets.qualifies({"stories": [story(R)]}, 2, []))

    def test_same_outlet_twice_is_one(self):
        self.assertFalse(outlets.qualifies({"stories": [story(R, ("Reuters", "https://reuters.com/z"))]}, 2, []))

    def test_outlets_must_cover_the_same_story(self):
        self.assertFalse(outlets.qualifies({"stories": [story(R), story(B)]}, 2, []))

    def test_allow_list(self):
        self.assertTrue(outlets.qualifies({"stories": [story(R)]}, 2, ["Reuters"]))
        self.assertFalse(outlets.qualifies({"stories": [story(V)]}, 2, ["Reuters"]))


def mk(tmp, batch, topic, stories):
    d = Path(tmp) / "briefs" / batch
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{topic}.json").write_text(json.dumps({"focus_keyword": topic, "stories": stories}))


def art(tmp, batch, topic, **fm):
    d = Path(tmp) / "articles"
    d.mkdir(exist_ok=True)
    p = d / f"{batch}-{topic}.md"
    p.write_text(set_fields("body\n", fm))
    return p


class Queue(unittest.TestCase):
    def q(self, tmp, **cfg):
        c = load_config("/nonexistent")
        for k, v in cfg.items():
            c[k] = {**c[k], **v} if isinstance(v, dict) else v
        return pending_briefs.build_queue(c, Path(tmp) / "briefs", Path(tmp) / "articles", now=NOW)

    def test_latest_batches_only_and_done_and_gate(self):
        with tempfile.TemporaryDirectory() as t:
            for b in ("2026-12-01", "2026-12-05", "2026-12-06"):
                mk(t, b, "ok", [story(R, B)])
            mk(t, "2026-12-06", "thin", [story(R)])
            art(t, "2026-12-06", "ok", status="skipped")          # any status counts as done
            got = {(i["batch"], i["topic"]) for i in self.q(t)}
            self.assertEqual(got, {("2026-12-05", "ok")})          # 12-01 too old, 12-06 done, thin gated
            self.assertEqual(self.q(t)[0]["article"], "articles/2026-12-05-ok.md")

    def test_thin_brief_qualifies_after_refresh(self):
        with tempfile.TemporaryDirectory() as t:
            mk(t, "2026-12-06", "x", [story(R)])
            self.assertEqual(self.q(t), [])
            mk(t, "2026-12-06", "x", [story(R, V)])
            self.assertEqual(len(self.q(t)), 1)

    def test_cap_and_batches_back(self):
        with tempfile.TemporaryDirectory() as t:
            for i in range(5):
                mk(t, "2026-12-06", f"t{i}", [story(R, B)])
            self.assertEqual(len(self.q(t, max_articles_per_run=3)), 3)
            mk(t, "2026-12-04", "old", [story(R, B)])
            self.assertNotIn("old", {i["topic"] for i in self.q(t, article_batches_back=1)})

    def test_item_fields(self):
        with tempfile.TemporaryDirectory() as t:
            mk(t, "2026-12-06", "x", [story(R, B)])
            it = self.q(t)[0]
            for k in ("brief", "article", "batch", "topic", "sources", "links", "wp_status", "update"):
                self.assertIn(k, it)
            self.assertEqual(it["update"], "")


class Updates(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        mk(self.t.name, "2026-12-06", "x", [story(R, B, V, ("AP", "https://apnews.com/q"))])
        self.live = dict(status="sent", outlets_n=2, updates=0, date="2026-12-06T06:00:00Z")

    def tearDown(self):
        self.t.cleanup()

    def q(self, **upd):
        c = load_config("/nonexistent")
        c["updates"].update(enabled=True, **upd)
        return pending_briefs.build_queue(c, Path(self.t.name) / "briefs", Path(self.t.name) / "articles", now=NOW)

    def test_queued_when_two_new_outlets(self):
        art(self.t.name, "2026-12-06", "x", **self.live)
        got = self.q()
        self.assertEqual([i["update"] for i in got], ["1"])

    def test_disabled_by_default(self):
        art(self.t.name, "2026-12-06", "x", **self.live)
        self.assertEqual(pending_briefs.build_queue(load_config("/nonexistent"), Path(self.t.name) / "briefs", Path(self.t.name) / "articles", now=NOW), [])

    def test_not_enough_new_outlets_too_old_or_already_updated_or_not_sent(self):
        for fm in (dict(self.live, outlets_n=3), dict(self.live, date="2026-12-04T06:00:00Z"), dict(self.live, updates=1), dict(self.live, status="pending")):
            art(self.t.name, "2026-12-06", "x", **fm)
            self.assertEqual(self.q(), [], fm)

    def test_per_run_cap(self):
        for i in range(3):
            mk(self.t.name, "2026-12-06", f"y{i}", [story(R, B, V, ("AP", "https://apnews.com/q"))])
            art(self.t.name, "2026-12-06", f"y{i}", **self.live)
        art(self.t.name, "2026-12-06", "x", **self.live)
        self.assertEqual(len(self.q(max_per_run=2)), 2)


class Stamp(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.brief = self.d / "b.json"
        self.brief.write_text(json.dumps({"stories": [story(R, B), story(V)]}))

    def tearDown(self):
        self.t.cleanup()

    def test_stamps_outlets_n_and_date(self):
        a = self.d / "a.md"
        a.write_text('---\ntitle: "T: x"\nstatus: pending\n---\nbody\n')
        stamp_article.stamp(a, self.brief, now=NOW)
        fm = parse_front_matter(a.read_text())
        self.assertEqual((fm["outlets_n"], fm["title"], fm["date"]), (3, "T: x", "2026-12-06T12:00:00Z"))
        self.assertTrue(a.read_text().endswith("body\n"))

    def test_missing_article_does_not_fail(self):
        self.assertEqual(stamp_article.stamp(self.d / "none.md", self.brief), "no article")

    PREV = '---\ntitle: Old\nslug: old-slug\nfocus_keyword: kw\nstatus: sent\nid: 42\nlink: "https://s/old"\nimage: 7\nupdates: 0\ndate: 2026-12-06T06:00:00Z\n---\nold body\n'

    def test_update_restores_platform_fields(self):
        prev, a = self.d / "prev.md", self.d / "a.md"
        prev.write_text(self.PREV)
        a.write_text("---\ntitle: New\nslug: changed\nfocus_keyword: other\nstatus: pending\n---\nnew body\n")
        stamp_article.stamp(a, self.brief, previous=prev, now=NOW)
        fm = parse_front_matter(a.read_text())
        self.assertEqual((fm["id"], fm["link"], fm["image"], fm["slug"], fm["focus_keyword"]), (42, "https://s/old", 7, "old-slug", "kw"))
        self.assertEqual((fm["status"], fm["update_pending"], fm["updates"], fm["outlets_n"], fm["title"]), ("sent", 1, 1, 3, "New"))
        self.assertIn("new body", a.read_text())

    def test_update_skipped_or_empty_restores_previous(self):
        prev, a = self.d / "prev.md", self.d / "a.md"
        prev.write_text(self.PREV)
        for new in ("---\nstatus: skipped\nskip_reason: nothing new\n---\n", ""):
            a.write_text(new)
            stamp_article.stamp(a, self.brief, previous=prev)
            self.assertEqual(a.read_text(), self.PREV)
        a.unlink()
        stamp_article.stamp(a, self.brief, previous=prev)
        self.assertEqual(a.read_text(), self.PREV)


class Misc(unittest.TestCase):
    def test_extract_readable_and_walls(self):
        para = "<p>" + "Real reporting sentence about the story. " * 3 + "</p>"
        ok = f"<html><head><meta property='og:title' content='Hi'></head><body><nav>menu</nav><article>{para * 6}</article></body></html>"
        title, text = fetch_sources.extract(ok, "https://x.com/news/a")
        self.assertEqual(title, "Hi")
        self.assertIsNone(fetch_sources.extract(ok, "https://x.com/video/a")[0])
        self.assertIsNone(fetch_sources.extract("<p>We use cookies. Accept all cookies.</p>", "https://x.com/a")[0])
        self.assertIsNone(fetch_sources.extract("<meta property='og:type' content='video.other'>" + ok, "https://x.com/a")[0])

    def test_sources_header(self):
        para = "<p>" + "Real reporting sentence about the story. " * 3 + "</p>"
        page = f"<article>{para * 6}</article>"
        brief = {"stories": [story(R, B, V)]}
        text, n = fetch_sources.run(brief, getter=lambda u: (page, ""), delay=0)
        self.assertEqual(n, 2)                      # stops after 2 readable
        self.assertTrue(text.startswith("Readable sources: 2 of 3"))
        text, n = fetch_sources.run(brief, getter=lambda u: (None, "boom"), delay=0)
        self.assertEqual(n, 0)
        self.assertIn("status: skipped", text)

    def test_prompt_cap_keeps_checklist(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "prompts").mkdir()
            (t / "prompts" / "article.md").write_text("HOUSE")
            (t / ".claude" / "skills" / "s").mkdir(parents=True)
            (t / ".claude" / "skills" / "s" / "SKILL.md").write_text("---\nname: s\n---\nSKILLBODY")
            (t / "b.json").write_text(json.dumps({"focus_keyword": "kw", "stories": []}))
            (t / "s.md").write_text("Readable sources: 2 of 2\n" + "é" * 300_000)
            a = argparse.Namespace(brief=str(t / "b.json"), sources=str(t / "s.md"), article="articles/x.md", web=False, update=False, previous="p", links=None)
            out = build_writer_prompt.build(a, load_config("/nonexistent"), root=t)
            self.assertLessEqual(len(out.encode()), 120_000)
            self.assertTrue(out.rstrip().endswith("Then stop."))
            self.assertIn("FINAL CHECKLIST", out)
            self.assertIn("SKILLBODY", out)
            self.assertNotIn("name: s", out)
            a.web = True
            self.assertIn("at most 3 calls", build_writer_prompt.build(a, load_config("/nonexistent"), root=t))

    def test_usage_and_done_and_check(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            ex = t / "e.json"
            ex.write_text(json.dumps([{"type": "assistant"}, {"type": "result", "num_turns": 2, "duration_ms": 20000, "total_cost_usd": 0.12,
                                                              "usage": {"input_tokens": 5, "output_tokens": 2700, "cache_read_input_tokens": 49000}}]))
            row = record_usage.record("articles/x.md", "writer-1", ex, t / "u.json")
            self.assertEqual((row["turns"], row["seconds"], row["output_tokens"]), (2, 20.0, 2700))
            record_usage.record("articles/y.md", "none", "", t / "u.json")
            self.assertEqual(len(json.loads((t / "u.json").read_text())["entries"]), 2)
            a = t / "a.md"
            self.assertFalse(article_done.is_done(a))
            a.write_text("---\nstatus: rewrite\n---\nx")
            self.assertFalse(article_done.is_done(a))
            a.write_text("---\nstatus: pending\n---\nx")
            self.assertTrue(article_done.is_done(a))
            self.assertFalse(article_done.is_done(a, True, a))
            self.assertTrue(any("word count" in w for w in check_article.check(a)))


if __name__ == "__main__":
    unittest.main()
