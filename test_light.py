import sys
from unittest.mock import MagicMock

# Mock heavy dependencies BEFORE importing app
sys.modules["chromadb"] = MagicMock()
sys.modules["chromadb.utils"] = MagicMock()
sys.modules["chromadb.utils.embedding_functions"] = MagicMock()

import unittest
from unittest.mock import patch

# Now import app (it will use the mocks)
from app import app, tutor

class TestITSFlowLight(unittest.TestCase):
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

        # Mock RAG context (the helper function in agents.py, but imported in app as get_rag_context)
        # Note: In app.py, it is `from agents import get_rag_context`.
        # We need to patch *where it is looked up*, which is `app.get_rag_context`.
        with patch("app.get_rag_context", return_value=("Mock Context", [])):
            response = self.app.post("/api/query", json={"query": "What is paging?"})
            # Check status code first
            self.assertEqual(response.status_code, 200)
            
            import json # standard json
            data = json.loads(response.data)
            
            self.assertEqual(data["status"], "quiz_required")
            self.assertEqual(len(data["quiz_data"]), 3)
            self.assertEqual(data["concept_to_test"], "paging")

    def test_quiz_submit_fail(self):
        """Test that wrong answers trigger remediation."""
        quiz_data = [
            {"question": "Q1", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Exp1"},
            {"question": "Q2", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "Exp2"},
            {"question": "Q3", "options": ["A", "B", "C", "D"], "correct_index": 2, "explanation": "Exp3"}
        ]
        answers = [0, 0, 2] # Wrong Q2
        
        tutor.get_remediation = MagicMock(return_value=("Explanation", "/pdfs/chap.pdf", 10))
        tutor.kg.update_mastery = MagicMock()

        response = self.app.post("/api/submit_quiz", json={
            "answers": answers,
            "quiz_data": quiz_data,
            "concept": "paging",
            "original_query": "What is paging?"
        })
        
        import json
        data = json.loads(response.data)
        
        self.assertEqual(data["status"], "fail")
        self.assertIn("recommendation", data)
        self.assertEqual(data["feedback"][1]["status"], "wrong")

    def test_quiz_submit_pass(self):
        """Test that correct answers trigger final answer."""
        quiz_data = [
            {"question": "Q1", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Exp1"},
            {"question": "Q2", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "Exp2"},
            {"question": "Q3", "options": ["A", "B", "C", "D"], "correct_index": 2, "explanation": "Exp3"}
        ]
        answers = [0, 1, 2] # All correct
        
        tutor.kg.update_mastery = MagicMock()
        tutor.answer_query = MagicMock(return_value=("Final Content", []))
        
        with patch("app.get_rag_context", return_value=("Mock Context", [{"source": "chap.pdf", "page": 5}])):
            response = self.app.post("/api/submit_quiz", json={
                "answers": answers,
                "quiz_data": quiz_data,
                "concept": "paging",
                "original_query": "What is paging?"
            })
            
            import json
            data = json.loads(response.data)
            
            self.assertEqual(data["status"], "pass")
            self.assertEqual(data["content"], "Final Content")

if __name__ == "__main__":
    unittest.main()
