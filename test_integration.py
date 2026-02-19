import unittest
from unittest.mock import MagicMock, patch
import json
from app import app, tutor

class TestITSFlow(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_query_triggers_quiz(self):
        """Test that a query triggers the quiz flow."""
        # Mock Diagnostic to return concepts
        tutor.diagnostic.analyze = MagicMock(return_value={
            "main_concept": "paging",
            "prerequisites": ["virtual memory", "address translation"]
        })
        
        # Mock KG to return weak prereqs
        tutor.kg.check_weak_prerequisites = MagicMock(return_value=["virtual memory"])
        
        # Mock Planner
        tutor.planner.plan_quiz = MagicMock(return_value=["virtual memory", "virtual memory", "virtual memory"])
        
        # Mock Assessment to return 3 generated questions
        mock_quiz = [
            {"question": "Q1", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Exp1"},
            {"question": "Q2", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "Exp2"},
            {"question": "Q3", "options": ["A", "B", "C", "D"], "correct_index": 2, "explanation": "Exp3"}
        ]
        tutor.assessment.generate_questions = MagicMock(return_value=mock_quiz)

        # Mock RAG context
        with patch("app.get_rag_context", return_value=("Mock Context", [])):
            response = self.app.post("/api/query", json={"query": "What is paging?"})
            data = json.loads(response.data)
            
            self.assertEqual(data["status"], "quiz_required")
            self.assertEqual(len(data["quiz_data"]), 3)
            self.assertEqual(data["concept_to_test"], "paging")

    def test_quiz_submit_fail(self):
        """Test that wrong answers trigger remediation."""
        # Mock quiz data that would have been stored/sent
        quiz_data = [
            {"question": "Q1", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Exp1"},
            {"question": "Q2", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "Exp2"},
            {"question": "Q3", "options": ["A", "B", "C", "D"], "correct_index": 2, "explanation": "Exp3"}
        ]
        
        # User gets Q2 wrong (Index 0 instead of 1)
        answers = [0, 0, 2] 
        
        # Mock Remediation
        tutor.get_remediation = MagicMock(return_value=("Explanation of failure", "/pdfs/chap.pdf", 10))
        
        # Mock KG update
        tutor.kg.update_mastery = MagicMock()

        response = self.app.post("/api/submit_quiz", json={
            "answers": answers,
            "quiz_data": quiz_data,
            "concept": "paging",
            "original_query": "What is paging?"
        })
        data = json.loads(response.data)
        
        self.assertEqual(data["status"], "fail")
        self.assertIn("recommendation", data)
        self.assertIn("pdf_url", data)
        # Verify feedback
        self.assertEqual(data["feedback"][1]["status"], "wrong")

    def test_quiz_submit_pass(self):
        """Test that correct answers trigger final answer."""
        quiz_data = [
            {"question": "Q1", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Exp1"},
            {"question": "Q2", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "Exp2"},
            {"question": "Q3", "options": ["A", "B", "C", "D"], "correct_index": 2, "explanation": "Exp3"}
        ]
        
        # User gets all right
        answers = [0, 1, 2] 
        
        # Mock KG update
        tutor.kg.update_mastery = MagicMock()
        
        # Mock Final Answer
        tutor.answer_query = MagicMock(return_value=("Final Answer Content", []))
        
        # Mock RAG context for final answer
        with patch("app.get_rag_context", return_value=("Mock Context", [{"source": "chap.pdf", "page": 5}])):
            response = self.app.post("/api/submit_quiz", json={
                "answers": answers,
                "quiz_data": quiz_data,
                "concept": "paging",
                "original_query": "What is paging?"
            })
            data = json.loads(response.data)
            
            self.assertEqual(data["status"], "pass")
            self.assertEqual(data["content"], "Final Answer Content")
            self.assertEqual(len(data["sources"]), 1)

if __name__ == "__main__":
    unittest.main()
