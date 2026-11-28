'use client';

import * as React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { jobsApi } from '@/lib/api';
import type { JobInfo, JobStatus } from '@/types';

export const TERMINAL_STATUSES: JobStatus[] = ['succeeded', 'failed'];
export const isTerminal = (s: JobStatus | undefined): boolean => !!s && TERMINAL_STATUSES.includes(s);

/**
 * Poll a job until it reaches a terminal state.
 *
 * - Stops when the job is succeeded/failed (TanStack `enabled` flips off).
 * - Invalidates contract and recent-contracts queries once upon completion so
 *   the Obligations, Contracts, Graph, and Compare pages reflect fresh analyses immediately.
 */
export function useJobPolling(jobId: string | null | undefined, intervalMs = 1500) {
  const queryClient = useQueryClient();
  const invalidatedRef = React.useRef<string | null>(null);
  const enabled = !!jobId;
  const query = useQuery({
    queryKey: ['job', jobId],
    queryFn: ({ signal }) => jobsApi.get(jobId as string, signal),
    enabled,
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      return isTerminal(status) ? false : intervalMs;
    },
    refetchIntervalInBackground: false,
    retry: (failureCount, error) => {
      // Don't retry hard 4xx (auth, not-found) — only transient/5xx.
      const status = (error as { status?: number })?.status;
      if (status && status >= 400 && status < 500) return false;
      return failureCount < 3;
    },
  });

  React.useEffect(() => {
    const job = query.data;
    if (job && job.status === 'succeeded' && invalidatedRef.current !== job.job_id) {
      invalidatedRef.current = job.job_id;
      void queryClient.invalidateQueries({ queryKey: ['recent-contracts'] });
      void queryClient.invalidateQueries({ queryKey: ['contract', job.contract_id] });
    }
  }, [query.data, queryClient]);

  return query as ReturnType<typeof useQuery<JobInfo>>;
}
