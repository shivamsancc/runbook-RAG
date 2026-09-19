import os
import json
from agent import GroqRAGAgent
from dotenv import load_dotenv

load_dotenv()


TEST_CASES = [
    {
        "q_id": 1,
        "question": "checkout-api is running hot on CPU - what should I check first?",
        "expected": ["RB-001"]
    },
    {
        "q_id": 2,
        "question": "We're seeing 'too many connections' errors on checkout-api - what's the likely cause?",
        "expected": ["RB-002"]
    },
    {
        "q_id": 3,
        "question": "How do I safely roll back checkout-api to a previous version?",
        "expected": ["RB-005"]
    },
    {
        "q_id": 4,
        "question": "We had a checkout-api incident on 2026-08-10 - what was the root cause?",
        "expected": ["RB-012"]
    },
    {
        "q_id": 5,
        "question": "What's our policy for communicating an incident to customers?",
        "expected": ["RB-011"]
    }
]


def evaluate_test(test_case: dict, result: dict) -> dict:
    expected = set(test_case["expected"])
    actual = set(result.get("cited_doc_ids", []))
    
    is_correct = actual == expected
    
    if is_correct:
        match_type = "✓ correct_citation"
    else:
        match_type = "✗ wrong_citation"
    
    return {
        "q_id": test_case["q_id"],
        "question": test_case["question"],
        "expected": sorted(expected),
        "actual": sorted(actual),
        "confidence": result.get("confidence", "unknown"),
        "is_correct": is_correct,
        "match_type": match_type
    }


def run_evaluation():
    print("="*70)
    print("RAG AGENT EVALUATION")
    print("="*70)
    print(f"Running {len(TEST_CASES)} tests...\n")
    
    try:
        agent = GroqRAGAgent()
        results = []
        
        for i, test in enumerate(TEST_CASES):
            print(f"[{i+1}/{len(TEST_CASES)}] {test['question'][:50]}...")
            
            agent_result = agent.answer_question(test["question"])
            eval_result = evaluate_test(test, agent_result)
            results.append(eval_result)
            
            print(f"  {eval_result['match_type']}: Expected {eval_result['expected']}, Got {eval_result['actual']}\n")
        
        print_summary(results)

    except Exception as e:
        print(f"Error: {e}")
        exit(1)


def print_summary(results: list):
    total = len(results)
    correct = sum(1 for r in results if r["is_correct"])
    percent = int(100 * correct / total)
    
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"\nScore: {correct}/{total} ({percent}%)\n")
    
    for result in results:
        symbol = "✓" if result["is_correct"] else "✗"
        print(f"{symbol} Q{result['q_id']}: {result['question'][:50]}...")
        print(f"   Expected: {result['expected']}")
        print(f"   Got:      {result['actual']}")
        print(f"   Confidence: {result['confidence']}\n")


if __name__ == "__main__":
    run_evaluation()