import json
import os

GRAPH_FILE = "student_graph.json"

class KnowledgeManager:
    def __init__(self):
        self.graph = self._load_graph()

    def _load_graph(self):
        if os.path.exists(GRAPH_FILE):
            with open(GRAPH_FILE, "r") as f:
                return json.load(f)
        return {"concepts": {}}

    def _save_graph(self):
        with open(GRAPH_FILE, "w") as f:
            json.dump(self.graph, f, indent=4)

    def update_mastery(self, concept: str, score: float):
        """Updates the mastery score for a concept (0.0 to 1.0)."""
        concept = concept.lower().strip()
        if concept not in self.graph["concepts"]:
            self.graph["concepts"][concept] = {"mastery": 0.0, "attempts": 0}
        
        # Simple weighted moving average or max score approach
        # Let's use a weighted update: New = 0.7 * Old + 0.3 * Score
        # For simplicity, let's just track the last score for now as "current readiness"
        # But per requirements "Update mastery after every quiz attempt"
        
        current = self.graph["concepts"][concept]["mastery"]
        # Use MAX score to avoid looping. If they got it right once, they know it.
        self.graph["concepts"][concept]["mastery"] = max(current, score)
        self.graph["concepts"][concept]["attempts"] += 1
        
        self._save_graph()

    def get_mastery(self, concept: str) -> float:
        concept = concept.lower().strip()
        return self.graph["concepts"].get(concept, {}).get("mastery", 0.0)

    def get_concept_stats(self):
        return self.graph["concepts"]
