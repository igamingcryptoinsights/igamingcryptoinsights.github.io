// Connects the form on /provably-fair-verifier.html to provably-fair.js.
import * as pf from './provably-fair.js';

const form = document.getElementById('vf-form');
const result = document.getElementById('vf-result');
const field = (name) => form.elements[name];

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function table(headings, rows, highlight = -1) {
  return el('div', { className: 'table-scroll' }, el('table', {},
    el('thead', {}, el('tr', {}, ...headings.map((h) => el('th', { scope: 'col', textContent: h })))),
    el('tbody', {}, ...rows.map((r, i) => el('tr', { className: i === highlight ? 'vf-hit' : '' }, ...r.map((c) => el('td', { textContent: c })))))));
}

const line = (label, value) => el('p', { className: 'vf-line' }, el('strong', { textContent: `${label} ` }), el('code', { textContent: value }));

function syncGame() {
  const game = field('game').value;
  form.querySelectorAll('[data-game]').forEach((n) => { n.hidden = n.dataset.game !== game; });
}

function readSeeds() {
  const seeds = {
    serverSeed: field('serverSeed').value.trim(),
    clientSeed: field('clientSeed').value.trim(),
    nonce: field('nonce').value.trim(),
    format: field('format').value,
    hash: field('hash').value,
    encoding: field('encoding').value,
  };
  if (!seeds.serverSeed) throw new Error('Paste the revealed server seed.');
  if (!seeds.clientSeed) throw new Error('Enter your client seed.');
  if (!/^\d+$/.test(seeds.nonce)) throw new Error('The nonce is a whole number, such as 0 or 27.');
  return seeds;
}

async function run() {
  const seeds = readSeeds();
  const out = [];

  const shown = field('shownHash').value.trim();
  const check = await pf.checkCommitment(seeds.serverSeed, shown, seeds.encoding);
  if (!shown) {
    out.push(el('p', { className: 'vf-status vf-neutral', textContent: 'Add the hash you were shown before betting to check the server seed. This is the SHA-256 hash of the seed you pasted:' }));
  } else if (check.matches) {
    out.push(el('p', { className: 'vf-status vf-ok', textContent: 'Server seed matches. It hashes to the value you entered.' }));
  } else {
    out.push(el('p', { className: 'vf-status vf-bad', textContent: 'Server seed does not match. It hashes to a different value from the one you entered:' }));
  }
  out.push(line('SHA-256', check.actual));

  if (field('game').value === 'hilo') {
    const count = Number(field('cards').value);
    if (!Number.isInteger(count) || count < 1 || count > 52) throw new Error('Choose between 1 and 52 cards.');
    const { cards, firstDigest } = await pf.hiLoCards(seeds, count);
    const aceHigh = field('ace').value === 'high';
    out.push(el('h3', { textContent: `Hi-lo cards for nonce ${seeds.nonce}` }));
    out.push(table(['Draw', 'Card', 'Compared with previous', 'Float'], cards.map((c, i) => [
      i + 1, c.label, i ? { higher: 'Higher', lower: 'Lower', same: 'Same rank' }[pf.compareRank(cards[i - 1], c, aceHigh)] : 'First card', c.float.toFixed(10)])));
    out.push(line('First HMAC', firstDigest));
  } else {
    const items = pf.parseItems(field('items').value);
    const r = await pf.openCase(seeds, items, Number(field('tickets').value));
    const n = (x) => x.toLocaleString('en');
    out.push(el('h3', { textContent: `Case result for nonce ${seeds.nonce}: ${r.item.name}` }));
    out.push(line('Ticket', n(r.ticket)), line('Float', r.float.toFixed(10)));
    out.push(table(['Item', 'Chance', 'Winning tickets'], r.ranges.map((x) => [x.name, `${x.chance}%`, `${n(x.from)} to ${n(x.to)}`]), r.ranges.indexOf(r.item)));
    out.push(line('First HMAC', r.firstDigest));
  }
  return out;
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  try {
    result.replaceChildren(...await run());
  } catch (err) {
    result.replaceChildren(el('p', { className: 'vf-status vf-bad', textContent: err.message }));
  }
});
form.addEventListener('change', syncGame);
form.addEventListener('reset', () => setTimeout(() => { syncGame(); result.replaceChildren(); }));
syncGame();
