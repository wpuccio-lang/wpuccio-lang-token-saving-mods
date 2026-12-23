// node drawviews.js job.json  -> writes dviews/<id>.png for each view
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const job = JSON.parse(fs.readFileSync(process.argv[2]));
  fs.mkdirSync('dviews', { recursive: true });
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 800, height: 600 } });
  p.on('pageerror', e => console.log('PAGE ERROR', e.message));
  await p.goto('http://127.0.0.1:8765/lineview.html');
  await p.waitForFunction(() => window.ready === true);
  for (const v of job) {
    const url = await p.evaluate(([m, vw]) => window.render(m, vw), [v.meshes, v.view]);
    fs.writeFileSync(`dviews/${v.id}.png`, Buffer.from(url.split(',')[1], 'base64'));
  }
  await b.close();
  console.log('rendered', job.length);
})();
