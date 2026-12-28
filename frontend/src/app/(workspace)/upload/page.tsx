import { DropZone } from '@/components/contracts/drop-zone';
import { PageTitle } from '@/components/editorial';
import { Disclaimer } from '@/components/layout/disclaimer';

export default function UploadPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageTitle
        kicker="Intake"
        title="Upload a contract"
        meta="Submit a PDF, DOCX, TXT, or Markdown agreement to run the full analysis pipeline."
      />
      <DropZone />
      <Disclaimer />
    </div>
  );
}
