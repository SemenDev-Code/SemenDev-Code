# Search response ordering

Typing a second query may start a faster request than the first one. Each search gets a request ID, and only the reply to the current pending request can change the results.

In a Node 24 console at the repository root:

```js
const { updateSearch } = await import('./examples/search_state/search.ts');
let state = { kind: 'idle', requestId: 0 };
state = updateSearch(state, { type: 'submit', query: 'door' });
state = updateSearch(state, { type: 'submit', query: 'door hinge' });
state = updateSearch(state, { type: 'success', requestId: 1, items: ['Door'] });
// Still loading "door hinge", request 2.
state = updateSearch(state, { type: 'success', requestId: 2, items: ['Hinge'] });
```

The caller owns the network request and passes its ID back with either a result or an error. The reducer stays independent of the UI and transport.
