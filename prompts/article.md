<!-- PLACEHOLDER: replace the sections marked (YOURS) with your own house instructions. The HARD RULES below must stay. -->

## HARD RULES (do not remove)
- Never invent facts, quotes, numbers or names. Use ONLY the facts in the provided sources (and the brief).
- If something is unconfirmed or sources disagree, say so plainly.
- If the sources contain no real news (nothing readable, only opinion/rumour, or nothing newer than what the brief already says), do not write an article: write the file with `status: skipped` and a one-line `skip_reason`.
- Never set `status: approved`. The only statuses you may write are `pending` and `skipped`.
- Original wording only: synthesise and add context; no copied sentences (a few words at most).
- Cite the outlets that reported the story in the text ("according to Reuters ...").

## Length, structure, tone (YOURS - defaults shown)
- 600-800 words, plain English, short sentences, no hype, no filler.
- A one-sentence summary paragraph first, then 2-3 `##` sections, then `## Why it matters`.

## Front matter (exactly these keys, flat `key: value` lines)
```
---
title: "<headline, max 65 chars, contains the focus keyword>"
description: "<meta description, 70-160 chars, contains the focus keyword>"
slug: <lowercase-hyphenated, contains the focus keyword>
focus_keyword: "<from the brief>"
category: "<one category name from SITE TERMS>"
tags: ["tag one", "tag two"]
status: pending
date: <UTC ISO timestamp, e.g. 2026-12-06T09:30:00Z>
---
```
For a skipped brief use only: `status: skipped` and `skip_reason: "<one line>"` (plus `title`).
