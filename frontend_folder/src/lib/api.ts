// Minimal frontend API wrapper to call the local FastAPI backend
import type { SourceReference, ApiResponse } from './mockApi';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

export async function queryApi(query: string): Promise<{ response: ApiResponse; sources: SourceReference[] }> {
  const q = query.trim();

  // Try insurance DB search first
  try {
    const params = new URLSearchParams({ name: q });
    const res = await fetch(`${API_BASE}/api/drugs?${params.toString()}`);
    if (res.ok) {
      const results = await res.json();
      if (Array.isArray(results) && results.length > 0) {
        const first = results[0];
        const lines = [] as string[];
        lines.push(`${first.drug_name} — Category: ${first.category || 'N/A'}`);
        if (first.tier !== null && first.tier !== undefined) lines.push(`Tier: ${first.tier}`);
        lines.push(`Covered: ${first.covered ? 'Yes' : 'No'}`);
        lines.push(`Prior auth: ${first.prior_auth ? 'Required' : 'Not required'}`);

        const response: ApiResponse = {
          status: 'success',
          inferred_mode: 'reimbursement',
          drug: first.drug_name,
          query_type: 'coverage',
          answer: lines,
          source: 'Insurance Database'
        } as ApiResponse;

        const sources: SourceReference[] = [
          {
            id: 'insurance-db',
            title: 'Insurance Database',
            authority: 'Local SQLite DB',
            accessedAt: new Date().toISOString()
          }
        ];

        return { response, sources };
      }
    }
  } catch (e) {
    // ignore and fallback
    console.warn('DB search failed', e);
  }

  // Try knowledge graph node lookup
  try {
    const kg = await fetch(`${API_BASE}/api/kg/nodes`);
    if (kg.ok) {
      const nodes = await kg.json();
      const node = nodes.find((n: any) => (n.id || '').toLowerCase() === q.toLowerCase());
      if (node) {
        const lines = [] as string[];
        lines.push(`${node.id} — ${node.node_type || 'Entity'}`);
        if (node.therapeutic_class) lines.push(`Class: ${node.therapeutic_class}`);
        if (node.mrp_inr) lines.push(`MRP: Rs.${node.mrp_inr}`);

        const response: ApiResponse = {
          status: 'success',
          inferred_mode: 'clinical',
          drug: node.id,
          query_type: 'mechanism',
          answer: lines,
          source: 'Knowledge Graph'
        } as ApiResponse;

        const sources: SourceReference[] = [
          {
            id: 'kg-json',
            title: 'Knowledge Graph (local)',
            authority: 'MediThon KG export',
            accessedAt: new Date().toISOString()
          }
        ];
        return { response, sources };
      }

      // Fuzzy match: find closest node id by Levenshtein similarity
      const normalize = (s: string) => (s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
      const qn = normalize(q);
      let best: { node: any; score: number } | null = null;

      function levenshtein(a: string, b: string) {
        const m = a.length;
        const n = b.length;
        const dp: number[][] = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
        for (let i = 0; i <= m; i++) dp[i][0] = i;
        for (let j = 0; j <= n; j++) dp[0][j] = j;
        for (let i = 1; i <= m; i++) {
          for (let j = 1; j <= n; j++) {
            const cost = a[i - 1] === b[j - 1] ? 0 : 1;
            dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
          }
        }
        return dp[m][n];
      }

      for (const n of nodes) {
        const idn = normalize(n.id || '');
        if (!idn) continue;
        const dist = levenshtein(qn, idn);
        const maxlen = Math.max(qn.length, idn.length) || 1;
        const score = 1 - dist / maxlen; // similarity 0..1
        if (!best || score > best.score) best = { node: n, score };
      }

      if (best && best.score >= 0.7) {
        const node = best.node;
        const lines = [] as string[];
        lines.push(`${node.id} — ${node.node_type || 'Entity'}`);
        if (node.therapeutic_class) lines.push(`Class: ${node.therapeutic_class}`);
        if (node.mrp_inr) lines.push(`MRP: Rs.${node.mrp_inr}`);

        const response: ApiResponse = {
          status: 'success',
          inferred_mode: 'clinical',
          drug: node.id,
          query_type: 'mechanism',
          answer: lines,
          source: `Knowledge Graph (fuzzy match, score=${best.score.toFixed(2)})`
        } as ApiResponse;

        const sources: SourceReference[] = [
          {
            id: 'kg-json',
            title: 'Knowledge Graph (local)',
            authority: 'MediThon KG export',
            accessedAt: new Date().toISOString()
          }
        ];
        return { response, sources };
      }
    }
  } catch (e) {
    console.warn('KG lookup failed', e);
  }

  // Fallback: clarification
  const clarification: ApiResponse = {
    status: 'clarification',
    reason: 'Please specify whether you want clinical details (dosing, mechanism) or reimbursement (coverage, tier).'
  } as ApiResponse;

  return { response: clarification, sources: [] };
}

export async function answerQuery(query: string): Promise<{ response: ApiResponse; sources: SourceReference[] }> {
  // Call the full intelligent query pipeline
  try {
    const res = await fetch(`${API_BASE}/api/answer?query=${encodeURIComponent(query)}`);
    if (res.ok) {
      const data = await res.json();
      
      // Map full_pipeline response to frontend ApiResponse shape
      if (data.status === 'success' && data.answer) {
        // Determine mode based on intent
        let mode: 'clinical' | 'reimbursement' = 'clinical';
        if (data.intent && ['coverage', 'pricing'].includes(data.intent)) {
          mode = 'reimbursement';
        }
        
        const apiResponse: ApiResponse = {
          status: 'success',
          inferred_mode: mode,
          drug: data.query,
          query_type: data.intent || 'general',
          answer: [data.answer],
          source: data.sources?.join(', ') || 'Full Pipeline'
        } as ApiResponse;
        
        const sources: SourceReference[] = (data.sources || []).map((src: string) => ({
          id: `source-${src.toLowerCase()}`,
          title: src,
          authority: src === 'Gemini LLM' ? 'AI-Powered Synthesis' : 'MediThon Data',
          accessedAt: new Date().toISOString()
        }));
        
        // Add data stats to sources
        if (data.data_retrieved) {
          const stats = data.data_retrieved;
          if (stats.kg_nodes > 0 || stats.db_coverage > 0) {
            sources.push({
              id: 'data-stats',
              title: `Retrieved Data (KG: ${stats.kg_nodes} nodes, Insurance: ${stats.db_coverage} coverage records)`,
              authority: 'Multi-source retrieval',
              accessedAt: new Date().toISOString()
            });
          }
        }
        
        return { response: apiResponse, sources };
      } else if (data.error) {
        const clarification: ApiResponse = {
          status: 'clarification',
          reason: data.error
        } as ApiResponse;
        return { response: clarification, sources: [] };
      }
    }
  } catch (e) {
    console.warn('Answer endpoint failed', e);
  }

  // Fallback: clarification
  const clarification: ApiResponse = {
    status: 'clarification',
    reason: 'I couldn\'t find information for that query. Please try asking about:\n• Drug names (e.g., "Metformin", "Aspirin")\n• Coverage details (e.g., "Is insulin covered?")\n• Insurance plans or reimbursement'
  } as ApiResponse;

  return { response: clarification, sources: [] };
}
