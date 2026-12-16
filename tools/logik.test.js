const test = require('node:test');
const assert = require('node:assert');
const L = require('../app/src/main/assets/logik.js');

test('2000 Durchgänge: jede Zahl genau einmal, genau 6 Joker, dann Schluss', () => {
  for (let r = 0; r < 2000; r++) {
    const g = [];
    for (let x; (x = L.ziehe(g)) !== null;) g.push(x);
    assert.equal(g.length, 30);
    assert.equal(g.filter(x => x === 'J').length, 6);
    assert.deepEqual(g.filter(x => x !== 'J').sort((a, b) => a - b),
      Array.from({ length: 24 }, (_, i) => i + 1));
  }
});

test('erste Ziehung ist gleichmässig verteilt (Joker 6 von 30)', () => {
  const n = 60000, z = {};
  for (let i = 0; i < n; i++) { const x = L.ziehe([]); z[x] = (z[x] || 0) + 1; }
  assert.ok(Math.abs(z.J / n - 0.2) < 0.01);
  for (let i = 1; i <= 24; i++) assert.ok(Math.abs(z[i] / n - 1 / 30) < 0.005);
});

test('kein Jingle zweimal hintereinander, alle kommen vor', () => {
  let letztes = -1; const gesehen = new Set();
  for (let i = 0; i < 2000; i++) {
    const j = L.waehleJingle(8, letztes);
    assert.notEqual(j, letztes); gesehen.add(j); letztes = j;
  }
  assert.equal(gesehen.size, 8);
});

test('Stand lesen: kaputt, leer, doppelte Einträge', () => {
  assert.deepEqual(L.leseStand('').gezogen, []);
  assert.deepEqual(L.leseStand('{"gezogen":5}').gezogen, []);
  assert.deepEqual(L.leseStand('{"gezogen":[3,3,"J",99]}').gezogen, [3, 'J']);
});
