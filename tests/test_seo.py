import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "writer"))
import seo  # noqa: E402
import write_posts as W  # noqa: E402

SITE = "https://s.io"
# what https://<site>/legacy-urls.json looks like: file stem -> path, category slug -> path
LEGACY = dict(stories={"2026-01-01-a": "/research/openai-reasoning-model", "2026-02-02-sub": "/ai/models/sub-story-address"},
              categories={"research": "/research", "models": "/ai/models", "open-source": "/open-source"})


class SeoTests(unittest.TestCase):
    def test_slug_short_and_keyword_first(self):
        s = seo.keyword_slug("Why the New Open Source Model Is a Big Deal for Developers Everywhere Today", "open source model")
        self.assertTrue(s.startswith("open-source-model") and len(s) <= 60 and "the" not in s.split("-"))

    def test_slug_keeps_keyword_with_stopwords(self):
        self.assertTrue(seo.keyword_slug("What is new in the model", "what is new").startswith("what-is-new"))

    def test_unknown_links_stripped_known_kept(self):
        b = "See [ours](https://s.io/research/a) and [evil](https://evil.com/x)."
        self.assertEqual(seo.clean_links(b, {"https://s.io/research/a"}), "See [ours](https://s.io/research/a) and evil.")

    def test_source_link_nofollow_once(self):
        out = seo.link_sources("Reuters said so. Reuters again.", [dict(name="Reuters", url="https://r.com/1", lang="en")])
        self.assertEqual(out.count("<a "), 1)
        self.assertIn('rel="nofollow noopener noreferrer"', out)
        self.assertEqual(seo.link_sources(out, [dict(name="Reuters", url="https://r.com/1", lang="en")]), out)  # idempotent

    # --- story links: /<category>/<address>, the same rules as the website (lib/address.ts) -------------------------------
    def test_address_is_a_few_keywords_without_a_date(self):
        # same answers as deriveAddress() on the website: keyword first, filler words dropped, at most 5 words
        self.assertEqual(seo.derive_address("Nvidia export rules hurt chip sales", "", "nvidia export rules"), "nvidia-export-rules-hurt-chip")
        self.assertEqual(seo.derive_address("Why the New Open Source Model Is a Big Deal", "Open source model for developers", "open source model"), "open-source-model-developers")
        a = seo.derive_address("A very long headline about " + "extraordinarily " * 12)
        self.assertLessEqual(len(a), seo.ADDRESS_ADVISED)
        self.assertFalse(any(c.isdigit() for c in seo.derive_address("OpenAI ships model", "", "openai")))
        self.assertEqual(seo.derive_address("Café déjà vu's it"), "cafe-deja-vu")

    def test_address_is_unique_and_the_newer_story_gets_its_day(self):
        self.assertEqual(seo.unique_address("a-b", set(), "20261207"), "a-b")
        self.assertEqual(seo.unique_address("a-b", {"a-b"}, "20261207"), "a-b-20261207")
        self.assertEqual(seo.unique_address("a-b", {"a-b", "a-b-20261207"}, "20261207"), "a-b-20261207-2")

    def test_pinned_address_wins_and_a_bad_one_is_ignored(self):
        fm = dict(title="Some headline here", address="my-pinned-address", category="Research")
        self.assertEqual(seo.post_address(fm), "my-pinned-address")
        self.assertEqual(seo.post_address(dict(fm, address="Bad Address!")), "some-headline-here")

    def test_story_path_prefers_the_live_site_then_builds_it(self):
        fm = dict(title="OpenAI reasoning model", category="Research", address="openai-reasoning-model")
        self.assertEqual(seo.story_path(fm, "2026-01-01-a.md", LEGACY), "/research/openai-reasoning-model")
        self.assertEqual(seo.story_path(dict(fm, address="x-y"), "2026-03-03-new.md", LEGACY), "/research/x-y")  # not on the site yet
        self.assertEqual(seo.story_path(dict(fm, address="x-y")), "/research/x-y")  # site unreachable
        self.assertEqual(seo.story_path(dict(title="t", category="Models", category_slug="models", address="s")), "/models/s")
        self.assertEqual(seo.story_path(dict(title="t", category="Models", category_slug="models", address="s"), "f.md", LEGACY), "/ai/models/s")  # subcategory
        self.assertEqual(seo.story_path(dict(title="No category here")), "")
        self.assertEqual(seo.story_url(SITE + "/", fm, "2026-01-01-a.md", LEGACY), "https://s.io/research/openai-reasoning-model")

    def test_no_link_uses_the_old_p_address(self):
        fm = dict(title="OpenAI reasoning model", category="Research")
        for legacy in (None, LEGACY):
            self.assertNotIn("/p/", seo.story_url(SITE, fm, "2026-01-01-a.md", legacy))
        self.assertNotIn("/p/", W.post_url(SITE, dict(file="2026-01-01-a.md", **fm)))

    def test_related_only_live_and_overlapping(self):
        posts = [dict(file="2026-01-01-a.md", title="OpenAI reasoning model", tags=["openai"], category="Research", status="live"),
                 dict(file="2026-01-02-b.md", title="OpenAI reasoning draft", tags=["openai"], category="Research", status="draft")]
        r = seo.related_posts(posts, "OpenAI reasoning update", ["openai"], "Research", SITE, legacy=LEGACY)
        self.assertEqual([x["url"] for x in r], ["https://s.io/research/openai-reasoning-model"])
        # a live post the site does not serve yet (just approved, still building) has no known link: it is not offered
        posts.append(dict(file="2026-01-03-c.md", title="OpenAI reasoning builds", tags=["openai"], category="Research", status="live"))
        r = seo.related_posts(posts, "OpenAI reasoning update", ["openai"], "Research", SITE, legacy=LEGACY)
        self.assertEqual([x["url"] for x in r], ["https://s.io/research/openai-reasoning-model"])
        # without the live list (site unreachable) no link is offered: a guessed link would be written into the story for good
        self.assertEqual(seo.related_posts(posts, "OpenAI reasoning update", ["openai"], "Research", SITE), [])
        self.assertEqual(seo.related_posts(posts, "OpenAI reasoning update", ["openai"], "Research", SITE, legacy={}), [])

    def test_jsonld_has_article_breadcrumb_faq(self):
        body = "## Frequently asked questions\n\n**Q one?**\nAnswer one.\n"
        j = json.loads(seo.jsonld(dict(title="T", date="2026-01-01T00:00:00Z", category="Research"), body, SITE, "2026-01-01-t.md"))
        self.assertEqual([g["@type"] for g in j["@graph"]], ["NewsArticle", "BreadcrumbList", "FAQPage"])

    def test_jsonld_urls_are_the_real_ones(self):
        fm = dict(title="Reasoning model", category="Research", address="reasoning-model", date="2026-01-01T00:00:00Z")
        g = json.loads(seo.jsonld(fm, "", SITE, "2026-01-01-t.md", legacy=LEGACY))["@graph"]
        self.assertEqual(g[0]["mainEntityOfPage"]["@id"], "https://s.io/research/reasoning-model")
        crumbs = [c["item"] for c in g[1]["itemListElement"]]
        self.assertEqual(crumbs, ["https://s.io/", "https://s.io/research", "https://s.io/research/reasoning-model"])  # not /category/<x>, not /p/<x>

    def test_checklist_uses_the_new_link(self):
        txt = ("---\ntitle: \"OpenAI reasoning model\"\nseo_title: \"OpenAI reasoning model\"\nfocus_keyword: \"reasoning model\"\ncategory: \"Research\"\n"
               "address: \"reasoning-model-openai\"\nstatus: live\ndraft: false\n---\nSee [earlier](https://s.io/research/openai-reasoning-model).\n")
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "2026-12-07-reasoning-model.md"
            f.write_text(txt, encoding="utf-8")
            c = {x["k"]: x for x in W.seo_checks(f, SITE, LEGACY)["checks"]}
            self.assertEqual(c["slug"]["note"], "/research/reasoning-model-openai")
            self.assertTrue(c["slug"]["ok"])
            self.assertTrue(c["kw_slug"]["ok"])  # the keyword is in the address, whatever the file is called
            self.assertTrue(c["int_links"]["ok"])
            f.write_text(txt.replace("(https://s.io/research/openai-reasoning-model)", "(https://other.example/x)"), encoding="utf-8")
            c = {x["k"]: x for x in W.seo_checks(f, SITE, LEGACY)["checks"]}
            self.assertFalse(c["int_links"]["ok"])  # a link to another site is not an internal link

    def test_keyword_with_filler_words_still_counts_as_in_the_permalink(self):
        # the address drops filler words ("ai for coders" -> ai-coders-...); the publish gate must not hold such posts
        for kw, title in [("what is new", "What is new in the model"), ("ai for coders", "AI for coders gets a boost"),
                          ("the best open source models", "The best open source models of the year")]:
            txt = f'---\ntitle: "{title}"\nseo_title: "{title}"\nfocus_keyword: "{kw}"\ncategory: "Research"\nstatus: live\ndraft: false\n---\nbody\n'
            with tempfile.TemporaryDirectory() as t:
                f = Path(t) / "2026-12-07-x.md"
                f.write_text(txt, encoding="utf-8")
                c = {x["k"]: x for x in W.seo_checks(f, SITE, {})["checks"]}
                self.assertTrue(c["kw_slug"]["ok"], (kw, seo.post_address(W.read_post(f)["fm"])))
        # ... and a pinned address without the keyword still fails
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "2026-12-07-x.md"
            f.write_text(txt.replace('focus_keyword: "the best open source models"', 'focus_keyword: "the best open source models"\naddress: "unrelated-words"'), encoding="utf-8")
            self.assertFalse({x["k"]: x for x in W.seo_checks(f, SITE, {})["checks"]}["kw_slug"]["ok"])

    def test_taken_addresses_cover_the_site_and_the_files(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "2026-12-06-a.md").write_text('---\ntitle: "Alpha beta gamma"\naddress: "pinned-one"\n---\nx\n', encoding="utf-8")
            (Path(t) / "2026-12-06-b.md").write_text('---\ntitle: "Delta epsilon zeta"\n---\nx\n', encoding="utf-8")  # unpinned: derived
            used = W.taken_addresses(t, LEGACY)
            self.assertTrue({"pinned-one", "delta-epsilon-zeta", "openai-reasoning-model", "sub-story-address", "research"} <= used)


if __name__ == "__main__":
    unittest.main()
