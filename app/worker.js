/* Runs the optimizer beside the page, so the page stays usable. */
importScripts('engine.js', 'calc.js');
var G = null;
onmessage = function (e) {
  var m = e.data;
  try {
    G = G || Calc.load(m.data);
    if (m.armors) { postMessage({ done: Calc.armors(G, m.items, m.o, m.want.objective, m.want.min_ehp) }); return; }
    if (m.upgrades) { postMessage({ done: Calc.upgrades(G, m.items, m.o, m.want.objective, m.want.allowed, m.want.roll) }); return; }
    if (m.build) { postMessage({ done: Calc.bestBuild(G, m.items, m.o, m.want, function (p) { postMessage({ progress: p }); }) }); return; }
    postMessage({ done: Calc.optimize(G, m.items, m.o, m.want, function (p) { postMessage({ progress: p }); }) });
  } catch (err) { postMessage({ error: String(err && err.message || err) }); }
};
