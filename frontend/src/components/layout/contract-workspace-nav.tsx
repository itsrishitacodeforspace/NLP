'use client';

import Link from 'next/link';
import { useParams, usePathname } from 'next/navigation';
import { ArrowLeft, Network } from 'lucide-react';
import { SeverityBadge } from '@/components/risks/badges';
import { useContractSummary } from '@/features/analysis/use-analysis';
import { cn } from '@/lib/utils';

export function ContractWorkspaceNav() {
  const params = useParams<{ contractId: string }>();
  const pathname = usePathname();
  const contractId = params?.contractId;

  const summaryQ = useContractSummary(contractId);
  const summary = summaryQ.data;

  if (!contractId) return null;

  const tabs = [
    { href: `/contracts/${contractId}/review`, label: 'Review & Clauses' },
    { href: `/contracts/${contractId}/risks`, label: 'Risk Analytics' },
    { href: `/contracts/${contractId}/obligations`, label: 'Obligations' },
    { href: `/contracts/${contractId}/nda`, label: 'ContractNLI Audit' },
  ] as const;

  return (
    <div className="mb-6 border-b border-border pb-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <Link
            href="/contracts"
            className="inline-flex items-center gap-1 font-mono text-[11px] uppercase tracking-[0.12em] text-muted-foreground transition-colors hover:text-primary"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
            Contracts
          </Link>
          {summary ? (
            <>
              <span aria-hidden className="text-border">/</span>
              <span className="max-w-[40ch] truncate text-sm font-medium text-foreground">
                {summary.title}
              </span>
              <SeverityBadge severity={summary.overall_risk_level} />
            </>
          ) : null}
        </div>

        <Link
          href={`/graph?contract=${encodeURIComponent(contractId)}`}
          className="inline-flex items-center gap-1.5 border border-border px-2.5 py-1 font-mono text-[11px] text-muted-foreground transition-colors hover:border-primary hover:text-primary"
        >
          <Network className="h-3.5 w-3.5" aria-hidden />
          Knowledge Graph
        </Link>
      </div>

      <nav
        aria-label="Contract workspace views"
        className="mt-3 flex flex-wrap items-center gap-1 sm:gap-2"
      >
        {tabs.map((tab) => {
          const active = pathname === tab.href || pathname.startsWith(tab.href + '/');
          return (
            <Link
              key={tab.href}
              href={tab.href}
              aria-current={active ? 'page' : undefined}
              className={cn(
                'border-b-2 px-2.5 py-1.5 font-mono text-[11px] uppercase tracking-[0.12em] transition-colors',
                active
                  ? 'border-primary font-medium text-foreground'
                  : 'border-transparent text-muted-foreground hover:text-foreground'
              )}
            >
              {tab.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
