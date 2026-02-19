import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv
import agent_tools

load_dotenv()
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar-pro")

if not PERPLEXITY_API_KEY:
    raise ValueError("PERPLEXITY_API_KEY missing")

client = OpenAI(api_key=PERPLEXITY_API_KEY, base_url="https://api.perplexity.ai")

class TutorAgent:
    def __init__(self):
        self.client = client
        self.model = PERPLEXITY_MODEL
        
    def run(self, query, context):
        """
        Executes the agent loop.
        Returns:
            final_answer (str): The response to the user.
            steps (list): A list of dicts {"type": "thought"|"code"|"output", "content": ...}
        """
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert OS Tutor. You have access to a python tool to run simulations.\n"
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
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.2
            )
            content = response.choices[0].message.content
            
            # Parse response
            # We look for "Action: run_python_code" and "Action Input: ..."
            
            # Append to steps logic (simplified parsing)
            # This is a heuristic parser for the 'sonar-pro' model or generic LLM
            
            if "Action: run_python_code" in content:
                # Extract Thought
                thought_match = re.search(r"Thought:(.*?)(?=Action:|$)", content, re.DOTALL)
                thought = thought_match.group(1).strip() if thought_match else "Deciding to run code..."
                steps.append({"type": "thought", "content": thought})
                
                # Extract Code
                # Expecting code in markdown blocks or after Action Input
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
            
            # If no action, or Final Answer
            if "Final Answer:" in content:
                final_answer = content.split("Final Answer:")[1].strip()
                return final_answer, steps
            else:
                # If the LLM didn't follow protocol, just return content as answer
                return content, steps
                
        return "I couldn't complete the simulation in time, but here is what I know based on the context.", steps

# --- Legacy/Helper Functions ---

def identify_concept(query: str, context: str):
    # Same as before
    prompt = f"""
    You are an expert OS tutor.
    User Query: "{query}"
    Context from Textbook:
    {context}
    
    Task:
    1. Identify the Main Concept being asked about.
    2. Identify 1-2 Prerequisite Concepts needed to understand the Main Concept.
    3. Return ONLY a JSON object:
    {{
        "main_concept": "String",
        "prerequisites": ["String", "String"]
    }}
    """
    
    response = client.chat.completions.create(
        model=PERPLEXITY_MODEL,
        messages=[{"role": "user", "content": prompt}]
    )
    
    content = response.choices[0].message.content
    match = re.search(r"\{.*\}", content, re.DOTALL)
    if match:
        try:
            return normalize_concepts(json.loads(match.group(0)))
        except:
            pass
    return {"main_concept": query.lower().strip(), "prerequisites": []}

def normalize_concepts(data):
    if "main_concept" in data:
        data["main_concept"] = data["main_concept"].lower().strip()
    if "prerequisites" in data:
        data["prerequisites"] = [p.lower().strip() for p in data["prerequisites"]]
    return data

def generate_quiz(concept: str, context: str, n_questions: int = 3):
    concept = concept.lower().strip()
    prompt = f"""
    You are an expert OS tutor.
    Based ONLY on the following textbook context, generate EXACTLY {n_questions} distinct Multiple Choice Questions (MCQs) to test knowledge about: {concept}.
    
    Context:
    {context}
    
    Format Constraints:
    - Return ONLY a valid JSON array of objects.
    - Each object must have: "question", "options" (array of 4 strings), "correct_index" (0-3), "explanation".
    
    EXAMPLE:
    [
        {{
            "question": "Q?",
            "options": ["A", "B", "C", "D"],
            "correct_index": 0,
            "explanation": "Exp"
        }}
    ]
    """
    
    response = client.chat.completions.create(
        model=PERPLEXITY_MODEL,
        messages=[{"role": "user", "content": prompt}]
    )
    content = response.choices[0].message.content
    match = re.search(r"\[.*\]", content, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except:
            pass
    return []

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

def get_concept_explanation(concept: str, context: str):
    prompt = f"""
    You are an expert OS tutor.
    The student is struggling with the concept: "{concept}".
    Based on the following textbook context, provide a clear, concise explanation.
    Context:
    {context}
    """
    response = client.chat.completions.create(
        model=PERPLEXITY_MODEL,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content

# Backward compatibility if needed, but we prefer TutorAgent
def get_answer(query, context):
    agent = TutorAgent()
    ans, _ = agent.run(query, context)
    return ans
