# Athena production HTTP queries

The live specs are the source for exposed paths, fields, and relationships.

- [Introduction](https://athena.datalabbet.se/docs/specs/introduction)
- [Data API](https://athena.datalabbet.se/docs/specs/data)
- [Search API](https://athena.datalabbet.se/docs/specs/search)
- [Storage API](https://athena.datalabbet.se/docs/specs/storage)
- [PostgREST filtering and projection](https://docs.postgrest.org/en/v12/references/api/tables_views.html)

## Data API

Use `GET https://athena.datalabbet.se/opendata/rest/v1/<resource>`. Check the
live schema before using an unfamiliar field or relationship.

- `document` holds each publication's UUID (`id`), title, type, publication date
  (`issued`), and source page (`context_url`). Organisations and their roles link
  through `document_organisation`. Series numbers and registry references use
  `document_identifier`, qualified by `identifier_scheme`.
- `document_content` holds one content UUID (`id`) per volume, attachment, or
  representation. Use `document_id`, `sequence`, `is_primary`, `title`, and
  `part` to identify the relevant volume. `file_url` points to the original
  source download when available. Extracted `text`, `markdown`, and `json` can
  be large.
- `chunk` holds bounded passages in `chunk_text` with `document_id`,
  `content_id`, `page_start`, and `page_end`. Its own `id` is the chunk UUID.

Project columns with `select`. Use `eq`, `gte`/`lte`, and `ilike` for exact,
range, and case-insensitive pattern filters. Combine filters, keep initial
queries small, and add an explicit order with a unique tie-breaker when paging.
Use `--data-urlencode` to encode values with spaces or non-ASCII characters.

Find recent SOU publications by issue date:

```sh
curl -fsS --get 'https://athena.datalabbet.se/opendata/rest/v1/document' \
  --data-urlencode 'select=id,title,issued,document_type,context_url' \
  --data-urlencode 'document_type=eq.sou' \
  --data-urlencode 'issued=gte.2024-01-01' \
  --data-urlencode 'order=issued.desc.nullslast,id.asc' \
  --data-urlencode 'limit=5'
```

Check which volumes of a known publication contain a phrase. Substitute the
publication UUID for `DOCUMENT_UUID`. The server evaluates the text predicate
while the response contains only the requested metadata:

```sh
curl -fsS --get 'https://athena.datalabbet.se/opendata/rest/v1/document_content' \
  --data-urlencode 'document_id=eq.DOCUMENT_UUID' \
  --data-urlencode 'text=ilike.*ekonomisk styrning*' \
  --data-urlencode 'select=id,document_id,sequence,title,part' \
  --data-urlencode 'order=sequence.asc.nullslast,id.asc' \
  --data-urlencode 'limit=5'
```

For open-ended discovery across the corpus, start with ranked search. For a
serial number, verify both its value and scheme with the document identifier
join demonstrated in the Introduction. For page evidence, filter `chunk` by
`document_id` and `content_id`. To find overlapping chunks, put a lower bound
on `page_end` and an upper bound on `page_start`. For an exact count of a scoped
resource, use the same predicates with `HEAD` and `Prefer: count=exact`, and read
the total from `Content-Range`. Name the counted unit in the answer.

## Ranked search

Meilisearch serves `https://athena.datalabbet.se/search/indexes/chunks/search`.
The public gateway supplies the search authorization. Use Swedish search terms,
a small `limit`, and only the fields needed for the question:

```sh
curl -fsS --get 'https://athena.datalabbet.se/search/indexes/chunks/search' \
  --data-urlencode 'q=ekonomisk styrning' \
  --data-urlencode 'attributesToRetrieve=document_id,content_id,title,issued,context_url,chunk_text,page_start,page_end' \
  --data-urlencode 'limit=5'
```

Use the documented `filter`, `sort`, and `facets` parameters when needed. The
index controls which fields support them. Search filters use Meilisearch syntax.
Search hits and facet counts describe indexed chunks. Use Data API rows for
publication-level counts or to verify a document missing from the index.

## Storage

Use the MCP hit's `public_file_url` if available. The public object route is
`/opendata/storage/v1/object/public/<bucket>/<key>`. For a known stored PDF, Athena
uses the `files` bucket and `<content UUID>.pdf` as the key. Thumbnails use the
`thumbnails` bucket and `<content UUID>.webp`. Verify availability for that exact
content item. For file size or existence, inspect headers or the public object
metadata route before downloading a file.
