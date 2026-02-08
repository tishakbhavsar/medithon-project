import { Loader2 } from 'lucide-react';

export function LoadingCard() {
  return (
    <div className="animate-fade-in rounded-lg border border-border bg-card p-4 shadow-sm">
      <div className="flex items-center gap-3">
        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10">
          <Loader2 className="h-4 w-4 animate-spin text-primary" />
        </div>
        <div className="space-y-2">
          <div className="h-3 w-32 animate-pulse rounded bg-muted" />
          <div className="h-3 w-48 animate-pulse rounded bg-muted" />
        </div>
      </div>
    </div>
  );
}
