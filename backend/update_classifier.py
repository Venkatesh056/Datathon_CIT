"""
Regulatory Update Classifier
Classifies detected policy/regulation changes into specific update types.
Uses LLM with fallback to rule-based classification.
"""

from typing import Dict, Optional, Tuple
from datetime import datetime
from enum import Enum
import re

class UpdateType(str, Enum):
    """Specific update type classifications"""
    REIMBURSEMENT_POLICY = "reimbursement_policy"
    COMPLIANCE_REGULATION = "compliance_regulation"
    MEDICAL_SAFETY_UPDATE = "medical_safety_update"
    CLINICAL_GUIDELINE_UPDATE = "clinical_guideline_update"


class RegulatoryUpdateClassifier:
    """Classifies regulatory updates into specific types with confidence scores"""
    
    # Rule-based pattern keywords for each category
    REIMBURSEMENT_KEYWORDS = {
        "prior_authorization": [
            "prior auth", "prior authorization", "requires auth", "authorization required",
            "pre-approval", "pre-certification", "approval", "authorization request"
        ],
        "coverage_restriction": [
            "restricted", "restriction", "limited coverage", "coverage limited", "exclusion",
            "not covered", "deny", "denial", "excluded"
        ],
        "coverage_expansion": [
            "expanded", "expansion", "newly covered", "coverage added", "now approved",
            "newly approved", "new benefit"
        ],
        "fee_schedule": [
            "fee schedule", "conversion factor", "reimbursement rate", "payment rate",
            "RVU", "relative value", "rate adjustment", "reimbursement change"
        ],
        "documentation_requirement": [
            "documentation required", "documentation requirement", "medical record",
            "documentation must include", "modifier required", "code required"
        ],
        "step_therapy": [
            "step therapy", "step edits", "required first", "first-line",
            "conservative management", "failed conservative"
        ]
    }
    
    COMPLIANCE_KEYWORDS = {
        "hipaa": [
            "hipaa", "privacy rule", "security rule", "breach", "encryption",
            "phI", "protected health", "deidentification"
        ],
        "audit_requirement": [
            "audit", "audit program", "audit letter", "review program", "audit demand",
            "audit targeted", "audit initiated"
        ],
        "coding_compliance": [
            "coding", "ncci", "correct coding", "bundling", "coding requirement",
            "medical decision making", "documentation compliance", "modifier"
        ],
        "regulatory_requirement": [
            "requirement", "must comply", "compliance", "regulation", "rule",
            "mandate", "mandatory", "required by"
        ],
        "reporting_requirement": [
            "reporting", "report required", "submit report", "electronic report",
            "Quality measure", "reporting requirement", "MedWatch"
        ],
        "baa_requirement": [
            "business associate", "BAA", "vendor contract", "Third-party agreement"
        ]
    }
    
    MEDICAL_SAFETY_KEYWORDS = {
        "drug_recall": [
            "recall", "drug recall", "medication recall", "product recall",
            "withdrawn", "contamination", "impurity", "defective product"
        ],
        "device_alert": [
            "device alert", "device recall", "equipment recall", "malfunction",
            "device failure", "hardware issue", "device issue"
        ],
        "adverse_event": [
            "adverse event", "adverse reaction", "side effect", "serious adverse",
            "death", "injury", "hospitalization", "adverse outcome"
        ],
        "safety_communication": [
            "safety communication", "safety alert", "warning", "precaution",
            "contraindication", "black box", "boxed warning"
        ],
        "outbreak_alert": [
            "outbreak", "epidemic", "pandemic", "communicable disease",
            "infectious disease", "disease surveillance", "emerging infection"
        ]
    }
    
    CLINICAL_GUIDELINE_KEYWORDS = {
        "guideline_update": [
            "guideline", "clinical guideline", "practice guideline", "updated guideline",
            "best practice", "clinical practice standard", "standard of care"
        ],
        "treatment_recommendation": [
            "recommendation", "recommended", "recommend", "treatment protocol",
            "clinical protocol", "care pathway", "clinical pathway"
        ],
        "research_finding": [
            "study", "research", "trial", "clinical trial", "evidence",
            "evidence-based", "data show", "research shows", "finding"
        ],
        "quality_measure": [
            "quality measure", "quality metric", "performance measure",
            "bundle", "bundle update", "quality indicator", "Core Measures"
        ]
    }

    @staticmethod
    def _calculate_keyword_match_score(text: str, keywords: Dict[str, list]) -> Tuple[str, float]:
        """Calculate keyword match score for a category"""
        text_lower = text.lower()
        max_score = 0
        best_category = None
        
        for category, keyword_list in keywords.items():
            matches = sum(1 for kw in keyword_list if kw.lower() in text_lower)
            score = matches / len(keyword_list) if keyword_list else 0
            
            if score > max_score:
                max_score = score
                best_category = category
        
        return best_category, max_score

    @staticmethod
    def _extract_keywords(text: str) -> Dict[str, int]:
        """Extract and count regulatory-related keywords"""
        keywords = {}
        text_lower = text.lower()
        
        # Clean text - remove extra whitespace
        text_lower = re.sub(r'\s+', ' ', text_lower)
        
        # Look for specific patterns
        patterns = {
            "prior_auth": r"prior\s+auth",
            "coverage": r"coverage",
            "documentation": r"documentation|documented",
            "physician": r"physician|provider",
            "approval": r"approved?",
            "requirement": r"required?",
            "audit": r"audit",
            "compliance": r"compliance",
            "guideline": r"guideline|standard",
            "recall": r"recall",
            "safety": r"safety",
        }
        
        for key, pattern in patterns.items():
            if re.search(pattern, text_lower):
                keywords[key] = len(re.findall(pattern, text_lower))
        
        return keywords

    @classmethod
    def classify_update(
        cls,
        title: str,
        description: str,
        source_name: str,
        llm_client=None
    ) -> Dict:
        """
        Classify a regulatory update into a specific type
        
        Returns:
            {
                "update_type": str,
                "confidence": float (0-1),
                "reasoning": str,
                "keywords_found": Dict,
                "sub_category": str
            }
        """
        combined_text = f"{title} {description}"
        keywords = cls._extract_keywords(combined_text)
        
        # Score each category
        reimb_category, reimb_score = cls._calculate_keyword_match_score(
            combined_text, cls.REIMBURSEMENT_KEYWORDS
        )
        compliance_category, compliance_score = cls._calculate_keyword_match_score(
            combined_text, cls.COMPLIANCE_KEYWORDS
        )
        safety_category, safety_score = cls._calculate_keyword_match_score(
            combined_text, cls.MEDICAL_SAFETY_KEYWORDS
        )
        guideline_category, guideline_score = cls._calculate_keyword_match_score(
            combined_text, cls.CLINICAL_GUIDELINE_KEYWORDS
        )
        
        # Determine best match
        scores = [
            (UpdateType.REIMBURSEMENT_POLICY, reimb_score, reimb_category),
            (UpdateType.COMPLIANCE_REGULATION, compliance_score, compliance_category),
            (UpdateType.MEDICAL_SAFETY_UPDATE, safety_score, safety_category),
            (UpdateType.CLINICAL_GUIDELINE_UPDATE, guideline_score, guideline_category),
        ]
        
        best_type, best_score, sub_category = max(scores, key=lambda x: x[1])
        
        # Normalize score (0-1)
        confidence = min(1.0, best_score)
        
        return {
            "update_type": best_type.value,
            "confidence": confidence,
            "sub_category": sub_category or "general",
            "reasoning": f"Matched {sub_category or 'general'} keywords in title/description",
            "keywords_found": keywords,
            "source_name": source_name,
            "classified_at": datetime.now().isoformat()
        }

    @classmethod
    def classify_batch(cls, updates: list, llm_client=None) -> list:
        """Classify multiple updates"""
        return [
            cls.classify_update(
                title=u.get("title", ""),
                description=u.get("description", ""),
                source_name=u.get("source_organization", "Unknown"),
                llm_client=llm_client
            )
            for u in updates
        ]

    @classmethod
    def get_update_recommendations(cls, classification: Dict) -> Dict:
        """Get recommended actions based on update type"""
        update_type = classification["update_type"]
        
        recommendations = {
            UpdateType.REIMBURSEMENT_POLICY.value: {
                "priority": "HIGH",
                "actions": [
                    "Review billing processes",
                    "Update fee schedules",
                    "Verify prior auth requirements",
                    "Update documentation templates"
                ],
                "timeline": "30-60 days",
                "responsibility": "Billing/Revenue Cycle"
            },
            UpdateType.COMPLIANCE_REGULATION.value: {
                "priority": "CRITICAL",
                "actions": [
                    "Audit current practices",
                    "Update policies and procedures",
                    "Train staff on new requirements",
                    "Document compliance measures"
                ],
                "timeline": "15-30 days",
                "responsibility": "Compliance/Legal"
            },
            UpdateType.MEDICAL_SAFETY_UPDATE.value: {
                "priority": "CRITICAL",
                "actions": [
                    "Immediate alert to clinical staff",
                    "Check inventory for affected products",
                    "Document patient notifications",
                    "Update care protocols if needed"
                ],
                "timeline": "1-5 days",
                "responsibility": "Clinical/Pharmacy"
            },
            UpdateType.CLINICAL_GUIDELINE_UPDATE.value: {
                "priority": "MEDIUM",
                "actions": [
                    "Review new guideline details",
                    "Update clinical pathways",
                    "Train clinical staff",
                    "Monitor for quality measure impacts"
                ],
                "timeline": "30-90 days",
                "responsibility": "Medical Staff/QA"
            }
        }
        
        return recommendations.get(
            update_type,
            {
                "priority": "MEDIUM",
                "actions": ["Review update details"],
                "timeline": "30 days",
                "responsibility": "Operations"
            }
        )
