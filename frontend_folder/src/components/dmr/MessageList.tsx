import { useRef, useEffect } from 'react';
import { ScrollArea } from '@/components/ui/scroll-area';
import { QueryCard } from './QueryCard';
import { AnswerCard } from './AnswerCard';
import { RefusalCard } from './RefusalCard';
import { ClarificationCard } from './ClarificationCard';
import type { ApiResponse } from '@/lib/mockApi';

export interface Message {
  id: string;
  type: 'query' | 'response';
  content: string | ApiResponse;
  timestamp: string;
}

interface MessageListProps {
  messages: Message[];
}

export function MessageList({ messages }: MessageListProps) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit',
      hour12: true 
    });
  };

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center p-8">
        <div className="max-w-md text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
            <svg
              className="h-8 w-8 text-primary"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M9.879 7.519c1.171-1.025 3.071-1.025 4.242 0 1.172 1.025 1.172 2.687 0 3.712-.203.179-.43.326-.67.442-.745.361-1.45.999-1.45 1.827v.75M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9 5.25h.008v.008H12v-.008z"
              />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-foreground">
            How can I help you today?
          </h3>
          <p className="mt-2 text-sm text-muted-foreground">
            Ask about drug dosing, mechanisms, contraindications, or reimbursement coverage.
          </p>
          <div className="mt-6 space-y-2">
            <p className="text-xs font-medium text-muted-foreground">Example queries:</p>
            <div className="flex flex-wrap justify-center gap-2">
              {[
                'What is the dose of Ceftriaxone?',
                'Mechanism of action of cephalosporins',
                'Is Ceftriaxone covered under PM-JAY?',
              ].map((example) => (
                <span
                  key={example}
                  className="inline-flex items-center rounded-full bg-secondary px-3 py-1.5 text-xs text-secondary-foreground"
                >
                  {example}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <ScrollArea className="flex-1">
      <div className="space-y-4 p-4">
        {messages.map((message) => {
          const time = formatTimestamp(message.timestamp);
          
          if (message.type === 'query') {
            return (
              <QueryCard
                key={message.id}
                query={message.content as string}
                timestamp={time}
              />
            );
          }

          const response = message.content as ApiResponse;
          
          if (response.status === 'success') {
            return (
              <AnswerCard
                key={message.id}
                response={response}
                timestamp={time}
              />
            );
          }

          if (response.status === 'refusal') {
            return (
              <RefusalCard
                key={message.id}
                response={response}
                timestamp={time}
              />
            );
          }

          if (response.status === 'clarification') {
            return (
              <ClarificationCard
                key={message.id}
                response={response}
                timestamp={time}
              />
            );
          }

          return null;
        })}
        <div ref={endRef} />
      </div>
    </ScrollArea>
  );
}
