import { User } from 'lucide-react';

interface QueryCardProps {
  query: string;
  timestamp: string;
}

export function QueryCard({ query, timestamp }: QueryCardProps) {
  return (
    <div className="animate-fade-in flex items-start gap-3 rounded-lg bg-secondary/50 p-4">
      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary/10">
        <User className="h-4 w-4 text-primary" />
      </div>
      <div className="flex-1">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-muted-foreground">Your Query</span>
          <span className="text-xs text-muted-foreground">{timestamp}</span>
        </div>
        <p className="mt-1 text-sm text-foreground">{query}</p>
      </div>
    </div>
  );
}
