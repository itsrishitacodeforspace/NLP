'use client';

import * as React from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { FileText, Loader2, UploadCloud, X } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { useToast } from '@/components/layout/toast';
import { contractsApi } from '@/lib/api';
import { errorMessage } from '@/lib/api/errors';
import { ACCEPTED_EXTENSIONS, CONTRACT_TYPES, PARTY_SIDES, fileExtensionLabel, hasAcceptedExtension } from '@/lib/constants';
import { cn } from '@/lib/utils';
import type { ContractType, PartySide } from '@/types';

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export function DropZone() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { push } = useToast();
  const inputRef = React.useRef<HTMLInputElement>(null);

  const [file, setFile] = React.useState<File | null>(null);
  const [dragOver, setDragOver] = React.useState(false);
  const [rejectReason, setRejectReason] = React.useState<string | null>(null);
  const [contractType, setContractType] = React.useState<ContractType>('Other');
  const [userRole, setUserRole] = React.useState<PartySide>('Customer');

  const accept = (f: File) => {
    setFile(null);
    setRejectReason(null);
    if (!hasAcceptedExtension(f.name)) {
      setRejectReason(
        `Unsupported file type${fileExtensionLabel(f.name) ? ` (${fileExtensionLabel(f.name)})` : ''}. Accepted: ${ACCEPTED_EXTENSIONS.join(', ')}.`
      );
      return;
    }
    if (f.size === 0) {
      setRejectReason('The file is empty.');
      return;
    }
    // Pre-check against the backend cap (default 25 MB, max_upload_mb) to fail
    // early with a clear message instead of a 413 mid-upload.
    if (f.size > 25 * 1024 * 1024) {
      setRejectReason(`File is ${formatBytes(f.size)} — the backend limit is 25 MB.`);
      return;
    }
    setFile(f);
  };

  const upload = useMutation({
    mutationFn: () => contractsApi.upload({ file: file as File, contractType, userRole }),
    onSuccess: (job) => {
      void queryClient.invalidateQueries({ queryKey: ['recent-contracts'] });
      push('success', 'Upload accepted — analysis started.');
      router.push(`/jobs/${job.job_id}`);
    },
    onError: (e: unknown) => {
      push('error', errorMessage(e));
    },
  });

  const canSubmit = file !== null && !upload.isPending;

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) accept(dropped);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload a contract</CardTitle>
        <CardDescription>
          PDF, DOCX, TXT or Markdown. Parsed, segmented and risk-scored in the background —
          you are taken to a live progress view the moment it is accepted.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          role="button"
          tabIndex={0}
          aria-label="Choose a contract file"
          onClick={() => inputRef.current?.click()}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click();
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={cn(
            'flex cursor-pointer flex-col items-center justify-center gap-2 border border-dashed px-6 py-10 text-center transition-colors',
            dragOver ? 'border-primary bg-primary/5' : 'border-border hover:bg-muted/40',
            rejectReason && 'border-destructive/50'
          )}
        >
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_EXTENSIONS.join(',')}
            className="hidden"
            onChange={(e) => {
              const picked = e.target.files?.[0];
              if (picked) accept(picked);
              e.target.value = '';
            }}
          />
          <UploadCloud className="h-8 w-8 text-muted-foreground" aria-hidden />
          {file ? (
            <div className="flex items-center gap-2 text-sm">
              <FileText className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
              <span className="max-w-[280px] truncate font-medium">{file.name}</span>
              <span className="text-muted-foreground">· {formatBytes(file.size)}</span>
              <button
                type="button"
                aria-label="Remove file"
                className="rounded p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                onClick={(e) => {
                  e.stopPropagation();
                  setFile(null);
                  setRejectReason(null);
                }}
              >
                <X className="h-4 w-4" aria-hidden />
              </button>
            </div>
          ) : (
            <>
              <p className="text-sm font-medium">Drop a file here, or click to browse</p>
              <p className="text-xs text-muted-foreground">
                Accepted: {ACCEPTED_EXTENSIONS.join(', ')}
              </p>
            </>
          )}
        </div>

        {rejectReason ? (
          <p className="text-sm text-destructive">{rejectReason}</p>
        ) : null}

        <div className="border-t border-border pt-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span className="font-medium text-foreground">Or select a sample contract:</span>
            <Link
              href="/corpus"
              className="font-mono text-[11px] text-primary underline underline-offset-4 hover:opacity-80"
            >
              Browse all 240 synthetic contracts →
            </Link>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className="rounded-sm border border-border bg-muted/40 px-2.5 py-1 text-xs transition-colors hover:border-primary hover:bg-primary/5 hover:text-primary"
              onClick={() => {
                const sampleText = [
                  'MASTER SERVICES AGREEMENT',
                  '',
                  'This Master Services Agreement is entered into between DTwelve Accommodations Private Limited (CIN: U63040MH2019PTC123456) ("Provider") and Bluepeak Technologies Limited (CIN: L72200KA2015PLC098765) ("Customer").',
                  '',
                  '1. Services and Deliverables',
                  'Provider shall perform software engineering and support services in accordance with mutually agreed statements of work.',
                  '',
                  '2. Term and Automatic Renewal',
                  'This Agreement commences for an initial term of 2 years and shall automatically renew for successive 1 year periods unless Customer gives written notice at least 60 days prior to expiration.',
                  '',
                  '3. Payment and Withholding Taxes',
                  'Customer shall pay undisputed invoices within 30 days of receipt. All payments are subject to tax deduction at source under Section 194J of the Income-tax Act, 1961 and applicable GST (GSTIN: 29KKKKK0123K1Z6).',
                  '',
                  '4. Indemnification',
                  'Provider shall indemnify, defend, and hold harmless Customer against all third-party intellectual property and breach claims arising from the Services, subject to Section 124 of the Indian Contract Act, 1872.',
                  '',
                  '5. Limitation of Liability',
                  'Provider shall bear unlimited liability for all direct, indirect, incidental, and consequential damages under this Agreement.',
                  '',
                  '6. Governing Law and Arbitration',
                  'This Agreement shall be governed by the laws of India, as interpreted in Bharat Aluminium Co. v. Kaiser Aluminium Technical Services Inc. The seat of arbitration shall be Singapore and the venue shall be Mumbai.',
                ].join('\n');
                const sampleFile = new File([sampleText], 'sample_msa_singapore_seat.txt', { type: 'text/plain' });
                accept(sampleFile);
                setContractType('MSA');
                setUserRole('Customer');
              }}
            >
              MSA (Singapore Seat & Uncapped Risk)
            </button>
            <button
              type="button"
              className="rounded-sm border border-border bg-muted/40 px-2.5 py-1 text-xs transition-colors hover:border-primary hover:bg-primary/5 hover:text-primary"
              onClick={() => {
                const sampleText = [
                  'EXECUTIVE EMPLOYMENT AGREEMENT',
                  '',
                  'This Agreement is entered into between Aura Cloud Systems Private Limited ("Company") and Siddharth Chawla ("Executive").',
                  '',
                  '1. Role and Duties',
                  'Executive shall serve as Vice President of Engineering and devote full working time to Company business.',
                  '',
                  '2. Intellectual Property',
                  'All inventions, source code, and works created during employment shall constitute work made for hire under Section 17 of the Copyright Act, 1957.',
                  '',
                  '3. Non-Compete Restraint of Trade',
                  'For a period of 2 years following termination of employment, Executive shall not directly or indirectly work for, advise, or establish any competing software business anywhere in India, notwithstanding Section 27 of the Indian Contract Act, 1872.',
                  '',
                  '4. Confidentiality',
                  'Executive shall hold all proprietary algorithms and trade secrets in strict confidence for 5 years post-termination.',
                  '',
                  '5. Jurisdiction',
                  'The courts at Mumbai, Maharashtra shall have exclusive jurisdiction over disputes arising hereunder.',
                ].join('\n');
                const sampleFile = new File([sampleText], 'sample_employment_section27.txt', { type: 'text/plain' });
                accept(sampleFile);
                setContractType('Employment');
                setUserRole('Employer');
              }}
            >
              Employment (§27 Non-Compete)
            </button>
            <button
              type="button"
              className="rounded-sm border border-border bg-muted/40 px-2.5 py-1 text-xs transition-colors hover:border-primary hover:bg-primary/5 hover:text-primary"
              onClick={() => {
                const sampleText = [
                  'CLOUD PLATFORM & SAAS SERVICES AGREEMENT',
                  '',
                  'Entered into between Nexus InfoTech Private Limited ("Vendor") and Paramount FinTech Services Ltd ("Client").',
                  '',
                  '1. Platform SLA',
                  'Vendor shall maintain 99.9% monthly uptime availability and issue SLA service credits for downtime.',
                  '',
                  '2. Data Protection (DPDP Act 2023)',
                  'Both parties covenant to comply strictly with the Digital Personal Data Protection Act, 2023. Vendor acts solely as a Data Processor and maintains ISO 27001 safeguards.',
                  '',
                  '3. Security Breach Notification',
                  'Vendor shall notify Client in writing within 24 hours of confirming any personal data breach.',
                  '',
                  '4. Liability Cap and Stamp Duty',
                  'Vendor aggregate liability is capped at total fees paid in the preceding 12 months. This instrument is stamped in compliance with the Karnataka Stamp Act, 1957.',
                ].join('\n');
                const sampleFile = new File([sampleText], 'sample_saas_dpdp_act.txt', { type: 'text/plain' });
                accept(sampleFile);
                setContractType('Service');
                setUserRole('Customer');
              }}
            >
              SaaS Service (DPDP Act 2023)
            </button>
            <button
              type="button"
              className="rounded-sm border border-border bg-muted/40 px-2.5 py-1 text-xs transition-colors hover:border-primary hover:bg-primary/5 hover:text-primary"
              onClick={() => {
                const sampleText = [
                  'MUTUAL NON-DISCLOSURE AGREEMENT',
                  '',
                  'This Mutual Non-Disclosure Agreement is made between Vertex AI Solutions Pvt Ltd ("Disclosing Party") and Zenith Capital Advisory LLP ("Receiving Party").',
                  '',
                  '1. Definition of Confidential Information',
                  'Confidential Information includes technical documentation, source code, pricing models, and non-public business plans, even if disclosed orally without written marking.',
                  '',
                  '2. Exclusions and Reverse Engineering',
                  'Obligations exclude information that becomes publicly available without breach. Receiving Party shall not reverse engineer, decompile, or disassemble any software prototypes shared hereunder.',
                  '',
                  '3. Permitted Disclosures and Standard of Care',
                  'Receiving Party may disclose Confidential Information only to employees and legal advisors bound by written confidentiality obligations on a need-to-know basis, exercising at least reasonable care.',
                  '',
                  '4. Return or Destruction and Survival',
                  'Upon written request, Receiving Party shall promptly return or destroy all Confidential Information. Confidentiality obligations survive termination for 3 years. Nothing herein creates an obligation to enter into a business relationship or grants any IP license.',
                  '',
                  '5. Governing Law',
                  'Governed by the laws of India with courts of Bengaluru holding jurisdiction.',
                ].join('\n');
                const sampleFile = new File([sampleText], 'sample_mutual_nda_contractnli.txt', { type: 'text/plain' });
                accept(sampleFile);
                setContractType('NDA');
                setUserRole('Neutral');
              }}
            >
              Mutual NDA (ContractNLI Audit)
            </button>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="contract-type">Contract type</Label>
            <select
              id="contract-type"
              value={contractType}
              onChange={(e) => setContractType(e.target.value as ContractType)}
              className="flex h-9 w-full border border-input bg-background px-3 py-1 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {CONTRACT_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="user-role">Your side</Label>
            <select
              id="user-role"
              value={userRole}
              onChange={(e) => setUserRole(e.target.value as PartySide)}
              className="flex h-9 w-full border border-input bg-background px-3 py-1 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {PARTY_SIDES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <Button
            onClick={() => {
              if (canSubmit) upload.mutate();
            }}
            disabled={!canSubmit}
          >
            {upload.isPending ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
            {upload.isPending ? 'Uploading…' : 'Analyze'}
          </Button>
          {upload.isPending ? (
            <span className="text-sm text-muted-foreground">Uploading…</span>
          ) : null}
        </div>

        {upload.isError ? <p className="text-sm text-destructive">{errorMessage(upload.error)}</p> : null}
      </CardContent>
    </Card>
  );
}
