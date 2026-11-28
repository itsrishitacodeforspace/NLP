'use client';

import Link from 'next/link';
import * as React from 'react';
import { useParams } from 'next/navigation';
import { CheckCircle2, HelpCircle, Quote, XCircle } from 'lucide-react';
import { Disclaimer } from '@/components/layout/disclaimer';
import { PageTitle } from '@/components/editorial';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { EmptyState, ErrorState, LoadingState } from '@/components/ui/state';
import { useContractSummary, useNdaCheck } from '@/features/analysis/use-analysis';
import { cn } from '@/lib/utils';
import type { NLIHypothesisVerdict } from '@/types';

type LabelFilter = 'all' | 'entailment' | 'contradiction' | 'not_mentioned';

const VERDICT_META: Record<
  string,
  { label: string; badgeClass: string; Icon: React.ComponentType<{ className?: string }> }
> = {
  entailment: {
    label: 'Entailed',
    badgeClass: 'border-risk-low/40 bg-risk-low/10 text-risk-low',
    Icon: CheckCircle2,
  },
  contradiction: {
    label: 'Contradiction',
    badgeClass: 'border-risk-critical/40 bg-risk-critical/10 text-risk-critical',
    Icon: XCircle,
  },
  not_mentioned: {
    label: 'Not mentioned',
    badgeClass: 'border-border bg-muted/40 text-muted-foreground',
    Icon: HelpCircle,
  },
};

export default function ContractNdaAuditPage() {
  const params = useParams<{ contractId: string }>();
  const contractId = params?.contractId as string | undefined;
  const summaryQ = useContractSummary(contractId);
  const ndaQ = useNdaCheck(contractId);
  const [filter, setFilter] = React.useState<LabelFilter>('all');

  if (!contractId) {
    return <ErrorState title="Missing contract ID" description="No contract ID in the URL." />;
  }
  if (ndaQ.isPending) {
    return <LoadingState label="Running ContractNLI 17-hypothesis audit…" className="p-10" />;
  }
  if (ndaQ.isError) {
    const err = ndaQ.error as { message?: string } | null;
    return (
      <div className="space-y-4">
        <ErrorState
          title="Could not load ContractNLI audit"
          description={err?.message ?? 'The contract may still be processing or unavailable.'}
          action={<Button variant="outline" onClick={() => ndaQ.refetch()}>Retry</Button>}
        />
        <Disclaimer />
      </div>
    );
  }

  const summary = summaryQ.data;
  const hypotheses: NLIHypothesisVerdict[] = ndaQ.data?.hypotheses ?? [];
  const counts = {
    all: hypotheses.length,
    entailment: hypotheses.filter((h) => h.label === 'entailment').length,
    contradiction: hypotheses.filter((h) => h.label === 'contradiction').length,
    not_mentioned: hypotheses.filter((h) => h.label === 'not_mentioned').length,
  };
  const visible =
    filter === 'all' ? hypotheses : hypotheses.filter((h) => h.label === filter);

  return (
    <div className="space-y-6">
      <PageTitle
        kicker="Stanford ContractNLI · 17 Confidentiality Hypotheses"
        title="NDA & Confidentiality Audit"
        meta={
          summary
            ? `${summary.title} · ${summary.contract_type} · ${summary.jurisdiction}`
            : contractId
        }
      >
        <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
          <span className="border border-risk-low/40 bg-risk-low/10 px-2 py-1 text-risk-low">
            {counts.entailment} entailed
          </span>
          <span className="border border-risk-critical/40 bg-risk-critical/10 px-2 py-1 text-risk-critical">
            {counts.contradiction} contradicted
          </span>
          <span className="border border-border bg-muted/40 px-2 py-1 text-muted-foreground">
            {counts.not_mentioned} not mentioned
          </span>
        </div>
      </PageTitle>

      {summary && summary.contract_type !== 'NDA' ? (
        <Alert>
          <AlertTitle>Non-NDA document evaluated against NDA hypotheses</AlertTitle>
          <AlertDescription>
            This agreement is typed as <strong>{summary.contract_type}</strong>. Stanford ContractNLI
            hypotheses test standard non-disclosure protections (e.g., oral disclosure notice, reverse
            engineering prohibitions, survival limits); unrelated clauses cleanly report “Not mentioned”.
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="flex flex-wrap items-center gap-2 border-b border-border pb-3">
        {(
          [
            { key: 'all', label: `All (${counts.all})` },
            { key: 'contradiction', label: `Contradicted (${counts.contradiction})` },
            { key: 'entailment', label: `Entailed (${counts.entailment})` },
            { key: 'not_mentioned', label: `Not mentioned (${counts.not_mentioned})` },
          ] as const
        ).map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => setFilter(item.key)}
            aria-pressed={filter === item.key}
            className={cn(
              'border px-2.5 py-1 font-mono text-[11px] uppercase tracking-[0.08em] transition-colors',
              filter === item.key
                ? 'border-primary bg-primary/10 text-primary'
                : 'border-border bg-card text-muted-foreground hover:text-foreground'
            )}
          >
            {item.label}
          </button>
        ))}
      </div>

      {visible.length === 0 ? (
        <EmptyState
          title="No hypotheses match this filter"
          description="Select another verdict filter above to inspect the full ContractNLI checklist."
        />
      ) : (
        <ul className="divide-y divide-border border-y border-border bg-card">
          {visible.map((h) => {
            const meta = VERDICT_META[h.label] ?? VERDICT_META.not_mentioned;
            const Icon = meta.Icon;
            return (
              <li key={h.hypothesis_id} className="space-y-3 px-4 py-4 sm:px-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[11px] uppercase tracking-[0.12em] text-primary">
                        {h.hypothesis_id}
                      </span>
                      <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
                        · {h.category}
                      </span>
                    </div>
                    <h2 className="font-display text-base font-semibold tracking-tight">
                      {h.short_description}
                    </h2>
                    <p className="text-sm text-muted-foreground">{h.hypothesis}</p>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <span
                      className={cn(
                        'inline-flex items-center gap-1.5 border px-2 py-0.5 font-mono text-[10px] uppercase tracking-[0.08em]',
                        meta.badgeClass
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden />
                      {meta.label}
                    </span>
                    <span className="border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                      {h.method}
                    </span>
                  </div>
                </div>

                {h.counsel_note ? (
                  <p className="text-xs leading-relaxed text-foreground/85">{h.counsel_note}</p>
                ) : null}

                {h.evidence_spans && h.evidence_spans.length > 0 ? (
                  <div className="space-y-2 pt-1">
                    {h.evidence_spans.map((span, idx) => (
                      <blockquote
                        key={idx}
                        className="flex items-start gap-2 border-l-2 border-primary/60 bg-muted/30 px-3 py-2 font-mono text-xs leading-relaxed text-foreground/90"
                      >
                        <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden />
                        <span className="min-w-0 flex-1">“{span.text}”</span>
                      </blockquote>
                    ))}
                  </div>
                ) : null}

                <div className="flex justify-end">
                  <Link
                    href={`/contracts/${contractId}/review`}
                    className="font-mono text-[11px] text-muted-foreground underline underline-offset-4 hover:text-primary"
                  >
                    Inspect full clauses in review →
                  </Link>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <Disclaimer />
    </div>
  );
}
