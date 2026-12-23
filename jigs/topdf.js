// node topdf.js in.html out.pdf [pngPrefix]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [inp, out, png] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1056, height: 816 } });
  await p.goto('file://' + path.resolve(inp));
  await p.pdf({ path: out, width: '11in', height: '8.5in', printBackground: true });
  if (png) {
    const n = await p.evaluate(() => document.querySelectorAll('body > svg[viewBox]').length);
    for (let i = 0; i < n; i++) {
      const el = (await p.$$('body > svg[viewBox]'))[i];
      await el.screenshot({ path: `${png}${i + 2}.png` });
    }
  }
  await b.close();
})();
