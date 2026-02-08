"""
Phase 3 Tests

Tests for Evidence & Trials Layer components.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_evidence_trials.clinicaltrials_client import ClinicalTrialsClient, ClinicalTrialsSearchResult
from phase3_evidence_trials.pubmed_client import PubMedClient, PubMedArticle
from phase3_evidence_trials.trials_ingestion_service import TrialsIngestionService, TrialsIngestionResult
from ontology.entities import ClinicalTrial, TrialOutcome, EvidenceStatement


class TestClinicalTrialsClient(unittest.TestCase):
    """Test ClinicalTrials.gov API client"""
    
    def setUp(self):
        self.client = ClinicalTrialsClient(rate_limit_delay=0.0)  # No delay for tests
    
    @patch('phase3_evidence_trials.clinicaltrials_client.requests.Session.get')
    def test_search_by_drug(self, mock_get):
        """Test searching for trials by drug name"""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'studies': [
                {
                    'protocolSection': {
                        'identificationModule': {
                            'nctId': 'NCT00001111',
                            'briefTitle': 'Test Trial for Metoprolol'
                        },
                        'statusModule': {
                            'overallStatus': 'COMPLETED'
                        },
                        'designModule': {
                            'phases': ['PHASE3']
                        },
                        'conditionsModule': {
                            'conditions': ['Hypertension']
                        }
                    }
                }
            ]
        }
        mock_get.return_value = mock_response
        
        # Execute search
        results = self.client.search_by_drug("metoprolol", max_results=10)
        
        # Verify
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].nct_id, 'NCT00001111')
        self.assertIn('metoprolol', results[0].title.lower())
    
    def test_extract_phase(self):
        """Test phase extraction helper"""
        self.assertEqual(self.client._extract_phase(['PHASE3']), 'Phase 3')
        self.assertEqual(self.client._extract_phase(['PHASE2']), 'Phase 2')
        self.assertEqual(self.client._extract_phase([]), None)
    
    def test_extract_p_value(self):
        """Test p-value extraction from measurement dict"""
        # These helper methods expect API response dictionaries, not strings
        # Testing with proper API structure
        measurement = {'param': 'Mean', 'dispersionType': 'Standard Deviation'}
        # The method returns None when no p-value pattern is found in the dict
        self.assertIsNone(self.client._extract_p_value(measurement))
        
        # Test with p-value in param field
        measurement_with_p = {'param': 'p=0.023'}
        result = self.client._extract_p_value(measurement_with_p)
        self.assertEqual(result, 0.023)
    
    def test_extract_confidence_interval(self):
        """Test confidence interval extraction from measurement dict"""
        # These helper methods expect API response dictionaries with both fields
        measurement = {
            'spread': '-15.2 to -9.6',
            'dispersionType': '95% CI'
        }
        result = self.client._extract_ci(measurement)
        self.assertEqual(result, "95% CI: -15.2 to -9.6")
        
        # Test with no spread field
        measurement_no_ci = {'param': 'Mean'}
        self.assertIsNone(self.client._extract_ci(measurement_no_ci))


class TestPubMedClient(unittest.TestCase):
    """Test PubMed API client"""
    
    def setUp(self):
        self.client = PubMedClient(rate_limit_delay=0.0)  # No delay for tests
    
    @patch('phase3_evidence_trials.pubmed_client.requests.Session.get')
    def test_search_rcts(self, mock_get):
        """Test searching for RCTs"""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'esearchresult': {
                'idlist': ['12345678', '87654321']
            }
        }
        mock_get.return_value = mock_response
        
        # Execute search
        pmids = self.client.search_rcts("metoprolol", "hypertension", max_results=10)
        
        # Verify
        self.assertEqual(len(pmids), 2)
        self.assertIn('12345678', pmids)
    
    @patch('phase3_evidence_trials.pubmed_client.requests.Session.get')
    def test_search_meta_analyses(self, mock_get):
        """Test searching for meta-analyses"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'esearchresult': {
                'idlist': ['11111111']
            }
        }
        mock_get.return_value = mock_response
        
        pmids = self.client.search_meta_analyses("metoprolol", max_results=5)
        
        self.assertEqual(len(pmids), 1)
    
    @patch('phase3_evidence_trials.pubmed_client.requests.Session.get')
    def test_fetch_article_details(self, mock_get):
        """Test fetching article metadata"""
        # Mock XML response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = b'''<?xml version="1.0"?>
        <PubmedArticleSet>
            <PubmedArticle>
                <MedlineCitation>
                    <PMID>12345678</PMID>
                    <Article>
                        <ArticleTitle>Test Article Title</ArticleTitle>
                        <Abstract>
                            <AbstractText>Test abstract text</AbstractText>
                        </Abstract>
                        <PublicationTypeList>
                            <PublicationType>Randomized Controlled Trial</PublicationType>
                        </PublicationTypeList>
                        <AuthorList>
                            <Author>
                                <LastName>Smith</LastName>
                                <ForeName>John</ForeName>
                            </Author>
                        </AuthorList>
                        <Journal>
                            <Title>Test Journal</Title>
                        </Journal>
                        <PubDate>
                            <Year>2023</Year>
                            <Month>Jan</Month>
                        </PubDate>
                    </Article>
                    <MeshHeadingList>
                        <MeshHeading>
                            <DescriptorName>Hypertension</DescriptorName>
                        </MeshHeading>
                    </MeshHeadingList>
                </MedlineCitation>
            </PubmedArticle>
        </PubmedArticleSet>
        '''
        mock_get.return_value = mock_response
        
        article = self.client.fetch_article_details("12345678")
        
        self.assertIsNotNone(article)
        self.assertEqual(article.pmid, "12345678")
        self.assertEqual(article.title, "Test Article Title")
        self.assertIn("Randomized Controlled Trial", article.publication_types)


class TestTrialsIngestionService(unittest.TestCase):
    """Test trials ingestion service"""
    
    def setUp(self):
        self.mock_ct_client = Mock(spec=ClinicalTrialsClient)
        self.mock_pubmed_client = Mock(spec=PubMedClient)
        self.service = TrialsIngestionService(
            ct_client=self.mock_ct_client,
            pubmed_client=self.mock_pubmed_client
        )
    
    def test_ingest_drug_trials(self):
        """Test full drug trials ingestion"""
        # Mock ClinicalTrials.gov data
        search_result = ClinicalTrialsSearchResult(
            nct_id='NCT00001111',
            title='Test Trial',
            phase='Phase 3',
            status='COMPLETED',
            condition='Hypertension',
            brief_summary='Test summary'
        )
        
        trial = ClinicalTrial(
            nct_id='NCT00001111',
            title='Test Trial',
            phase='Phase 3',
            status='COMPLETED',
            condition='Hypertension',
            metadata={}
        )
        
        outcome = TrialOutcome(
            outcome_id='out123',
            trial_nct_id='NCT00001111',
            endpoint='Systolic BP reduction',
            value=-12.4,
            p_value=0.023,
            metadata={}
        )
        
        self.mock_ct_client.search_by_drug.return_value = [search_result]
        self.mock_ct_client.get_trial_details.return_value = trial
        self.mock_ct_client.extract_outcomes.return_value = [outcome]
        
        # Mock PubMed data
        self.mock_pubmed_client.search_rcts.return_value = ['12345678']
        self.mock_pubmed_client.create_evidence_statement.return_value = None
        
        # Execute ingestion
        result = self.service.ingest_drug_trials(
            drug_name="metoprolol",
            drug_rxcui="6918",
            max_trials=10,
            max_rcts=0,  # Skip PubMed for this test
            max_meta_analyses=0
        )
        
        # Verify
        self.assertEqual(len(result.trials), 1)
        self.assertEqual(len(result.outcomes), 1)
        self.assertEqual(result.trials[0].nct_id, 'NCT00001111')
    
    def test_validate_no_interpretations(self):
        """Test interpretation validation"""
        # Create result with a violation
        trial_with_violation = ClinicalTrial(
            nct_id='NCT00001111',
            title='Drug A is better than Drug B',  # VIOLATION
            phase='Phase 3',
            status='COMPLETED',
            metadata={}
        )
        
        clean_trial = ClinicalTrial(
            nct_id='NCT00002222',
            title='Efficacy of Drug A in Hypertension',  # Clean
            phase='Phase 3',
            status='COMPLETED',
            metadata={}
        )
        
        result = TrialsIngestionResult(
            drug_name="test",
            drug_rxcui="123",
            trials=[trial_with_violation, clean_trial],
            outcomes=[],
            evidence_statements=[]
        )
        
        violations = self.service.validate_no_interpretations(result)
        
        # Should detect the violation
        self.assertGreater(len(violations['trials']), 0)
        self.assertIn('better than', violations['trials'][0].lower())


class TestEntities(unittest.TestCase):
    """Test entity creation and validation"""
    
    def test_trial_outcome_id_generation(self):
        """Test TrialOutcome ID generation"""
        outcome_id = TrialOutcome.generate_id('NCT00001111', 'Systolic BP', '120')
        self.assertIsNotNone(outcome_id)
        self.assertTrue(len(outcome_id) > 0)
        
        # Same inputs should produce same ID
        outcome_id2 = TrialOutcome.generate_id('NCT00001111', 'Systolic BP', '120')
        self.assertEqual(outcome_id, outcome_id2)
    
    def test_clinical_trial_entity(self):
        """Test ClinicalTrial entity creation"""
        trial = ClinicalTrial(
            nct_id='NCT00001111',
            title='Test Trial',
            phase='Phase 3',
            status='COMPLETED',
            population='Adults with hypertension',
            condition='Hypertension',
            start_date='2020-01-01',
            completion_date='2023-12-31',
            sponsor='Test Pharma',
            metadata={'key': 'value'}
        )
        
        self.assertEqual(trial.nct_id, 'NCT00001111')
        self.assertEqual(trial.phase, 'Phase 3')
        self.assertEqual(trial.condition, 'Hypertension')
    
    def test_evidence_statement_entity(self):
        """Test EvidenceStatement entity creation"""
        stmt = EvidenceStatement(
            statement_id='stmt123',
            subject_id='6918',
            predicate='studied_in',
            object_id='12345678',
            source='PubMed',
            source_type='rct',
            source_id='12345678',
            description='RCT of metoprolol in hypertension',
            evidence_level='high',
            metadata={}
        )
        
        self.assertEqual(stmt.source_type, 'rct')
        self.assertEqual(stmt.source_id, '12345678')


def run_tests():
    """Run all tests"""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
