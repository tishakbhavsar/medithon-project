import { ShieldX } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import type { RefusalResponse } from '@/lib/mockApi';

interface RefusalCardProps {
  response: RefusalResponse;
  timestamp: string;
}

export function RefusalCard({ response, timestamp }: RefusalCardProps) {
  return (
    <div className="animate-fade-in rounded-lg border border-refusal/30 refusal-card shadow-sm">
      {/* Header */}
      <div className="flex items-start justify-between gap-4 p-4 pb-3">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-refusal/10">
            <ShieldX className="h-4 w-4 text-refusal" />
          </div>
          <Badge 
            variant="outline" 
            className="border-refusal/50 bg-refusal/10 text-xs font-medium text-refusal-foreground"
          >
            Unable to Answer
          </Badge>
        </div>
        <span className="text-xs text-muted-foreground">{timestamp}</span>
      </div>

      {/* Reason */}
      <div className="border-t border-refusal/20 px-4 py-3">
        <p className="text-sm leading-relaxed text-foreground">
          {response.reason}
        </p>
      </div>

      {/* Footer note */}
      <div className="border-t border-refusal/20 bg-refusal-light/50 px-4 py-2">
        <p className="text-xs text-muted-foreground">
          This refusal is a safety feature. The system only provides answers backed by authoritative sources.
        </p>
      </div>
    </div>
  );
}
