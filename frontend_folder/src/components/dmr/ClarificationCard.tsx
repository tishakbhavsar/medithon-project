import { HelpCircle } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import type { ClarificationResponse } from '@/lib/mockApi';

interface ClarificationCardProps {
  response: ClarificationResponse;
  timestamp: string;
}

export function ClarificationCard({ response, timestamp }: ClarificationCardProps) {
  return (
    <div className="animate-fade-in rounded-lg border border-clarification/30 clarification-card shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 p-4 pb-3">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-clarification/10">
            <HelpCircle className="h-4 w-4 text-clarification" />
          </div>
          <Badge 
            variant="outline" 
            className="border-clarification/50 bg-clarification/10 text-xs font-medium text-clarification-foreground"
          >
            Clarification Needed
          </Badge>
        </div>
        <span className="text-xs text-muted-foreground">{timestamp}</span>
      </div>

      {/* Reason */}
      <div className="border-t border-clarification/20 px-4 py-3">
        <p className="text-sm leading-relaxed text-foreground">
          {response.reason}
        </p>
      </div>

      {/* Suggestions */}
      <div className="border-t border-clarification/20 bg-clarification-light/50 px-4 py-3">
        <p className="text-xs font-medium text-muted-foreground mb-2">Try queries like:</p>
        <div className="flex flex-wrap gap-2">
          {['Ceftriaxone dosing', 'Mechanism of action', 'PM-JAY coverage'].map((example) => (
            <span 
              key={example}
              className="inline-flex items-center rounded-md bg-background px-2 py-1 text-xs font-medium text-foreground ring-1 ring-inset ring-border"
            >
              {example}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
