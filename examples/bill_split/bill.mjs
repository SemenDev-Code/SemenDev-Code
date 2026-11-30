export function parseAmount(value) {
  const amount = value.trim();
  if (!/^[0-9]+(?:\.[0-9]{1,2})?$/.test(amount)) {
    throw new RangeError('Enter a dollar amount with up to two decimal places.');
  }
  const [dollars, change = ''] = amount.split('.');
  const cents = Number(dollars) * 100 + Number(change.padEnd(2, '0'));
  if (cents > 99_999_999) throw new RangeError('The bill must be below $1,000,000.');
  return cents;
}

export function splitBill(cents, people) {
  if (!Number.isSafeInteger(cents) || cents < 0) throw new RangeError('Use whole cents.');
  if (!Number.isInteger(people) || people < 1 || people > 50) {
    throw new RangeError('Enter a group size from 1 to 50.');
  }

  const share = Math.floor(cents / people);
  const extra = cents % people;
  return Array.from({ length: people }, (_, index) => share + Number(index < extra));
}
