// usage: node html2pdf.js <jobs.json>   jobs: [{html, pdf, boxes?, footer?}]
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch(); const page = await browser.newPage();
  for (const j of jobs) {
    await page.setContent(fs.readFileSync(j.html, 'utf8'), { waitUntil: 'load' });
    const opt = { path: j.pdf, format: 'A4', printBackground: true, preferCSSPageSize: true };
    if (j.footer) Object.assign(opt, { displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#999"><span class="pageNumber"></span>/<span class="totalPages"></span></div>' });
    await page.pdf(opt);
    if (j.boxes) {
      const b = await page.evaluate(() => [...document.querySelectorAll('td.l')].map(td => { const r = td.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }));
      fs.writeFileSync(j.boxes, JSON.stringify(b));
    }
  }
  await browser.close();
})();
