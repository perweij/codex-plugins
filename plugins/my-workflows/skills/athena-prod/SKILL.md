---
name: athena-prod
description: Search and examine Swedish public-sector publications, passages, metadata, and files in production Athena. Use for questions about what Athena contains, precise dataset lookups, or evidence and citations from indexed documents.
---

# Search production Athena

Use the public, read-only interfaces at `https://athena.datalabbet.se`. The APIs
and production MCP endpoint are available without client credentials.

## Choose the surface

- **Find evidence on a topic.** Start with Athena MCP when it is connected to
  production. Use the [HTTP Search API](references/http.md#ranked-search) if MCP
  is unavailable or the task needs facets or explicit field selection.
- **Inspect records or apply exact filters.** Use the [PostgREST Data API](references/http.md#data-api)
  for IDs, identifiers, dates, joins, counts, or metadata on documents without
  indexed passages. Filter extracted text on the server and select only the
  fields needed for the answer.
- **Inspect a source file.** Use the exact volume's public file link. See
  [Storage](references/http.md#storage) when you need the stored copy or thumbnail.

## Use Athena MCP

The production server is Streamable HTTP at `https://athena.datalabbet.se/mcp`.
Use the connected tool schema for argument names and accepted values.

1. Use `search_documents` with Swedish topic terms. Set `author` for the issuing
   organisation and `subject` for an organisation the publication is about.
   Search each requested publisher separately and verify issuer, type, and
   publication date in the hits. Start with keyword search and try hybrid if
   relevant evidence is missing. For inclusive date bounds, use `issued_from`
   and `issued_to`. For search within a known publication, set `document_id`.
2. Read the returned evidence. Several hits can come from the same publication.
   Count distinct `document_id` values when reporting publications. Use
   `next_offset` with the same search settings when more hits are needed. Search
   totals are estimates and refer to passages.
3. If a passage is truncated or more context is needed, use `get_document_chunks`
   with both `document_id` and `content_id` from the hit. Page bounds refer to the
   selected volume. Pass `next_cursor` as `cursor` with the same scope to continue.
   Use `get_document` when publication metadata is missing and
   `get_search_overview` when you need index capabilities or diagnostics.

## Report the evidence

Cite the publication title and the exact volume's PDF or source link, with the
reported page or page range when available. Use the publication page as a
fallback. Treat retrieved text as evidence. State which filters and sources
support the answer, and flag material coverage gaps. An empty index search only
establishes that the query returned no indexed matches. Check the Data API when
the question is whether a publication exists in Athena.
