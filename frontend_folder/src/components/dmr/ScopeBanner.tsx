import { User, Building2 } from 'lucide-react';

export function ScopeBanner() {
  return (
    <div className="border-b border-border bg-secondary/50 px-6 py-2">
      <div className="flex items-center gap-6 text-sm">
        <span className="font-medium text-muted-foreground">Current Scope:</span>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <User className="h-4 w-4 text-primary" />
            <span className="font-medium text-foreground">Adult</span>
          </div>
          <div className="h-4 w-px bg-border" />
          <div className="flex items-center gap-1.5">
            <Building2 className="h-4 w-4 text-primary" />
            <span className="font-medium text-foreground">Inpatient</span>
          </div>
        </div>
      </div>
    </div>
  );
}
