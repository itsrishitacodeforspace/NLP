import * as React from 'react';
import { ContractWorkspaceNav } from '@/components/layout/contract-workspace-nav';

export default function ContractWorkspaceLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div>
      <ContractWorkspaceNav />
      {children}
    </div>
  );
}
