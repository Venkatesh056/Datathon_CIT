AI Reasoning Layer

Purpose:
Convert insurance policy text into structured claim validation rules.

Pipeline:
Policy Text
↓
RAG Retriever
↓
Gemini Rule Interpreter
↓
Rule JSON

Output Schema:

{
 "rule_type": "...",
 "diagnosis_code": "...",
 "procedure_code": "...",
 "decision": "approve | deny | manual_review",
 "reason": "..."
}

This JSON is consumed by the Impact Analyzer layer.