// node mt.mjs en pt in.json out.json  (listas de textos)
import {BatchTranslator} from "@browsermt/bergamot-translator/translator.js";
import {readFileSync, writeFileSync} from "node:fs";
const [from, to, src, dst] = process.argv.slice(2);
const t = new BatchTranslator({registryUrl: "http://127.0.0.1:8899/registry.json", workers: +(process.env.W||4), batchSize: 32, pivotLanguage: null, downloadTimeout: 0});
const list = JSON.parse(readFileSync(src)); let n = 0; const s = Date.now();
const out = await Promise.all(list.map(async text => { const r = await t.translate({from, to, text, html: false}); if (++n % 5000 == 0) console.error(n, (Date.now()-s)/1000|0); return r.target.text; }));
writeFileSync(dst, JSON.stringify(out)); console.error("ok", n, (Date.now()-s)/1000); t.delete(); process.exit(0);
