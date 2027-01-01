# Editing the site

You need Python 3.12 or later, and Node 20 or later for the tests.

## Edit a guide

1. Change the text between `<!--prose-->` and `<!--/prose-->` in the page's file.
2. If the change is substantial, set `updated` for that guide in `_data/site.json`.
3. Build and check the site.

```sh
python scripts/build.py
python scripts/audit.py
npm test
```

The build adds the header, footer, table of contents, schema, sitemap, RSS feed and `llms.txt`, so don't edit those by hand. It also writes a preview to `_site/`:

```sh
python -m http.server 8765 --directory _site
```

## Add a guide

1. Create the file in the right `_guides/` folder. Copy an existing guide as a pattern. It needs a title, description and canonical link between the `head` markers, an `h1`, the intro between the `lede` markers and the body between the `prose` markers.
2. Add an entry to `_data/site.json`, including three `related` slugs, a short `thumb` label and an `art` icon name from `scripts/thumbs.py`. The build draws the card illustration from these.
3. Link to it from the text of at least two other guides.
4. Run `pwsh scripts/og_images.ps1` to create its share image, then build.

## Add a news story

Follow the same steps with the file in `_guides/news/`, `"category": "news"` and `"news": true`. Cover one event per page, put new entries at the top of `guides` in `_data/site.json`, and list the sources with the date they were checked. The newest stories lead the home page, news page and RSS feed.

## What the audit checks

Titles, descriptions, canonicals, headings, image attributes, share images, structured data, FAQ text, broken links and anchors, orphan pages and the sitemap. It exits with an error if anything fails.

## Do not commit

Search Console and analytics exports. `.gitignore` blocks spreadsheets and CSV files.
