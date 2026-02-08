// Mock API for Digital Medical Representative
// Simulates backend responses for hackathon demo

export type ResponseStatus = 'success' | 'refusal' | 'clarification';
export type InferredMode = 'clinical' | 'reimbursement';
export type QueryType = 'dosing' | 'indication' | 'contraindication' | 'mechanism' | 'coverage' | 'eligibility';

export interface SuccessResponse {
  status: 'success';
  inferred_mode: InferredMode;
  drug: string;
  query_type: QueryType;
  answer: string[];
  source: string;
  source_url?: string;
}

export interface RefusalResponse {
  status: 'refusal';
  reason: string;
}

export interface ClarificationResponse {
  status: 'clarification';
  reason: string;
}

export type ApiResponse = SuccessResponse | RefusalResponse | ClarificationResponse;

// Source registry for the sidebar
export interface SourceReference {
  id: string;
  title: string;
  authority: string;
  url?: string;
  accessedAt: string;
}

const MOCK_SOURCES: Record<string, SourceReference> = {
  'ncdc-guidelines': {
    id: 'ncdc-guidelines',
    title: 'National Treatment Guidelines for Antimicrobial Use in Infectious Diseases',
    authority: 'National Centre for Disease Control (NCDC), MoHFW India',
    url: 'https://ncdc.gov.in/WriteReadData/l892s/File645.pdf',
    accessedAt: '2024-01-15',
  },
  'pmjay-policy': {
    id: 'pmjay-policy',
    title: 'Ayushman Bharat PM-JAY Health Benefit Packages',
    authority: 'National Health Authority, Government of India',
    url: 'https://pmjay.gov.in/',
    accessedAt: '2024-01-10',
  },
  'dailymed-ceftriaxone': {
    id: 'dailymed-ceftriaxone',
    title: 'Ceftriaxone Drug Label',
    authority: 'DailyMed (NIH/NLM)',
    url: 'https://dailymed.nlm.nih.gov/',
    accessedAt: '2024-01-12',
  },
  'aiims-protocol': {
    id: 'aiims-protocol',
    title: 'AIIMS Hospital Antibiotic Policy',
    authority: 'All India Institute of Medical Sciences',
    accessedAt: '2024-01-08',
  },
};

// Simulated delay to mimic network latency
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export async function mockApi(query: string): Promise<{ response: ApiResponse; sources: SourceReference[] }> {
  await delay(800 + Math.random() * 400); // 800-1200ms delay
  
  const lowerQuery = query.toLowerCase();
  
  // Clinical: Dosing queries
  if (lowerQuery.includes('dose') || lowerQuery.includes('dosing') || lowerQuery.includes('dosage')) {
    if (lowerQuery.includes('ceftriaxone') || lowerQuery.includes('cef')) {
      return {
        response: {
          status: 'success',
          inferred_mode: 'clinical',
          drug: 'Ceftriaxone',
          query_type: 'dosing',
          answer: [
            '1–2 g IV once daily (adult inpatient)',
            'Maximum: 4 g/day in severe infections',
            'Duration: As per clinical response, typically 7–14 days',
          ],
          source: 'National Treatment Guidelines for Antimicrobial Use (MoHFW)',
          source_url: 'https://ncdc.gov.in/',
        },
        sources: [MOCK_SOURCES['ncdc-guidelines']],
      };
    }
    if (lowerQuery.includes('amoxicillin')) {
      return {
        response: {
          status: 'success',
          inferred_mode: 'clinical',
          drug: 'Amoxicillin',
          query_type: 'dosing',
          answer: [
            '500 mg–1 g IV/oral every 8 hours (adult inpatient)',
            'Higher doses (1 g every 6–8 hours) for severe infections',
          ],
          source: 'AIIMS Hospital Antibiotic Policy',
        },
        sources: [MOCK_SOURCES['aiims-protocol']],
      };
    }
  }
  
  // Clinical: Mechanism of action
  if (lowerQuery.includes('mechanism') || lowerQuery.includes('how does') || lowerQuery.includes('moa')) {
    if (lowerQuery.includes('ceftriaxone') || lowerQuery.includes('cephalosporin')) {
      return {
        response: {
          status: 'success',
          inferred_mode: 'clinical',
          drug: 'Ceftriaxone',
          query_type: 'mechanism',
          answer: [
            'Third-generation cephalosporin antibiotic',
            'Inhibits bacterial cell wall synthesis by binding to penicillin-binding proteins (PBPs)',
            'Bactericidal activity against susceptible Gram-positive and Gram-negative organisms',
          ],
          source: 'DailyMed Drug Label (NIH/NLM)',
          source_url: 'https://dailymed.nlm.nih.gov/',
        },
        sources: [MOCK_SOURCES['dailymed-ceftriaxone']],
      };
    }
  }
  
  // Clinical: Contraindications
  if (lowerQuery.includes('contraindic') || lowerQuery.includes('not use') || lowerQuery.includes('avoid')) {
    if (lowerQuery.includes('ceftriaxone')) {
      return {
        response: {
          status: 'success',
          inferred_mode: 'clinical',
          drug: 'Ceftriaxone',
          query_type: 'contraindication',
          answer: [
            'Known hypersensitivity to cephalosporins or penicillins',
            'Neonates (<28 days) receiving calcium-containing IV solutions',
            'Hyperbilirubinemic neonates (risk of bilirubin encephalopathy)',
          ],
          source: 'National Treatment Guidelines for Antimicrobial Use (MoHFW)',
        },
        sources: [MOCK_SOURCES['ncdc-guidelines'], MOCK_SOURCES['dailymed-ceftriaxone']],
      };
    }
  }
  
  // Reimbursement: Coverage queries
  if (lowerQuery.includes('cover') || lowerQuery.includes('reimburse') || lowerQuery.includes('pmjay') || lowerQuery.includes('insurance')) {
    if (lowerQuery.includes('ceftriaxone') || lowerQuery.includes('antibiotic')) {
      return {
        response: {
          status: 'success',
          inferred_mode: 'reimbursement',
          drug: 'Ceftriaxone',
          query_type: 'coverage',
          answer: [
            'Covered under PM-JAY for inpatient treatment of eligible conditions',
            'Included in National List of Essential Medicines (NLEM)',
            'Coverage limited to approved Health Benefit Packages (HBP)',
            'Prior authorization not typically required for first-line antibiotics',
          ],
          source: 'Ayushman Bharat PM-JAY Health Benefit Packages',
          source_url: 'https://pmjay.gov.in/',
        },
        sources: [MOCK_SOURCES['pmjay-policy']],
      };
    }
  }
  
  // Refusal: Best drug / comparison queries
  if (lowerQuery.includes('best') || lowerQuery.includes('better') || lowerQuery.includes('recommend') || lowerQuery.includes('compare')) {
    return {
      response: {
        status: 'refusal',
        reason: 'This system does not compare drugs or recommend "best" therapies. Such decisions require patient-specific clinical judgment. Please consult clinical guidelines or a specialist for comparative assessments.',
      },
      sources: [],
    };
  }
  
  // Refusal: Patient-specific
  if (lowerQuery.includes('my patient') || lowerQuery.includes('should i give') || lowerQuery.includes('prescribe')) {
    return {
      response: {
        status: 'refusal',
        reason: 'This system does not provide patient-specific recommendations. Clinical decisions must be made by qualified healthcare professionals based on individual patient assessment.',
      },
      sources: [],
    };
  }
  
  // Refusal: Pediatric (out of scope)
  if (lowerQuery.includes('pediatric') || lowerQuery.includes('child') || lowerQuery.includes('infant') || lowerQuery.includes('neonate')) {
    return {
      response: {
        status: 'refusal',
        reason: 'Pediatric dosing is outside the current scope of this system (Adult Inpatient only). Please refer to pediatric-specific guidelines.',
      },
      sources: [],
    };
  }
  
  // Clarification: Ambiguous queries
  if (lowerQuery.length < 15 || (!lowerQuery.includes('dose') && !lowerQuery.includes('cover') && !lowerQuery.includes('mechanism') && !lowerQuery.includes('contraindic'))) {
    // Check if it's just a drug name
    if (lowerQuery.includes('ceftriaxone') || lowerQuery.includes('amoxicillin') || lowerQuery.includes('azithromycin')) {
      return {
        response: {
          status: 'clarification',
          reason: 'Please specify what information you need about this drug. For example: dosing, mechanism of action, contraindications, or reimbursement coverage.',
        },
        sources: [],
      };
    }
    
    return {
      response: {
        status: 'clarification',
        reason: 'Query intent is unclear. Please specify whether you need clinical information (dosing, indications, mechanism) or reimbursement information (coverage, eligibility).',
      },
      sources: [],
    };
  }
  
  // Default refusal for unrecognized queries
  return {
    response: {
      status: 'refusal',
      reason: 'No authoritative evidence found within supported scope. This query may relate to a drug or topic not yet indexed in the system.',
    },
    sources: [],
  };
}
