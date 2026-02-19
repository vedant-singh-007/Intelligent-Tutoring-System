import json
import re
import os
from openai import OpenAI
from dotenv import load_dotenv
import agent_tools
from knowledge_manager import KnowledgeManager

load_dotenv()
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar-pro")

if not PERPLEXITY_API_KEY:
    raise ValueError("PERPLEXITY_API_KEY missing")

client = OpenAI(api_key=PERPLEXITY_API_KEY, base_url="https://api.perplexity.ai")

class DiagnosticAgent:
    """
    Extracts the main concept and infers prerequisites using RAG.
    """
    def __init__(self, model=PERPLEXITY_MODEL):
        self.model = model

    def analyze(self, query: str, context: str):
        prompt = f"""
        You are an expert OS Diagnostic Agent.
        User Query: "{query}"
        Context from Textbook:
        {context}
        
        Task:
        1. Identify the Main Concept being asked about.
        2. Infer 1-2 Prerequisite Concepts needed to understand the Main Concept based on the context.
        3. Return ONLY a JSON object:
        {{
            "main_concept": "String",
            "prerequisites": ["String", "String"]
        }}
        """
        
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            
            content = response.choices[0].message.content
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                # Normalize
                data["main_concept"] = data.get("main_concept", query).lower().strip()
                data["prerequisites"] = [p.lower().strip() for p in data.get("prerequisites", [])]
                return data
        except Exception as e:
            print(f"DiagnosticAgent Error: {e}")
            
        return {"main_concept": query.lower().strip(), "prerequisites": []}

class KnowledgeGraphAgent:
    """
    Manages the Knowledge Graph state (Mastery).
    """
    def __init__(self):
        self.km = KnowledgeManager()

    def check_weak_prerequisites(self, prerequisites: list) -> list:
        weak = []
        for p in prerequisites:
            mastery = self.km.get_mastery(p)
            print(f"DEBUG: Concept='{p}' Mastery={mastery}")
            if mastery < 0.7:
                weak.append(p)
        return weak

    def update_mastery(self, concept: str, score: float):
        self.km.update_mastery(concept, score)
        
    def get_mastery(self, concept: str):
        return self.km.get_mastery(concept)

class PlanningAgent:
    """
    Selects the most important prerequisites and ensures EXACTLY 3 MCQs.
    """
    def plan_quiz(self, weak_concepts: list, main_concept: str) -> list:
        target_concepts = []
        
        # Priority: Weak Prereqs > Main Concept
        if weak_concepts:
            # If we have weak concepts, focus on them
            if len(weak_concepts) >= 3:
                target_concepts = weak_concepts[:3]
            elif len(weak_concepts) == 2:
                target_concepts = [weak_concepts[0], weak_concepts[1], weak_concepts[0]] # Repeat one
            elif len(weak_concepts) == 1:
                target_concepts = [weak_concepts[0]] * 3
        else:
            # If no weak prereqs, test the main concept to ensure mastery before answering
            target_concepts = [main_concept] * 3
            
        return target_concepts

class AssessmentAgent:
    """
    Generates MCQs using RAG.
    """
    def __init__(self, model=PERPLEXITY_MODEL):
        self.model = model

    def generate_questions(self, target_concepts: list, collection):
        questions = []
        
        for i, concept in enumerate(target_concepts):
            # RAG Retrieve specifically for this concept
            results = collection.query(query_texts=[concept], n_results=3)
            context_text = ""
            if results["documents"] and results["documents"][0]:
                 context_text = "\n".join(results["documents"][0])
            
            # Ensure variety if we are asking multiple questions about the same concept
            variety_instruction = ""
            if len(set(target_concepts)) < len(target_concepts):
                variety_instruction = f"This is question {i+1} of 3 about {concept}. Ensure it is distinct from others."

            prompt = f"""
            You are an expert OS Assessment Agent.
            Based ONLY on the following context, generate EXACTLY 1 Multiple Choice Question (MCQ) to test the concept: "{concept}".
            {variety_instruction}
            
            Context:
            {context_text}
            
            Format:
            Return ONLY a valid JSON object:
            {{
                "question": "Question text...",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct_index": 0,  // Integer 0-3
                "explanation": "Brief explanation of why the correct answer is right and why others are wrong."
            }}
            """
            
            try:
                response = client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}]
                )
                
                content = response.choices[0].message.content
                match = re.search(r"\{.*\}", content, re.DOTALL)
                if match:
                    q_data = json.loads(match.group(0))
                    # Validate structure
                    if "options" in q_data and len(q_data["options"]) == 4 and "correct_index" in q_data:
                         questions.append(q_data)
                    else:
                        print(f"AssessmentAgent: Invalid question format for {concept}")
            except Exception as e:
                print(f"AssessmentAgent Error: {e}")
        
        # Fallback if generation failed (Critical: MUST return 3)
        while len(questions) < 3:
            # Duplicate the last one or add a dummy error question (should not happen often)
            if questions:
                questions.append(questions[-1])
            else:
                 questions.append({
                     "question": "Error generating question. Please retry.",
                     "options": ["Error", "Error", "Error", "Error"],
                     "correct_index": 0,
                     "explanation": "System error."
                 })
                 
        return questions[:3] # Ensure exactly 3

class TutorAgent:
    """
    Orchestrates the learning process and provides the final answer using ReAct if needed.
    """
    def __init__(self):
        self.diagnostic = DiagnosticAgent()
        self.kg = KnowledgeGraphAgent()
        self.planner = PlanningAgent()
        self.assessment = AssessmentAgent()
        self.model = PERPLEXITY_MODEL

    def answer_query(self, query: str, context: str):
        """
        Generates the final answer using ReAct prompting to allow for Python verification.
        """
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert OS Tutor. The student has passed all prerequisite checks.\n"
                    "Use the following format:\n"
                    "Thought: <reasoning>\n"
                    "Action: run_python_code\n"
                    "Action Input: <code>\n"
                    "Observation: <output>\n"
                    "... (repeat as needed)\n"
                    "Final Answer: <answer>\n\n"
                    "If the question can be answered nicely with a Python simulation (e.g. process scheduling, memory addressing, concurrency), YOU MUST USE THE TOOL.\n"
                    "If the question is purely theoretical and context is sufficient, just provide the Final Answer.\n"
                    "Context from textbook:\n" + context
                )
            },
            {
                "role": "user",
                "content": query
            }
        ]
        
        steps = []
        max_turns = 3
        
        for _ in range(max_turns):
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.2
            )
            content = response.choices[0].message.content
            
            if "Action: run_python_code" in content:
                # Extract Thought
                thought_match = re.search(r"Thought:(.*?)(?=Action:|$)", content, re.DOTALL)
                thought = thought_match.group(1).strip() if thought_match else "Deciding to run code..."
                steps.append({"type": "thought", "content": thought})
                
                # Extract Code
                code_match = re.search(r"Action Input:\s*```python(.*?)```", content, re.DOTALL)
                if not code_match:
                     code_match = re.search(r"Action Input:\s*(.*)", content, re.DOTALL)
                
                if code_match:
                    code = code_match.group(1).strip()
                    steps.append({"type": "code", "content": code})
                    
                    # Execute
                    output = agent_tools.execute_python_code(code)
                    steps.append({"type": "output", "content": output})
                    
                    # Feed back to LLM
                    messages.append({"role": "assistant", "content": content})
                    messages.append({"role": "user", "content": f"Observation: {output}"})
                    continue
            
            if "Final Answer:" in content:
                final_answer = content.split("Final Answer:")[1].strip()
                return final_answer, steps
            else:
                return content, steps
                
        return "I completed the analysis.", steps

    def get_remediation(self, concept: str, collection):
         # Provide explanation and Reference
         results = collection.query(query_texts=[concept], n_results=1)
         context = ""
         pdf_link = ""
         page_num = "unknown"
         
         if results["documents"] and results["documents"][0]:
             context = results["documents"][0][0]
             meta = results["metadatas"][0][0]
             filename = os.path.basename(meta.get("source", ""))
             page_num = meta.get("page", "unknown")
             pdf_link = f"/pdfs/{filename}"

         prompt = f"""
         Explain the concept "{concept}" simply based on:
         {context}
         """
         explanation = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}]
         ).choices[0].message.content
         

def get_rag_context(query, collection):
    results = collection.query(
        query_texts=[query],
        n_results=5
    )
    if not results["documents"] or not results["documents"][0]:
        return "", []
    context_text = "\n\n---\n\n".join(results["documents"][0])
    metas = results["metadatas"][0]
    return context_text, metas

