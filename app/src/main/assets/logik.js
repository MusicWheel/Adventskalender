// Spiellogik ohne Oberfläche: wird von der App und vom Test (tools/logik.test.js) benutzt.
(function (global) {
  const ZAHLEN = 24;
  const JOKER = 6;
  const TOTAL = ZAHLEN + JOKER;

  /** Zufallszahl 0..n-1, gleichverteilt. */
  function zufall(n) {
    const grenze = Math.floor(4294967296 / n) * n;
    const puffer = new Uint32Array(1);
    do { global.crypto.getRandomValues(puffer); } while (puffer[0] >= grenze);
    return puffer[0] % n;
  }

  /** Alles, was noch im Topf liegt: jede nicht gezogene Zahl einmal, dazu die übrigen Joker. */
  function topf(gezogen) {
    const rest = [];
    for (let z = 1; z <= ZAHLEN; z++) if (!gezogen.includes(z)) rest.push(z);
    const joker = gezogen.filter(x => x === 'J').length;
    for (let j = joker; j < JOKER; j++) rest.push('J');
    return rest;
  }

  /** Zieht zufällig aus dem Topf; null, wenn er leer ist. */
  function ziehe(gezogen, rnd) {
    const rest = topf(gezogen);
    return rest.length ? rest[(rnd || zufall)(rest.length)] : null;
  }

  /** Zufälliges Jingle, aber nie zweimal hintereinander dasselbe. */
  function waehleJingle(anzahl, letztes, rnd) {
    const wahl = [];
    for (let i = 0; i < anzahl; i++) if (i !== letztes) wahl.push(i);
    return wahl[(rnd || zufall)(wahl.length)];
  }

  /** Gespeicherten Stand lesen; Unbrauchbares wird ignoriert. */
  function leseStand(text) {
    const leer = { gezogen: [], jingle: -1 };
    let roh;
    try { roh = JSON.parse(text); } catch (e) { return leer; }
    if (!roh || !Array.isArray(roh.gezogen)) return leer;
    const gezogen = [];
    for (const x of roh.gezogen) if (topf(gezogen).includes(x)) gezogen.push(x);
    return { gezogen, jingle: Number.isInteger(roh.jingle) ? roh.jingle : -1 };
  }

  const Logik = { ZAHLEN, JOKER, TOTAL, topf, ziehe, waehleJingle, leseStand };
  if (typeof module !== 'undefined') module.exports = Logik;
  else global.Logik = Logik;
})(globalThis);
