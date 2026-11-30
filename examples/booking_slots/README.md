# Booking slots

Find where a new appointment fits inside a single day. Times are minutes since midnight. An appointment can start as soon as the preceding appointment ends.

Open the Node 24 console from the repository root and try:

```js
const { openSlots } = await import('./examples/booking_slots/slots.ts');
openSlots({ start: 540, end: 660 }, [{ start: 570, end: 600 }], 30);
// [{ start: 540, end: 570 }, { start: 600, end: 630 }, { start: 615, end: 645 }, { start: 630, end: 660 }]
```

The start times use a 15-minute grid from the start of the working day. Results can overlap each other because each is an alternative time for the same appointment.
