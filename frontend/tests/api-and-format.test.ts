import { afterEach, describe, expect, it, vi } from 'vitest';
import { pluralize } from '@/lib/format';
import { contractsApi, samplesApi } from '@/lib/api';

describe('pluralize', () => {
  it('formats singular and plural counts cleanly', () => {
    expect(pluralize(0, 'clause')).toBe('0 clauses');
    expect(pluralize(1, 'clause')).toBe('1 clause');
    expect(pluralize(6, 'clause')).toBe('6 clauses');
    expect(pluralize(1, 'finding')).toBe('1 finding');
  });
});

describe('API client sample and NDA routes', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('calls GET /api/v1/contracts/samples with query parameters', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ total: 30, categories: [], samples: [] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    await samplesApi.list({ category: 'NDA', search: 'Bengaluru', limit: 30 });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const url = String(fetchSpy.mock.calls[0][0]);
    expect(url).toBe('/api/v1/contracts/samples?category=NDA&search=Bengaluru&limit=30');
  });

  it('calls GET /api/v1/contracts/{id}/nda-check', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ contract_id: 'c_1', hypotheses: [] }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    const out = await contractsApi.ndaCheck('c_1');
    expect(out.contract_id).toBe('c_1');
    expect(String(fetchSpy.mock.calls[0][0])).toBe('/api/v1/contracts/c_1/nda-check');
  });

  it('calls POST /api/v1/contracts/samples/{id}/analyze', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ job_id: 'j1', contract_id: 'c1', status: 'queued' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );

    const job = await samplesApi.analyze('nda_01', { user_role: 'Neutral' });
    expect(job.job_id).toBe('j1');
    expect(String(fetchSpy.mock.calls[0][0])).toBe('/api/v1/contracts/samples/nda_01/analyze');
  });
});
