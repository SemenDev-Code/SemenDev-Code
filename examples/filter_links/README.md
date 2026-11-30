# Filter links

Store a job board's search, sort order, tags and page in the URL so the same view opens from a shared link.

In a Node 24 console at the repository root:

```js
const { readFilters, writeFilters } = await import('./examples/filter_links/filters.ts');
const url = new URL('https://example.test/jobs?utm=mail&tag=Docs&tag=docs&page=oops');
const filters = readFilters(url.searchParams);
writeFilters(url, { ...filters, page: 2 }).href;
// 'https://example.test/jobs?utm=mail&tag=docs&page=2'
```

Repeated tags are normalized and sorted. Invalid page numbers fall back to page 1. Writing filters returns a fresh URL and keeps parameters used by other parts of the page.
