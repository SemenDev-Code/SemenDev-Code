type Sort = 'recent' | 'oldest';

export type Filters = {
  query: string;
  tags: readonly string[];
  sort: Sort;
  page: number;
};

function cleanTags(tags: readonly string[]) {
  const slugs = tags.map(tag => tag.trim().toLowerCase()).filter(tag => /^[a-z0-9-]+$/.test(tag));
  return [...new Set(slugs)].sort();
}

export function readFilters(params: URLSearchParams): Filters {
  const pageText = params.get('page') ?? '';
  const page = /^[1-9][0-9]*$/.test(pageText) ? Number(pageText) : 1;
  return {
    query: (params.get('q') ?? '').trim(),
    tags: cleanTags(params.getAll('tag')),
    sort: params.get('sort') === 'oldest' ? 'oldest' : 'recent',
    page: Number.isSafeInteger(page) ? page : 1,
  };
}

export function writeFilters(url: URL, filters: Filters): URL {
  const next = new URL(url);
  const params = next.searchParams;
  for (const key of ['q', 'tag', 'sort', 'page']) params.delete(key);

  const query = filters.query.trim();
  if (query) params.set('q', query);
  for (const tag of cleanTags(filters.tags)) params.append('tag', tag);
  if (filters.sort === 'oldest') params.set('sort', 'oldest');
  if (Number.isSafeInteger(filters.page) && filters.page > 1) {
    params.set('page', String(filters.page));
  }
  return next;
}
