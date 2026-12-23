// Record one jig animation: node rec.js <key> [stillFrame]
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
(async () => {
  const key = process.argv[2], still = process.argv[3];
  const dir = `frames_${key}`;
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir);
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  p.on('pageerror', e => console.log('PAGE ERROR', e.message));
  await p.goto('http://127.0.0.1:8765/viewer.html');
  await p.waitForFunction(() => window.ready === true);
  const n = await p.evaluate(k => window.load(k), key);
  const list = still !== undefined ? still.split(',').map(Number) : [...Array(n).keys()];
  for (const i of list) {
    await p.evaluate(i => window.show(i), i);
    await p.screenshot({ path: `${dir}/f${String(i).padStart(4, '0')}.png` });
  }
  await b.close();
  if (still === undefined) {
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '24', '-i', `${dir}/f%04d.png`, '-c:v', 'libx264', '-crf', '20',
      '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', `${key}.mp4`]);
    console.log('wrote', `${key}.mp4`, n, 'frames');
  } else console.log('stills', list.join(','));
})();
