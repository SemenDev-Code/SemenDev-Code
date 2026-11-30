import { parseAmount, splitBill } from './bill.mjs';

const form = document.querySelector('#split');
const status = document.querySelector('#status');
const shares = document.querySelector('#shares');
const dollars = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });

form.addEventListener('submit', event => {
  event.preventDefault();
  shares.replaceChildren();
  const data = new FormData(form);

  try {
    const total = parseAmount(data.get('amount'));
    const amounts = splitBill(total, Number(data.get('people')));
    for (const cents of amounts) {
      const item = document.createElement('li');
      item.textContent = dollars.format(cents / 100);
      shares.append(item);
    }
    status.textContent = dollars.format(total / 100) + ' split among ' + amounts.length + '.';
  } catch (error) {
    if (!(error instanceof RangeError)) throw error;
    status.textContent = error.message;
  }
});
