export type Search =
  | { kind: 'idle'; requestId: number }
  | { kind: 'loading'; requestId: number; query: string }
  | { kind: 'ready'; requestId: number; query: string; items: readonly string[] }
  | { kind: 'failed'; requestId: number; query: string; message: string };

export type SearchEvent =
  | { type: 'submit'; query: string }
  | { type: 'success'; requestId: number; items: readonly string[] }
  | { type: 'failure'; requestId: number; message: string };

export function updateSearch(state: Search, event: SearchEvent): Search {
  if (event.type === 'submit') {
    const query = event.query.trim();
    const requestId = state.requestId + 1;
    return query ? { kind: 'loading', requestId, query } : { kind: 'idle', requestId };
  }

  if (state.kind !== 'loading' || event.requestId !== state.requestId) return state;

  const { requestId, query } = state;
  return event.type === 'success'
    ? { kind: 'ready', requestId, query, items: event.items }
    : { kind: 'failed', requestId, query, message: event.message };
}
