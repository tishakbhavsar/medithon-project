import { useState, useCallback } from 'react';
import { 
  Header, 
  ScopeBanner, 
  ChatInput, 
  MessageList, 
  SourcesPanel,
  LoadingCard,
  type Message 
} from '@/components/dmr';
import { type SourceReference } from '@/lib/mockApi';
import { queryApi, answerQuery } from '@/lib/api';
import { PanelRightClose, PanelRight } from 'lucide-react';
import { Button } from '@/components/ui/button';

const Index = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [sources, setSources] = useState<SourceReference[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showSources, setShowSources] = useState(true);

  const handleSubmit = useCallback(async (query: string) => {
    const queryId = `query-${Date.now()}`;
    const queryMessage: Message = {
      id: queryId,
      type: 'query',
      content: query,
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, queryMessage]);
    setIsLoading(true);

    try {
      // Use the full Gemini-powered pipeline as primary handler
      const result = await answerQuery(query);
      
      const responseMessage: Message = {
        id: `response-${Date.now()}`,
        type: 'response',
        content: result.response,
        timestamp: new Date().toISOString(),
      };

      setMessages(prev => [...prev, responseMessage]);
      setSources(prev => [...prev, ...result.sources]);
    } catch (error) {
      console.error('Query Error:', error);
      // Handle error appropriately
    } finally {
      setIsLoading(false);
    }
  }, []);

  return (
    <div className="flex h-screen flex-col bg-background">
      {/* Header */}
      <Header />

      {/* Scope Banner */}
      <ScopeBanner />

      {/* Main Content */}
      <div className="flex flex-1 overflow-hidden">
        {/* Messages Area */}
        <div className="flex flex-1 flex-col">
          <MessageList messages={messages} />
          
          {/* Loading indicator */}
          {isLoading && (
            <div className="px-4 pb-2">
              <LoadingCard />
            </div>
          )}

          {/* Chat Input */}
          <ChatInput onSubmit={handleSubmit} isLoading={isLoading} />
        </div>

        {/* Sources Panel Toggle (Mobile) */}
        <Button
          variant="ghost"
          size="icon"
          className="fixed bottom-24 right-4 z-10 h-10 w-10 rounded-full bg-primary text-primary-foreground shadow-lg md:hidden"
          onClick={() => setShowSources(!showSources)}
        >
          {showSources ? (
            <PanelRightClose className="h-5 w-5" />
          ) : (
            <PanelRight className="h-5 w-5" />
          )}
        </Button>

        {/* Sources Panel */}
        <div 
          className={`w-80 flex-shrink-0 transition-all duration-300 ${
            showSources ? 'translate-x-0' : 'translate-x-full'
          } fixed right-0 top-[calc(4rem+2.5rem)] bottom-0 z-20 md:relative md:top-0 md:translate-x-0`}
        >
          <SourcesPanel sources={sources} />
        </div>

        {/* Desktop toggle */}
        <Button
          variant="ghost"
          size="icon"
          className="absolute right-80 top-1/2 z-10 hidden h-8 w-8 -translate-y-1/2 rounded-full border border-border bg-card shadow-sm md:flex"
          onClick={() => setShowSources(!showSources)}
        >
          {showSources ? (
            <PanelRightClose className="h-4 w-4" />
          ) : (
            <PanelRight className="h-4 w-4" />
          )}
        </Button>
      </div>
    </div>
  );
};

export default Index;
