import { apiRequest } from './client';
import type {
  ContractSummary,
  Clause,
  Obligation,
  RiskFlag,
  JobInfo,
  TokenResponse,
  UserInfo,
  GraphSnapshot,
  ContractType,
  PartySide,
  ContractNLICheckResponse,
  SampleContractListResponse,
  SampleContractDetail,
  SampleAnalyzeRequest,
} from '@/types';

export interface UploadParams {
  file: File;
  contractType?: ContractType;
  userRole?: PartySide;
  jurisdiction?: string;
}

export const contractsApi = {
  /** Upload a contract and start background analysis. Returns the JobInfo. */
  upload({ file, contractType = 'Other', userRole = 'Customer', jurisdiction = 'India' }: UploadParams): Promise<JobInfo> {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('contract_type', contractType);
    fd.append('user_role', userRole);
    fd.append('jurisdiction', jurisdiction);
    return apiRequest<JobInfo>('contracts/upload', { method: 'POST', formData: fd });
  },

  summary: (contractId: string, signal?: AbortSignal): Promise<ContractSummary> =>
    apiRequest<ContractSummary>(`contracts/${contractId}/summary`, { signal }),

  clauses: (contractId: string, signal?: AbortSignal): Promise<{ clauses: Clause[] }> =>
    apiRequest<{ clauses: Clause[] }>(`contracts/${contractId}/clauses`, { signal }),

  obligations: (contractId: string, signal?: AbortSignal): Promise<{ obligations: Obligation[] }> =>
    apiRequest<{ obligations: Obligation[] }>(`contracts/${contractId}/obligations`, { signal }),

  risks: (contractId: string, signal?: AbortSignal): Promise<{ risks: RiskFlag[] }> =>
    apiRequest<{ risks: RiskFlag[] }>(`contracts/${contractId}/risks`, { signal }),

  ndaCheck: (contractId: string, signal?: AbortSignal): Promise<ContractNLICheckResponse> =>
    apiRequest<ContractNLICheckResponse>(`contracts/${contractId}/nda-check`, { signal }),
};

export interface SampleListParams {
  category?: string;
  search?: string;
  limit?: number;
  offset?: number;
}

export const samplesApi = {
  list: (params: SampleListParams = {}, signal?: AbortSignal): Promise<SampleContractListResponse> => {
    const sp = new URLSearchParams();
    if (params.category && params.category !== 'All') sp.set('category', params.category);
    if (params.search?.trim()) sp.set('search', params.search.trim());
    if (params.limit !== undefined) sp.set('limit', String(params.limit));
    if (params.offset !== undefined) sp.set('offset', String(params.offset));
    const qs = sp.toString();
    return apiRequest<SampleContractListResponse>(`contracts/samples${qs ? `?${qs}` : ''}`, { signal });
  },

  detail: (sampleId: string, signal?: AbortSignal): Promise<SampleContractDetail> =>
    apiRequest<SampleContractDetail>(`contracts/samples/${sampleId}`, { signal }),

  analyze: (
    sampleId: string,
    payload: Partial<SampleAnalyzeRequest> = {},
    signal?: AbortSignal
  ): Promise<JobInfo> =>
    apiRequest<JobInfo>(`contracts/samples/${sampleId}/analyze`, {
      method: 'POST',
      body: { user_role: payload.user_role ?? 'Customer', jurisdiction: payload.jurisdiction ?? 'India' },
      signal,
    }),
};

export const jobsApi = {
  get: (jobId: string, signal?: AbortSignal): Promise<JobInfo> =>
    apiRequest<JobInfo>(`jobs/${jobId}`, { signal }),

  list: (signal?: AbortSignal): Promise<{ jobs: JobInfo[] }> =>
    apiRequest<{ jobs: JobInfo[] }>('jobs', { signal }),
};

export const graphApi = {
  get: (contractId: string, signal?: AbortSignal): Promise<GraphSnapshot> =>
    apiRequest<GraphSnapshot>(`graph/${contractId}`, { signal }),
};

export const authApi = {
  /** Exchange username/password for a bearer token. Throws 400 when auth is disabled. */
  login(username: string, password: string): Promise<TokenResponse> {
    const fd = new FormData();
    fd.append('username', username);
    fd.append('password', password);
    return apiRequest<TokenResponse>('auth/token', { method: 'POST', formData: fd, noAuth: true });
  },

  me: (signal?: AbortSignal): Promise<UserInfo> => apiRequest<UserInfo>('auth/me', { signal }),
};
