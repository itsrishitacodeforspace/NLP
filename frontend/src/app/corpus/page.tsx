'use client';

import * as React from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Eye, Loader2, Play, Search, X } from 'lucide-react';
import { PageTitle } from '@/components/editorial';
import { Disclaimer } from '@/components/layout/disclaimer';
import { useToast } from '@/components/layout/toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { EmptyState, ErrorState, LoadingState } from '@/components/ui/state';
import { useSamples } from '@/features/analysis/use-analysis';
import { samplesApi } from '@/lib/api';
import { errorMessage } from '@/lib/api/errors';
import { PARTY_SIDES } from '@/lib/constants';
import { cn } from '@/lib/utils';
import type { PartySide, SampleContractDetail, SampleContractSummary } from '@/types';

export default function CorpusPage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { push } = useToast();

  const samplesQ = useSamples({ limit: 240 });
  const [selectedCategory, setSelectedCategory] = React.useState<string>('All');
  const [search, setSearch] = React.useState('');
  const [onlyUncapped, setOnlyUncapped] = React.useState(false);
  const [onlyAutoRenew, setOnlyAutoRenew] = React.useState(false);
  const [userRole, setUserRole] = React.useState<PartySide>('Customer');

  const [previewSample, setPreviewSample] = React.useState<SampleContractDetail | null>(null);
  const [previewLoadingId, setPreviewLoadingId] = React.useState<string | null>(null);
  const [analyzingId, setAnalyzingId] = React.useState<string | null>(null);

  const analyzeMutation = useMutation({
    mutationFn: (sampleId: string) =>
      samplesApi.analyze(sampleId, { user_role: userRole, jurisdiction: 'India' }),
    onSuccess: (job) => {
      void queryClient.invalidateQueries({ queryKey: ['recent-contracts'] });
      push('success', 'Synthetic contract queued for analysis.');
      router.push(`/jobs/${job.job_id}`);
    },
    onError: (err) => {
      setAnalyzingId(null);
      push('error', errorMessage(err));
    },
  });

  const openPreview = async (sample: SampleContractSummary) => {
    setPreviewLoadingId(sample.sample_id);
    try {
      const detail = await samplesApi.detail(sample.sample_id);
      setPreviewSample(detail);
    } catch (err) {
      push('error', errorMessage(err));
    } finally {
      setPreviewLoadingId(null);
    }
  };

  const triggerAnalyze = (sampleId: string) => {
    setAnalyzingId(sampleId);
    analyzeMutation.mutate(sampleId);
  };

  const categories = samplesQ.data?.categories ?? [];
  const allSamples = React.useMemo(() => samplesQ.data?.samples ?? [], [samplesQ.data]);

  const filtered = React.useMemo(() => {
    const q = search.trim().toLowerCase();
    return allSamples.filter((s) => {
      if (selectedCategory !== 'All' && s.category !== selectedCategory) return false;
      if (onlyUncapped && !s.has_uncapped_liability) return false;
      if (onlyAutoRenew && !s.auto_renew) return false;
      if (q) {
        const hay = [s.title, s.party_1, s.party_2, s.city, s.state, s.arbitration_seat]
          .join(' ')
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [allSamples, selectedCategory, onlyUncapped, onlyAutoRenew, search]);

  const activeCategoryDesc = categories.find((c) => c.category === selectedCategory)?.description;

  return (
    <div className="space-y-6">
      <PageTitle
        kicker="Synthetic Indian Contract Corpus"
        title="240 Synthetic Contracts"
        meta="30 realistic commercial contracts across each of 8 sections — preview any draft or send it through the full NLP + LegalBench + ContractNLI pipeline."
      >
        <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
          {String(filtered.length).padStart(3, '0')} / {String(allSamples.length).padStart(3, '0')} shown
        </span>
      </PageTitle>

      {samplesQ.isPending ? (
        <LoadingState label="Loading synthetic contract corpus…" className="justify-center py-12" />
      ) : null}

      {samplesQ.isError ? (
        <ErrorState
          title="Could not load synthetic corpus"
          description="Make sure the FastAPI backend is reachable and data/fake_contracts/contracts_index.json is generated."
          action={<Button variant="outline" onClick={() => samplesQ.refetch()}>Retry</Button>}
        />
      ) : null}

      {!samplesQ.isPending && !samplesQ.isError ? (
        <>
          {/* Category strip */}
          <div className="space-y-3 border-b border-border pb-4">
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => setSelectedCategory('All')}
                className={cn(
                  'border px-2.5 py-1 font-mono text-[11px] uppercase tracking-[0.08em] transition-colors',
                  selectedCategory === 'All'
                    ? 'border-primary bg-primary/10 text-primary'
                    : 'border-border bg-card text-muted-foreground hover:text-foreground'
                )}
              >
                All ({allSamples.length})
              </button>
              {categories.map((cat) => (
                <button
                  key={cat.category}
                  type="button"
                  onClick={() => setSelectedCategory(cat.category)}
                  className={cn(
                    'border px-2.5 py-1 font-mono text-[11px] uppercase tracking-[0.08em] transition-colors',
                    selectedCategory === cat.category
                      ? 'border-primary bg-primary/10 text-primary'
                      : 'border-border bg-card text-muted-foreground hover:text-foreground'
                  )}
                >
                  {cat.category} ({cat.count})
                </button>
              ))}
            </div>
            {activeCategoryDesc ? (
              <p className="text-xs text-muted-foreground">{activeCategoryDesc}</p>
            ) : null}
          </div>

          {/* Filters toolbar */}
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden
              />
              <Input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Filter by title, counterparty, city, state, or arbitration seat…"
                aria-label="Filter synthetic contracts"
                className="pl-8"
              />
            </div>

            <div className="flex flex-wrap items-center gap-3 text-xs">
              <label className="inline-flex cursor-pointer items-center gap-1.5 font-mono text-[11px] text-muted-foreground">
                <input
                  type="checkbox"
                  checked={onlyUncapped}
                  onChange={(e) => setOnlyUncapped(e.target.checked)}
                  className="accent-primary"
                />
                Uncapped liability
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1.5 font-mono text-[11px] text-muted-foreground">
                <input
                  type="checkbox"
                  checked={onlyAutoRenew}
                  onChange={(e) => setOnlyAutoRenew(e.target.checked)}
                  className="accent-primary"
                />
                Auto-renew
              </label>
              <label className="inline-flex items-center gap-2 font-mono text-[11px] text-muted-foreground">
                <span>Role:</span>
                <select
                  value={userRole}
                  onChange={(e) => setUserRole(e.target.value as PartySide)}
                  aria-label="Analysis party side"
                  className="h-8 border border-input bg-background px-2 font-sans text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  {PARTY_SIDES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>

          <div className={cn('grid gap-6', previewSample ? 'lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]' : '')}>
            <div className="min-w-0">
              {filtered.length === 0 ? (
                <EmptyState
                  title="No matching synthetic contracts"
                  description="Clear the search query or risk trait filters to see all corpus items."
                />
              ) : (
                <div className="overflow-x-auto border-y border-border">
                  <table className="w-full min-w-[680px] text-sm">
                    <thead>
                      <tr className="border-b border-border text-left font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                        <th className="w-14 py-2.5 pr-3 font-normal">ID</th>
                        <th className="py-2.5 pr-3 font-normal">Contract &amp; Parties</th>
                        <th className="py-2.5 pr-3 font-normal">Location · Seat</th>
                        <th className="py-2.5 pr-3 font-normal">Signals</th>
                        <th className="py-2.5 text-right font-normal">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {filtered.map((s) => {
                        const isAnalyzing = analyzingId === s.sample_id && analyzeMutation.isPending;
                        const isPreviewing = previewLoadingId === s.sample_id;
                        const selected = previewSample?.sample_id === s.sample_id;
                        return (
                          <tr
                            key={s.sample_id}
                            className={cn(
                              'align-top transition-colors hover:bg-accent/50',
                              selected && 'bg-primary/[0.04]'
                            )}
                          >
                            <td className="py-3 pr-3 font-mono text-[11px] uppercase text-primary">
                              {s.sample_id}
                            </td>
                            <td className="py-3 pr-3">
                              <p className="font-medium text-foreground">{s.title}</p>
                              <p className="mt-0.5 text-xs text-muted-foreground">
                                {s.party_1} · {s.party_2}
                              </p>
                              <p className="mt-0.5 font-mono text-[10px] text-muted-foreground">
                                {s.category} · {s.clause_count} sections · Effective {s.effective_date}
                              </p>
                            </td>
                            <td className="py-3 pr-3 text-xs text-muted-foreground">
                              <span className="block text-foreground">
                                {s.city}, {s.state}
                              </span>
                              <span className="font-mono text-[10px]">
                                Seat: {s.arbitration_seat || '—'}
                              </span>
                            </td>
                            <td className="py-3 pr-3">
                              <div className="flex flex-wrap gap-1">
                                {s.has_uncapped_liability ? (
                                  <span className="border border-risk-critical/40 bg-risk-critical/10 px-1.5 py-0.5 font-mono text-[10px] text-risk-critical">
                                    Uncapped
                                  </span>
                                ) : null}
                                {s.auto_renew ? (
                                  <span className="border border-risk-high/40 bg-risk-high/10 px-1.5 py-0.5 font-mono text-[10px] text-risk-high">
                                    Auto-renew
                                  </span>
                                ) : null}
                                {!s.has_uncapped_liability && !s.auto_renew ? (
                                  <span className="font-mono text-[10px] text-muted-foreground">
                                    Standard
                                  </span>
                                ) : null}
                              </div>
                            </td>
                            <td className="py-3 text-right">
                              <div className="inline-flex items-center gap-1.5">
                                <Button
                                  size="sm"
                                  variant="outline"
                                  onClick={() => void openPreview(s)}
                                  disabled={isPreviewing}
                                  className="h-7 gap-1 px-2 text-xs"
                                >
                                  {isPreviewing ? (
                                    <Loader2 className="h-3 w-3 animate-spin" aria-hidden />
                                  ) : (
                                    <Eye className="h-3 w-3" aria-hidden />
                                  )}
                                  Preview
                                </Button>
                                <Button
                                  size="sm"
                                  onClick={() => triggerAnalyze(s.sample_id)}
                                  disabled={analyzeMutation.isPending}
                                  className="h-7 gap-1 px-2.5 text-xs"
                                >
                                  {isAnalyzing ? (
                                    <Loader2 className="h-3 w-3 animate-spin" aria-hidden />
                                  ) : (
                                    <Play className="h-3 w-3" aria-hidden />
                                  )}
                                  Analyze
                                </Button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {previewSample ? (
              <aside className="flex max-h-[75vh] min-w-0 flex-col border border-border bg-card lg:sticky lg:top-20">
                <div className="flex items-start justify-between gap-2 border-b border-border px-4 py-3">
                  <div className="min-w-0">
                    <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-primary">
                      {previewSample.sample_id} · {previewSample.file_name}
                    </p>
                    <h2 className="mt-1 truncate font-display text-base font-semibold">
                      {previewSample.title}
                    </h2>
                  </div>
                  <button
                    type="button"
                    onClick={() => setPreviewSample(null)}
                    aria-label="Close preview"
                    className="p-1 text-muted-foreground hover:text-foreground"
                  >
                    <X className="h-4 w-4" aria-hidden />
                  </button>
                </div>
                <pre className="min-h-0 flex-1 overflow-y-auto whitespace-pre-wrap px-4 py-3 font-mono text-xs leading-relaxed text-foreground/90">
                  {previewSample.content}
                </pre>
                <div className="flex items-center justify-between border-t border-border px-4 py-3">
                  <span className="font-mono text-[11px] text-muted-foreground">
                    Role: {userRole} · India
                  </span>
                  <Button
                    size="sm"
                    onClick={() => triggerAnalyze(previewSample.sample_id)}
                    disabled={analyzeMutation.isPending}
                    className="gap-1.5"
                  >
                    {analyzeMutation.isPending && analyzingId === previewSample.sample_id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
                    ) : (
                      <Play className="h-3.5 w-3.5" aria-hidden />
                    )}
                    Analyze this contract
                  </Button>
                </div>
              </aside>
            ) : null}
          </div>
        </>
      ) : null}

      <Disclaimer />
    </div>
  );
}
