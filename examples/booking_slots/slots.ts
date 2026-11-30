export type Interval = { start: number; end: number };

function checkInterval({ start, end }: Interval) {
  if (!Number.isInteger(start) || !Number.isInteger(end) ||
      start < 0 || end > 1440 || start >= end) {
    throw new RangeError('Expected a start and end within one day');
  }
}

export function openSlots(
  day: Interval,
  bookings: readonly Interval[],
  duration: number,
  step = 15,
): Interval[] {
  checkInterval(day);
  if (!Number.isInteger(duration) || duration <= 0 || !Number.isInteger(step) || step <= 0) {
    throw new RangeError('Duration and step must be positive whole minutes');
  }

  const busy = bookings.map(booking => {
    checkInterval(booking);
    return { start: Math.max(day.start, booking.start), end: Math.min(day.end, booking.end) };
  }).filter(({ start, end }) => start < end).sort((a, b) => a.start - b.start);

  const slots: Interval[] = [];
  let booking = 0;
  for (let start = day.start; start + duration <= day.end; start += step) {
    while (booking < busy.length && busy[booking].end <= start) booking++;
    const end = start + duration;
    if (booking === busy.length || end <= busy[booking].start) slots.push({ start, end });
  }
  return slots;
}
