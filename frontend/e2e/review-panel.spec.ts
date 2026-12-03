import { expect, test } from '@playwright/test';

/**
 * OPT-IN e2e for the review page's FindingDetail panel.
 *
 * Regression guard: the document-wide "Stamp duty language not detected"
 * finding is long (explanation + evidence + case law), and its panel must
 * scroll INTERNALLY and track the window size instead of spilling past the
 * viewport at a constant size.
 *
 * Run with:  RUN_E2E_BACKEND=1 npm run e2e
 * (and the backend reachable at BACKEND_URL, default http://127.0.0.1:8000).
 *
 * Note: this test uploads a throwaway .txt contract to the live backend
 * (unavoidable for an e2e round-trip) — same convention as backend.spec.ts.
 * Skipped entirely when the flag is unset or the backend is unreachable.
 */
const BACKEND = process.env.BACKEND_URL || 'http://127.0.0.1:8000';
const OPT_IN = process.env.RUN_E2E_BACKEND === '1' || process.env.RUN_E2E_BACKEND === 'true';

const CONTRACT_TEXT = [
  'MASTER SERVICES AGREEMENT',
  '1. Services. Provider shall deliver the services described in Statement of Work 1.',
  '2. Payment Terms. Customer shall pay all undisputed invoices within thirty (30) days.',
  '3. Term and Renewal. This Agreement shall automatically renew unless either party gives written notice of non-renewal at least sixty (60) days prior to the end of the term.',
  '4. Limitation of Liability. Provider aggregate liability shall be unlimited.',
  '5. Indemnification. Provider shall indemnify Customer against any and all claims from any cause whatsoever.',
  '6. Governing Law. This Agreement is governed by the laws of India.',
  '7. Dispute Resolution. The arbitration seat shall be Singapore and the courts at Gurugram shall have exclusive jurisdiction.',
].join('\n\n');

test.describe('review finding panel (live)', () => {
  test('finding panel scrolls internally and tracks the window size', async ({ page, request }) => {
    test.skip(!OPT_IN, 'RUN_E2E_BACKEND not set');
    let reachable = false;
    try {
      reachable = (await fetch(`${BACKEND.replace(/\/$/, '')}/healthz`)).ok;
    } catch {
      reachable = false;
    }
    test.skip(!reachable, `backend at ${BACKEND} unreachable`);

    await page.setViewportSize({ width: 1280, height: 800 });

    // Upload a contract without stamp-duty language so the document-wide
    // RISK_STAMP_001 finding ("Stamp duty language not detected") fires.
    const upload = await request.post('/api/v1/contracts/upload', {
      multipart: {
        file: {
          name: 'review-panel-regression.txt',
          mimeType: 'text/plain',
          buffer: Buffer.from(CONTRACT_TEXT),
        },
      },
    });
    expect(upload.ok()).toBe(true);
    const job = (await upload.json()) as { job_id: string; contract_id: string };

    // 200 on the summary endpoint means the analysis has finished.
    await expect
      .poll(
        async () => (await request.get(`/api/v1/contracts/${job.contract_id}/summary`)).status(),
        { timeout: 120_000, intervals: [2_000] }
      )
      .toBe(200);

    await page.goto(`/contracts/${job.contract_id}/review`);

    // Select the stamp-duty finding in the findings list.
    await page.getByText('Stamp duty language not detected').first().click();
    await expect(page.getByText('What it says')).toBeVisible();

    // The scrollable region is the nearest overflow-y-auto ancestor of the
    // detail sections (the FindingDetail card body).
    const panel = page
      .getByText('What it says')
      .locator('xpath=ancestor::*[contains(@class, "overflow-y-auto")][1]');

    const tall = await panel.evaluate((el) => {
      const rect = el.getBoundingClientRect();
      return {
        bottom: rect.bottom,
        clientHeight: el.clientHeight,
        scrollHeight: el.scrollHeight,
        width: rect.width,
      };
    });

    // Long finding content scrolls INSIDE the panel — it must not spill past
    // the viewport (the pre-fix behaviour: no scrollbar, constant size).
    expect(tall.scrollHeight).toBeGreaterThan(tall.clientHeight);
    expect(tall.bottom).toBeLessThanOrEqual(800);
    // Width tracks the window (32vw clamped to [360px, 520px]) — not a fixed 400px.
    expect(tall.width).toBeGreaterThanOrEqual(360);
    expect(tall.width).toBeLessThanOrEqual(520);

    // The panel height follows the window height instead of staying constant.
    await page.setViewportSize({ width: 1280, height: 620 });
    const short = await panel.evaluate((el) => {
      const rect = el.getBoundingClientRect();
      return { bottom: rect.bottom, clientHeight: el.clientHeight };
    });
    expect(short.clientHeight).toBeLessThan(tall.clientHeight);
    expect(short.bottom).toBeLessThanOrEqual(620);

    // Wide window: the panel grows past the old fixed 400px width.
    await page.setViewportSize({ width: 1920, height: 800 });
    const wide = await panel.evaluate((el) => el.getBoundingClientRect().width);
    expect(wide).toBeGreaterThan(450);
    expect(wide).toBeLessThanOrEqual(520);
  });
});
