import assert from 'node:assert/strict';
import test from 'node:test';

test('booking slots fit the grid without crossing an overlapping hold', async () => {
  const { openSlots } = await import('../examples/booking_slots/slots.ts');
  const slots = openSlots(
    { start: 540, end: 660 },
    [{ start: 600, end: 630 }, { start: 550, end: 570 }, { start: 565, end: 585 }],
    30,
  );
  assert.deepEqual(slots, [{ start: 630, end: 660 }]);
  assert.throws(() => openSlots({ start: 540, end: 660 }, [], 30, 0), RangeError);
});

test('filter links keep unrelated parameters and canonicalize owned fields', async () => {
  const { readFilters, writeFilters } = await import('../examples/filter_links/filters.ts');
  const url = new URL('https://example.test/jobs?utm=mail&q=+build+&tag=Bug&tag=bug&sort=other&page=2e1#jobs');
  const filters = readFilters(url.searchParams);
  assert.deepEqual(filters, { query: 'build', tags: ['bug'], sort: 'recent', page: 1 });
  const next = writeFilters(url, { ...filters, sort: 'oldest', page: 3 });
  assert.equal(next.href, 'https://example.test/jobs?utm=mail&q=build&tag=bug&sort=oldest&page=3#jobs');
  assert.match(url.href, /page=2e1/);
  assert.deepEqual(readFilters(next.searchParams), { ...filters, sort: 'oldest', page: 3 });
});

test('an earlier search cannot overwrite a later result or restore cleared results', async () => {
  const { updateSearch } = await import('../examples/search_state/search.ts');
  let state = { requestId: 0, kind: 'idle' };
  state = updateSearch(state, { type: 'submit', query: 'door' });
  state = updateSearch(state, { type: 'submit', query: 'door hinge' });
  const current = updateSearch(state, { type: 'success', requestId: 2, items: ['Hinge'] });
  assert.deepEqual(current, {
    requestId: 2, kind: 'ready', query: 'door hinge', items: ['Hinge'],
  });
  assert.equal(updateSearch(current, { type: 'failure', requestId: 1, message: 'Timed out' }), current);
  const cleared = updateSearch(current, { type: 'submit', query: ' ' });
  assert.equal(cleared.kind, 'idle');
  assert.equal(updateSearch(cleared, { type: 'success', requestId: 2, items: ['Hinge'] }), cleared);
});

test('the entire bill is shared, including indivisible cents', async () => {
  const { splitBill, parseAmount } = await import('../examples/bill_split/bill.mjs');
  assert.deepEqual(splitBill(parseAmount(' 24.50 '), 3), [817, 817, 816]);
  assert.deepEqual(splitBill(parseAmount('0.01'), 3), [1, 0, 0]);
  assert.throws(() => parseAmount('1.005'), RangeError);
  assert.throws(() => splitBill(2450, 0), RangeError);
});
