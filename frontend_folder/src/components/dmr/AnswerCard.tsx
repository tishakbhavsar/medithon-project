import { CheckCircle2, FileText, ExternalLink, Pill } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import type { SuccessResponse } from '@/lib/mockApi';

interface AnswerCardProps {
  response: SuccessResponse;
  timestamp: string;
}

export function AnswerCard({ response, timestamp }: AnswerCardProps) {
  const isClinical = response.inferred_mode === 'clinical';
  // Try to extract coverage metadata from answer lines (backend currently embeds tier/PA in answer)
  const tierLine = response.answer.find(a => /^Tier[:\s]/i.test(a));
  const paLine = response.answer.find(a => /Prior auth[:\s]/i.test(a));
  const tier = tierLine ? tierLine.split(':').slice(1).join(':').trim() : null;
  const priorAuth = paLine ? paLine.split(':').slice(1).join(':').trim() : null;
  
  return (
    <div 
      className={`animate-fade-in rounded-lg border shadow-sm ${
        isClinical 
          ? 'clinical-card border-clinical/30' 
          : 'reimbursement-card border-reimbursement/30'
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-4 p-4 pb-3">
        <div className="flex items-center gap-3">
          <div className={`flex h-8 w-8 items-center justify-center rounded-full ${
            isClinical ? 'bg-clinical/10' : 'bg-reimbursement/10'
          }`}>
            <CheckCircle2 className={`h-4 w-4 ${
              isClinical ? 'text-clinical' : 'text-reimbursement'
            }`} />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <Badge 
                variant="outline" 
                className={`text-xs font-medium ${
                  isClinical 
                    ? 'border-clinical/50 bg-clinical/10 text-clinical-foreground' 
                    : 'border-reimbursement/50 bg-reimbursement/10 text-reimbursement-foreground'
                }`}
              >
                {isClinical ? 'Clinical' : 'Reimbursement'}
              </Badge>
              <Badge variant="secondary" className="text-xs">
                {response.query_type}
              </Badge>
            </div>
          </div>
        </div>
        <span className="text-xs text-muted-foreground">{timestamp}</span>
      </div>

      {/* Drug name */}
      <div className="border-t border-border/50 px-4 py-3">
        <div className="flex items-center gap-2">
          <Pill className={`h-4 w-4 ${isClinical ? 'text-clinical' : 'text-reimbursement'}`} />
          <span className="font-semibold text-foreground">{response.drug}</span>
          <div className="ml-3 flex items-center gap-2">
            {tier && (
              <Badge variant="secondary" className="text-xs">Tier: {tier}</Badge>
            )}
            {priorAuth && (
              <Badge variant={priorAuth.toLowerCase().includes('required') ? 'destructive' : 'outline'} className="text-xs">
                {priorAuth}
              </Badge>
            )}
          </div>
        </div>
      </div>

      {/* Answer content */}
      <div className="border-t border-border/50 px-4 py-3">
        <ul className="space-y-2">
          {response.answer.map((item, index) => (
            <li key={index} className="flex items-start gap-2 text-sm text-foreground">
              <span className={`mt-1.5 h-1.5 w-1.5 flex-shrink-0 rounded-full ${
                isClinical ? 'bg-clinical' : 'bg-reimbursement'
              }`} />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Source citation */}
      <div className="border-t border-border/50 bg-source-light/50 px-4 py-3">
        <div className="flex items-start gap-2">
          <FileText className="mt-0.5 h-4 w-4 flex-shrink-0 text-source" />
          <div className="flex-1">
            <p className="text-sm font-medium text-source">Source</p>
            <p className="text-sm text-muted-foreground">{response.source}</p>
            {response.source_url && (
              <a 
                href={response.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-1 inline-flex items-center gap-1 text-xs text-primary hover:underline"
              >
                View source <ExternalLink className="h-3 w-3" />
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
