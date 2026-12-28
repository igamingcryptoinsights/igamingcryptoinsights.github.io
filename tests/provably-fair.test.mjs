// Run: node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac, createHash, randomBytes } from 'node:crypto';
import * as pf from '../assets/js/provably-fair.js';

const utf8 = (s) => new TextEncoder().encode(s);

test('HMAC matches the RFC 4231 vectors', async () => {
  const key1 = new Uint8Array(20).fill(0x0b);
  assert.equal(pf.toHex(await pf.hmac(key1, 'Hi There')), 'b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7');
  assert.equal(pf.toHex(await pf.hmac(utf8('Jefe'), 'what do ya want for nothing?')), '5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843');
  assert.equal(pf.toHex(await pf.hmac(key1, 'Hi There', 'SHA-512')), '87aa7cdea5ef619d4ff0b4241a1d6cb02379f4e2ce4ec2787ad0b30545e17cdedaa833b7d6b8a702038b274eaea3f4e4be9d914eeb61f1702e696c203a126854');
});

test('commitment check accepts the right seed only', async () => {
  const seed = randomBytes(32).toString('hex');
  const hash = createHash('sha256').update(seed).digest('hex');
  assert.equal((await pf.checkCommitment(seed, ` ${hash.toUpperCase()} `)).matches, true);
  assert.equal((await pf.checkCommitment(`${seed}0`, hash)).matches, false);
  const hexHash = createHash('sha256').update(Buffer.from(seed, 'hex')).digest('hex');
  assert.equal((await pf.checkCommitment(seed, hexHash, 'hex')).matches, true);
});

test('hi-lo matches a separate byte-by-byte implementation across rounds', async () => {
  const rank = '2 3 4 5 6 7 8 9 10 J Q K A'.split(' ');
  for (let nonce = 0; nonce < 50; nonce++) {
    const serverSeed = randomBytes(32).toString('hex');
    const { cards } = await pf.hiLoCards({ serverSeed, clientSeed: 'abc', nonce }, 20);
    const expected = [];
    for (let i = 0; i < 20; i++) {
      const b = createHmac('sha256', serverSeed).update(`abc:${nonce}:${Math.floor(i / 8)}`).digest();
      const o = (i % 8) * 4;
      const f = b[o] / 256 + b[o + 1] / 256 ** 2 + b[o + 2] / 256 ** 3 + b[o + 3] / 256 ** 4;
      const x = Math.floor(f * 52);
      expected.push(rank[Math.floor(x / 4)] + '♦♥♠♣'[x % 4]);
    }
    assert.deepEqual(cards.map((c) => c.label), expected);
  }
});

test('deck order and rank comparison', () => {
  assert.equal(pf.DECK.length, 52);
  assert.deepEqual([pf.DECK[0].label, pf.DECK[4].label, pf.DECK[51].label], ['2♦', '3♦', 'A♣']);
  const [two, ace] = [pf.DECK[0], pf.DECK[51]];
  assert.equal(pf.compareRank(two, ace), 'higher');
  assert.equal(pf.compareRank(two, ace, false), 'lower');
  assert.equal(pf.compareRank(two, pf.DECK[1]), 'same');
});

test('ticket ranges cover every ticket once', () => {
  const items = pf.parseItems('Common, 79.9\nRare, 20%\nKnife, limited, 0.1');
  assert.equal(items[2].name, 'Knife, limited');
  const r = pf.ticketRanges(items, 100000);
  assert.deepEqual(r.map((x) => [x.from, x.to]), [[1, 79900], [79901, 99900], [99901, 100000]]);
  assert.throws(() => pf.ticketRanges(pf.parseItems('A, 99.9999\nB, 0.0001'), 10000), /too rare/);
});

test('bad item lists are rejected', () => {
  assert.throws(() => pf.parseItems('A, 50\nB, 40'), /90%/);
  assert.throws(() => pf.parseItems('nothing'), /Line 1/);
  assert.throws(() => pf.parseItems(''), /at least one/);
});

test('case opening frequencies follow the stated chances', async () => {
  const items = pf.parseItems('Common, 80\nUncommon, 15\nRare, 5');
  const hits = {};
  const N = 20000;
  for (let nonce = 0; nonce < N; nonce++) {
    const r = await pf.openCase({ serverSeed: 'fixed', clientSeed: 'c', nonce }, items, 100000);
    assert.ok(r.ticket >= 1 && r.ticket <= 100000);
    hits[r.item.name] = (hits[r.item.name] || 0) + 1;
  }
  for (const x of items) assert.ok(Math.abs(hits[x.name] / N - x.chance / 100) < 0.015, x.name);
});

test('formats without a round number cannot run past one digest', async () => {
  const seeds = { serverSeed: 's', clientSeed: 'c', nonce: 1, format: 'client:nonce' };
  assert.equal((await pf.hiLoCards(seeds, 8)).cards.length, 8);
  await assert.rejects(pf.hiLoCards(seeds, 9), /at most 8/);
});
