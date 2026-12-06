# Briefs (writer input)

`briefs/<batch>/<topic>.json` - one file per article. `<batch>` sorts chronologically (e.g. `2026-12-06`). Output: `articles/<batch>-<topic>.md`.

```json
{
  "title": "working title",
  "focus_keyword": "main search phrase",
  "subject": "optional -> profiles/<subject>.md is added to the prompt",
  "wp_status": "draft",
  "angle": "what the article should emphasise",
  "stories": [
    {"headline": "what happened",
     "outlets": [{"name": "Reuters", "url": "https://www.reuters.com/..."}, {"name": "BBC News", "url": "https://www.bbc.co.uk/..."}]}
  ],
  "links": [{"title": "Related post", "url": "/related-post/"}]
}
```

- **Gate:** written only when one story was covered by >= `min_outlets` distinct outlets (config.json), or by an outlet listed in `single_source_ok`. Otherwise it waits; a later collection run that adds an outlet makes it qualify.
- Outlets are compared by domain (`www.reuters.com` = `reuters`), so use real URLs where you can.
- Writer output only ever has `status: pending` or `skipped`. Publishing is a separate system.
