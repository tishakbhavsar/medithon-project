import { Activity } from 'lucide-react';

export function Header() {
  return (
    <header className="border-b border-border bg-card px-6 py-4">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
          <Activity className="h-5 w-5 text-primary-foreground" />
        </div>
        <div>
          <h1 className="text-xl font-semibold text-foreground">
            Digital Medical Representative
          </h1>
          <p className="text-sm text-muted-foreground">
            Evidence-based drug information for healthcare professionals
          </p>
        </div>
      </div>
    </header>
  );
}
