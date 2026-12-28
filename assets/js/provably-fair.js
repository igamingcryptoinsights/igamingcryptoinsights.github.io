/*
 * Provably fair verification: SHA-256 commitment check, HMAC byte stream,
 * hi-lo card draws and weighted case openings.
 *
 * Pure functions with no page code and no dependencies. Works in any browser
 * with Web Crypto and in Node 20 or later. Tests: tests/provably-fair.test.mjs
 * MIT Licence, copyright (c) 2026 iGaming & Crypto Insights
 */
const encoder = new TextEncoder();
const subtle = () => {
  const s = globalThis.crypto && globalThis.crypto.subtle;
  if (!s) throw new Error('This browser cannot run the check here. Open the page over HTTPS in a current browser.');
  return s;
};

const SUITS = ['♦', '♥', '♠', '♣'];
const RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];

/** 52 cards, lowest rank first, suits in the order diamonds, hearts, spades, clubs. */
export const DECK = RANKS.flatMap((rank) => SUITS.map((suit) => ({ rank, suit, label: rank + suit })));

export const MESSAGE_FORMATS = {
  'client:nonce:round': { build: (c, n, r) => `${c}:${n}:${r}`, rounds: true },
  'client:nonce': { build: (c, n) => `${c}:${n}`, rounds: false },
  'client-nonce': { build: (c, n) => `${c}-${n}`, rounds: false },
};

export function toHex(bytes) {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

/** Server seeds are normally hashed as text. Some sites decode the hex first. */
export function seedBytes(seed, encoding = 'text') {
  if (encoding === 'text') return encoder.encode(seed);
  if (!/^([0-9a-f]{2})+$/i.test(seed)) throw new Error('The server seed is not valid hex. Switch the seed encoding to text.');
  return Uint8Array.from(seed.match(/../g), (h) => parseInt(h, 16));
}

export async function sha256Hex(bytes) {
  return toHex(new Uint8Array(await subtle().digest('SHA-256', bytes)));
}

export async function checkCommitment(serverSeed, shownHash, encoding = 'text') {
  const actual = await sha256Hex(seedBytes(serverSeed, encoding));
  return { actual, matches: actual === shownHash.trim().toLowerCase() };
}

export async function hmac(keyBytes, message, hash = 'SHA-256') {
  const key = await subtle().importKey('raw', keyBytes, { name: 'HMAC', hash }, false, ['sign']);
  return new Uint8Array(await subtle().sign('HMAC', key, encoder.encode(message)));
}

/**
 * First `count` unsigned 32-bit numbers for one bet. Dividing each by 2^32
 * gives the usual "4 bytes to a float between 0 and 1".
 */
export async function drawNumbers({ serverSeed, clientSeed, nonce, format = 'client:nonce:round', hash = 'SHA-256', encoding = 'text' }, count) {
  const fmt = MESSAGE_FORMATS[format];
  if (!fmt) throw new Error('Unknown message format.');
  const perDigest = hash === 'SHA-512' ? 16 : 8;
  if (!fmt.rounds && count > perDigest) {
    throw new Error(`Without a round number, one bet gives at most ${perDigest} results.`);
  }
  const key = seedBytes(serverSeed, encoding);
  const out = [];
  let firstDigest = '';
  for (let round = 0; out.length < count; round++) {
    const digest = await hmac(key, fmt.build(clientSeed, nonce, round), hash);
    if (round === 0) firstDigest = toHex(digest);
    const view = new DataView(digest.buffer);
    for (let i = 0; i + 4 <= digest.length && out.length < count; i += 4) out.push(view.getUint32(i));
  }
  return { numbers: out, firstDigest };
}

export const toFloat = (n) => n / 2 ** 32;

/** Unlimited-deck draw: every card has a 1 in 52 chance each time. */
export async function hiLoCards(seeds, count) {
  const { numbers, firstDigest } = await drawNumbers(seeds, count);
  return { firstDigest, cards: numbers.map((n) => ({ float: toFloat(n), index: Math.floor(toFloat(n) * 52), ...DECK[Math.floor(toFloat(n) * 52)] })) };
}

/** Compare a card's rank with the one before it. */
export function compareRank(previous, next, aceHigh = true) {
  const value = (c) => (c.rank === 'A' && !aceHigh ? -1 : RANKS.indexOf(c.rank));
  const d = value(next) - value(previous);
  return d > 0 ? 'higher' : d < 0 ? 'lower' : 'same';
}

/** Parse "Item name, chance %" lines. Order matters: it sets the ticket ranges. */
export function parseItems(text) {
  const items = text.split('\n').map((l) => l.trim()).filter(Boolean).map((line, i) => {
    const m = line.match(/^(.+?)[,\t]\s*([0-9]*\.?[0-9]+)\s*%?$/);
    if (!m || Number(m[2]) <= 0) throw new Error(`Line ${i + 1} should look like "Item name, 12.5".`);
    return { name: m[1].trim(), chance: Number(m[2]) };
  });
  if (!items.length) throw new Error('Add at least one item.');
  const total = items.reduce((s, x) => s + x.chance, 0);
  if (Math.abs(total - 100) > 1e-6) throw new Error(`The chances add up to ${+total.toFixed(6)}%. They need to add up to 100%.`);
  return items;
}

/** Give each item a block of tickets from 1 to `tickets`, in list order. */
export function ticketRanges(items, tickets) {
  let sum = 0;
  let from = 1;
  return items.map((item, i) => {
    sum += item.chance;
    const to = i === items.length - 1 ? tickets : Math.round((sum / 100) * tickets);
    if (to < from) throw new Error(`"${item.name}" is too rare for ${tickets.toLocaleString('en')} tickets. Choose a larger ticket range.`);
    const range = { ...item, from, to };
    from = to + 1;
    return range;
  });
}

export async function openCase(seeds, items, tickets) {
  const { numbers, firstDigest } = await drawNumbers(seeds, 1);
  // BigInt keeps the multiplication exact for very large ticket ranges.
  const ticket = Number((BigInt(numbers[0]) * BigInt(tickets)) >> 32n) + 1;
  const ranges = ticketRanges(items, tickets);
  return { firstDigest, float: toFloat(numbers[0]), ticket, ranges, item: ranges.find((r) => ticket >= r.from && ticket <= r.to) };
}
