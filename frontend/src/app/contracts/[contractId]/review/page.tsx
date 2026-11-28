import type { ReviewData } from '@/features/review/review-workspace';
import { ReviewWorkspace } from '@/features/review/review-workspace';

/**
 * Contract Review page — client-side React Query hydration via `/api/v1/*`.
 */
export default function ContractReviewPage({ params }: { params: { contractId: string } }) {
  const contractId = params.contractId;
  const data: ReviewData | null = null;
  return <ReviewWorkspace contractId={contractId} data={data} />;
}
