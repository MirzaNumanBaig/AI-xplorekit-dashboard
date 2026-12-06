import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "writer"))
import seo  # noqa: E402


class SeoTests(unittest.TestCase):
    def test_slug_short_and_keyword_first(self):
        s = seo.keyword_slug("Why the New Open Source Model Is a Big Deal for Developers Everywhere Today", "open source model")
        self.assertTrue(s.startswith("open-source-model") and len(s) <= 60 and "the" not in s.split("-"))

    def test_slug_keeps_keyword_with_stopwords(self):
        self.assertTrue(seo.keyword_slug("What is new in the model", "what is new").startswith("what-is-new"))

    def test_unknown_links_stripped_known_kept(self):
        b = "See [ours](https://s.io/p/a) and [evil](https://evil.com/x)."
        self.assertEqual(seo.clean_links(b, {"https://s.io/p/a"}), "See [ours](https://s.io/p/a) and evil.")

    def test_source_link_nofollow_once(self):
        out = seo.link_sources("Reuters said so. Reuters again.", [dict(name="Reuters", url="https://r.com/1", lang="en")])
        self.assertEqual(out.count("<a "), 1)
        self.assertIn('rel="nofollow noopener noreferrer"', out)
        self.assertEqual(seo.link_sources(out, [dict(name="Reuters", url="https://r.com/1", lang="en")]), out)  # idempotent

    def test_related_only_live_and_overlapping(self):
        posts = [dict(file="2026-01-01-a.md", title="OpenAI reasoning model", tags=["openai"], category="X", status="live"),
                 dict(file="2026-01-02-b.md", title="OpenAI reasoning draft", tags=["openai"], category="X", status="draft")]
        r = seo.related_posts(posts, "OpenAI reasoning update", ["openai"], "X", "https://s.io")
        self.assertEqual([x["url"] for x in r], ["https://s.io/p/2026-01-01-a"])

    def test_jsonld_has_article_breadcrumb_faq(self):
        import json
        body = "## Frequently asked questions\n\n**Q one?**\nAnswer one.\n"
        j = json.loads(seo.jsonld(dict(title="T", date="2026-01-01T00:00:00Z", category="Research"), body, "https://s.io", "2026-01-01-t.md"))
        self.assertEqual([g["@type"] for g in j["@graph"]], ["NewsArticle", "BreadcrumbList", "FAQPage"])


if __name__ == "__main__":
    unittest.main()
