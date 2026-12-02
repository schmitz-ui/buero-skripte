// HTML -> PDF (A4) und PNG je Seite zur Sichtprüfung
// Aufruf: node render.js <html> <pdf> <png-präfix>
const { chromium } = require('playwright');
(async () => {
  const [, , html, pdf, pngPrefix] = process.argv;
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 1.6 });
  await p.goto('file://' + html);
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: pdf, width: '210mm', height: '297mm', printBackground: true });
  if (pngPrefix) {
    const pages = await p.$$('.page');
    for (let i = 0; i < pages.length; i++) await pages[i].screenshot({ path: `${pngPrefix}${i + 1}.png` });
  }
  await b.close();
})();
