'use client';

import * as React from 'react';
import { FileSearch, GitBranch, RefreshCw } from 'lucide-react';

import { PageTitle, SectionHeading } from '@/components/editorial';
import { Disclaimer } from '@/components/layout/disclaimer';
import { GraphCanvas } from '@/components/graph/graph-canvas';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Separator } from '@/components/ui/separator';
import { EmptyState, ErrorState, LoadingState } from '@/components/ui/state';
import { useGraph, useRecentContracts } from '@/features/analysis/use-analysis';
import { isApiError } from '@/lib/api/errors';
import type { JobInfo } from '@/types';

export default function GraphExplorerPage() {
  const { data, isLoading: loadingContracts } = useRecentContracts();
  const completed = React.useMemo(
    () => (data?.jobs ?? []).filter((j: JobInfo) => j.result !== null && j.result !== undefined),
    [data]
  );
  // De-duplicate: one entry per contract_id (newest job wins; jobs arrive newest-first).
  const contracts = React.useMemo(() => {
    const seen = new Set<string>();
    const out: { id: string; title: string }[] = [];
    for (const job of completed) {
      if (seen.has(job.contract_id)) continue;
      seen.add(job.contract_id);
      out.push({ id: job.contract_id, title: job.result?.contract?.title ?? job.contract_id });
    }
    return out;
  }, [completed]);

  const [selected, setSelected] = React.useState<string>('');
  const [manual, setManual] = React.useState('');

  // Pre-select contract from ?contract= query param or fall back to newest analyzed contract.
  React.useEffect(() => {
    if (selected) return;
    const requested =
      typeof window !== 'undefined'
        ? new URLSearchParams(window.location.search).get('contract')
        : null;
    if (requested) {
      setSelected(requested);
    } else if (contracts.length > 0) {
      setSelected(contracts[0].id);
    }
  }, [contracts, selected]);

  const graph = useGraph(selected || null);
  const graphError = graph.error ?? null;
  const isNotFound = isApiError(graphError) && graphError.isNotFound;

  const retry = () => graph.refetch();
  const loadManual = () => {
    const id = manual.trim();
    if (id) setSelected(id);
  };

  return (
    <div className="space-y-6">
      <PageTitle
        kicker="Topology"
        title="Knowledge Graph"
        meta="Contract → clause → obligation / risk relationships as returned by the backend. Only backend-produced edges are shown; nothing is inferred."
      >
        <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
          {contracts.length} analysed
        </span>
      </PageTitle>

      <section className="space-y-4">
        <SectionHeading index="01" title="Select Agreement" />
        <div className="border border-border bg-card p-5">
          <div className="flex flex-wrap items-end gap-3">
            <label className="flex min-w-0 flex-1 flex-col gap-1.5 sm:max-w-md">
              <span className="text-xs font-medium text-muted-foreground">Contract</span>
              <select
                value={selected}
                onChange={(e) => setSelected(e.target.value)}
                disabled={loadingContracts}
                className="h-9 w-full truncate border border-input bg-background px-3 py-1 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
              >
                {loadingContracts ? (
                  <option value="">Loading…</option>
                ) : contracts.length === 0 ? (
                  <option value="">No completed contracts yet</option>
                ) : (
                  contracts.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title.length > 52 ? `${c.title.slice(0, 49)}…` : c.title} ({c.id.slice(-8)})
                    </option>
                  ))
                )}
              </select>
            </label>
            <form
              className="flex items-end gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                loadManual();
              }}
            >
              <label className="flex flex-col gap-1.5">
                <span className="text-xs font-medium text-muted-foreground">Or paste a contract_id</span>
                <Input
                  value={manual}
                  onChange={(e) => setManual(e.target.value)}
                  placeholder="c_2026…"
                  className="w-64"
                />
              </label>
              <Button type="submit" variant="outline" size="default">
                Load
              </Button>
            </form>
          </div>
        </div>
      </section>

      <main>
        {graph.isLoading ? (
          <GraphCanvas skeletonOnly />
        ) : graph.isError ? (
          isNotFound ? (
            <EmptyState
              icon={<FileSearch className="h-6 w-6" aria-hidden />}
              title="No graph available for this contract"
              description="The graph endpoint returned no data (404) for this contract — it may not have been analyzed yet, or analysis produced no graph."
              action={
                <Button variant="outline" size="sm" onClick={retry}>
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden /> Retry
                </Button>
              }
            />
          ) : (
            <ErrorState
              title="Failed to load the graph"
              description={isApiError(graphError) ? graphError.detail : graphError?.message}
              action={
                <Button variant="outline" size="sm" onClick={retry}>
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden /> Retry
                </Button>
              }
            />
          )
        ) : !selected ? (
          <EmptyState
            title="Pick a contract"
            description="Choose a completed contract above, or paste a contract_id to load its graph."
          />
        ) : (
          <GraphCanvas snapshot={graph.data} isLoading={false} />
        )}
      </main>

      <Disclaimer />
    </div>
  );
}
