import { FileText, ExternalLink, BookOpen } from 'lucide-react';
import { ScrollArea } from '@/components/ui/scroll-area';
import type { SourceReference } from '@/lib/mockApi';

interface SourcesPanelProps {
  sources: SourceReference[];
}

export function SourcesPanel({ sources }: SourcesPanelProps) {
  const uniqueSources = sources.filter(
    (source, index, self) => self.findIndex(s => s.id === source.id) === index
  );

  return (
    <div className="flex h-full flex-col border-l border-border bg-card">
      {/* Header */}
      <div className="border-b border-border p-4">
        <div className="flex items-center gap-2">
          <BookOpen className="h-4 w-4 text-primary" />
          <h2 className="font-semibold text-foreground">Sources Referenced</h2>
        </div>
        <p className="mt-1 text-xs text-muted-foreground">
          {uniqueSources.length} source{uniqueSources.length !== 1 ? 's' : ''} this session
        </p>
      </div>

      {/* Sources list */}
      <ScrollArea className="flex-1">
        <div className="p-4 space-y-3">
          {uniqueSources.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <FileText className="h-8 w-8 text-muted-foreground/50" />
              <p className="mt-2 text-sm text-muted-foreground">
                No sources referenced yet
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Sources will appear here as you query
              </p>
            </div>
          ) : (
            uniqueSources.map((source, index) => (
              <div 
                key={source.id}
                className="animate-slide-in-right rounded-lg border border-border bg-source-light/30 p-3"
                style={{ animationDelay: `${index * 50}ms` }}
              >
                <div className="flex items-start gap-2">
                  <FileText className="mt-0.5 h-4 w-4 flex-shrink-0 text-source" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-foreground line-clamp-2">
                      {source.title}
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground line-clamp-1">
                      {source.authority}
                    </p>
                    <div className="mt-2 flex items-center gap-3">
                      <span className="text-xs text-muted-foreground">
                        Accessed: {source.accessedAt}
                      </span>
                      {source.url && (
                        <a
                          href={source.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                        >
                          Open <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </ScrollArea>
    </div>
  );
}
