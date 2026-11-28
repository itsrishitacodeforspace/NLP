import type { components } from '@/types/api';

export type ContractSummary = components['schemas']['ContractSummary'];
export type Clause = components['schemas']['Clause'];
export type Obligation = components['schemas']['Obligation'];
export type RiskFlag = components['schemas']['RiskFlag'];
export type AnalysisResult = components['schemas']['AnalysisResult'];
export type JobInfo = components['schemas']['JobInfo'];
export type JobStatus = components['schemas']['JobStatus'];
export type RiskSeverity = components['schemas']['RiskSeverity'];
export type ContractType = components['schemas']['ContractType'];
export type PartySide = components['schemas']['PartySide'];
export type ObligationType = components['schemas']['ObligationType'];
export type TokenResponse = components['schemas']['TokenResponse'];
export type UserInfo = components['schemas']['UserInfo'];
export type CaseLawReference = components['schemas']['CaseLawReference'];
export type EvidenceSpan = components['schemas']['EvidenceSpan'];
export type Entity = components['schemas']['Entity'];
export type NLIHypothesisVerdict = components['schemas']['NLIHypothesisVerdict'];
export type ContractNLICheckResponse = components['schemas']['ContractNLICheckResponse'];
export type SampleCategorySummary = components['schemas']['SampleCategorySummary'];
export type SampleContractSummary = components['schemas']['SampleContractSummary'];
export type SampleContractDetail = components['schemas']['SampleContractDetail'];
export type SampleContractListResponse = components['schemas']['SampleContractListResponse'];
export type SampleAnalyzeRequest = components['schemas']['SampleAnalyzeRequest'];

export type GraphNode = { id: string; label: string; properties: Record<string, unknown> };
export type GraphEdge = { source: string; target: string; type: string; properties?: Record<string, unknown> };
export type GraphSnapshot = { contract_id: string; nodes: GraphNode[]; edges: GraphEdge[] };
