"""
Compliance Impact Analyzer
Analyzes compliance regulatory updates and extracts risk levels, affected departments, and recommended actions.
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum


class RiskLevel(str, Enum):
    """Risk levels for compliance violations"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ComplianceAnalyzer:
    """Analyzes compliance regulatory updates for impact and risk"""
    
    # Risk keywords mapping
    CRITICAL_KEYWORDS = [
        "mandatory", "must comply", "criminal", "penalty", "prosecution",
        "exclusion", "termination", "revocation", "blacklist", "recall",
        "emergency", "immediately", "urgent", "critical"
    ]
    
    HIGH_KEYWORDS = [
        "requirement", "required", "must", "shall", "audit", "inspection",
        "violation", "non-compliance", "fine", "sanction", "remediation",
        "investigation", "serious", "significant", "substantial"
    ]
    
    MEDIUM_KEYWORDS = [
        "should", "recommended", "guidance", "best practice", "standard",
        "improve", "enhance", "strengthen", "update", "new", "change"
    ]
    
    # Department affected mappings
    DEPARTMENT_KEYWORDS = {
        "billing": ["billing", "revenue cycle", "claims", "reimbursement", "coding", "charge master"],
        "clinical": ["clinical", "medical", "nursing", "physician", "surgery", "patient care"],
        "it": ["IT", "information technology", "system", "EHR", "software", "hardware", "data"],
        "privacy": ["privacy", "security", "HIPAA", "PHI", "encryption", "breach", "confidential"],
        "quality": ["quality", "accreditation", "survey", "measure", "performance", "metric"],
        "pharmacy": ["pharmacy", "drug", "medication", "prescription", "formulary"],
        "laboratory": ["laboratory", "lab", "testing", "pathology", "specimen"],
        "compliance": ["compliance", "audit", "compliance officer", "legal", "risk"],
    }
    
    # Action templates by compliance area
    ACTION_TEMPLATES = {
        "hipaa": {
            "actions": [
                "Conduct privacy and security risk assessment",
                "Update or create Business Associate Agreements (BAAs)",
                "Implement or upgrade data encryption (AES-256)",
                "Review personnel access controls",
                "Document all PHI access with audit trails",
                "Train all staff on HIPAA requirements",
                "Implement breach notification procedures"
            ]
        },
        "audit": {
            "actions": [
                "Review recent claim submissions for compliance",
                "Implement proactive monitoring systems",
                "Create appeal and remediation plans",
                "Designate audit response team",
                "Document all policy changes",
                "Implement preventive compliance measures"
            ]
        },
        "coding": {
            "actions": [
                "Verify modifier usage across all claims",
                "Update billing manuals and templates",
                "Conduct staff training on coding updates",
                "Implement compliance checks in billing system",
                "Audit recent claims for non-compliance"
            ]
        },
        "documentation": {
            "actions": [
                "Review medical record documentation standards",
                "Update EHR templates for new requirements",
                "Train clinical staff on documentation",
                "Implement automated checks for required fields",
                "Audit recent records for compliance"
            ]
        },
        "reporting": {
            "actions": [
                "Implement electronic reporting system",
                "Train staff on reporting timelines",
                "Set up automated reporting workflows",
                "Verify system integration with registries",
                "Document reporting procedures"
            ]
        },
        "general": {
            "actions": [
                "Form compliance task force",
                "Conduct gap analysis against new requirements",
                "Develop remediation timeline",
                "Implement monitoring procedures",
                "Assign responsibility assignments"
            ]
        }
    }
    
    @staticmethod
    def _assess_risk_level(text: str) -> RiskLevel:
        """Assess risk level based on keyword analysis"""
        text_lower = text.lower()
        
        # Check for critical keywords
        critical_match = sum(1 for kw in ComplianceAnalyzer.CRITICAL_KEYWORDS if kw in text_lower)
        if critical_match >= 2:
            return RiskLevel.CRITICAL
        if any(kw in text_lower for kw in ComplianceAnalyzer.CRITICAL_KEYWORDS):
            return RiskLevel.HIGH
        
        # Check for high-risk keywords
        high_match = sum(1 for kw in ComplianceAnalyzer.HIGH_KEYWORDS if kw in text_lower)
        if high_match >= 3:
            return RiskLevel.HIGH
        if high_match >= 1:
            return RiskLevel.MEDIUM
        
        # Default to medium for compliance updates
        return RiskLevel.MEDIUM
    
    @staticmethod
    def _identify_affected_departments(text: str) -> List[str]:
        """Identify which departments are affected"""
        text_lower = text.lower()
        affected = []
        
        for dept, keywords in ComplianceAnalyzer.DEPARTMENT_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                affected.append(dept)
        
        # If not identified, assume compliance
        if not affected:
            affected = ["compliance"]
        
        return affected
    
    @staticmethod
    def _identify_compliance_area(title: str, description: str) -> str:
        """Identify the compliance area (HIPAA, audit, coding, etc.)"""
        combined = f"{title} {description}".lower()
        
        area_keywords = {
            "hipaa": ["hipaa", "privacy", "security", "phi", "protected health"],
            "audit": ["audit", "audit program", "audit letter", "audit demand"],
            "coding": ["coding", "ncci", "correct coding", "modifier", "bundling"],
            "documentation": ["documentation", "medical record", "attestation"],
            "reporting": ["reporting", "report", "submit", "medwatch"],
            "baa": ["business associate", "baa", "vendor"],
        }
        
        for area, keywords in area_keywords.items():
            if any(kw in combined for kw in keywords):
                return area
        
        return "general"
    
    @classmethod
    def analyze_compliance_update(
        cls,
        title: str,
        description: str,
        source_name: str = "Unknown"
    ) -> Dict:
        """
        Analyze a compliance regulatory update
        
        Returns:
            {
                "compliance_type": str,
                "risk_level": str,
                "affected_departments": List[str],
                "key_requirements": List[str],
                "deadline": str,
                "recommended_actions": List[str],
                "responsible_team": str,
                "analysis_date": str
            }
        """
        combined_text = f"{title}\n{description}"
        
        # Identify compliance area
        area = cls._identify_compliance_area(title, description)
        
        # Assess risk
        risk = cls._assess_risk_level(combined_text)
        
        # Identify affected departments
        affected_depts = cls._identify_affected_departments(combined_text)
        
        # Extract key requirements
        requirements = cls._extract_key_requirements(title, description)
        
        # Get recommended actions
        actions = cls.ACTION_TEMPLATES.get(area, cls.ACTION_TEMPLATES["general"])["actions"]
        
        # Determine responsible team
        team = cls._assign_responsible_team(area, risk)
        
        return {
            "compliance_type": area,
            "risk_level": risk.value,
            "affected_departments": affected_depts,
            "key_requirements": requirements,
            "deadline": cls._extract_deadline(description),
            "recommended_actions": actions,
            "responsible_team": team,
            "priority": cls._risk_to_priority(risk),
            "analysis_date": datetime.now().isoformat(),
            "source": source_name
        }
    
    @staticmethod
    def _extract_key_requirements(title: str, description: str) -> List[str]:
        """Extract key requirements from update"""
        requirements = []
        combined = f"{title}\n{description}"
        
        # Look for phrases indicating requirements
        requirement_phrases = [
            "must", "required", "need to", "shall", "requirement",
            "must be", "should", "recommended"
        ]
        
        # Split into sentences and find those with requirements
        sentences = combined.split('.')
        for sentence in sentences:
            if any(phrase in sentence.lower() for phrase in requirement_phrases):
                req = sentence.strip()
                if req and len(req) > 10:
                    requirements.append(req)
        
        return requirements[:5]  # Top 5 requirements
    
    @staticmethod
    def _extract_deadline(text: str) -> str:
        """Extract deadline information if present"""
        text_lower = text.lower()
        
        # Look for date-related keywords
        if "immediately" in text_lower or "urgent" in text_lower:
            return "Immediate / Within 1-5 days"
        elif "within" in text_lower and ("days" in text_lower or "weeks" in text_lower):
            # Extract mentioned timeframe
            if "within 30" in text_lower or "within 60" in text_lower:
                return "30-60 days"
            elif "within 90" in text_lower:
                return "90 days"
        elif "january" in text_lower or "february" in text_lower or "march" in text_lower:
            return "Q1 2026"
        elif "april" in text_lower or "may" in text_lower or "june" in text_lower:
            return "Q2 2026"
        
        return "Not specified - review source for timeline"
    
    @staticmethod
    def _risk_to_priority(risk: RiskLevel) -> str:
        """Convert risk level to priority"""
        mapping = {
            RiskLevel.CRITICAL: "CRITICAL - Immediate Action Required",
            RiskLevel.HIGH: "HIGH - Address within 15-30 days",
            RiskLevel.MEDIUM: "MEDIUM - Address within 30-60 days",
            RiskLevel.LOW: "LOW - Monitor and plan implementation"
        }
        return mapping.get(risk, "MEDIUM")
    
    @staticmethod
    def _assign_responsible_team(area: str, risk: RiskLevel) -> str:
        """Assign responsible team based on area and risk"""
        team_assignments = {
            "hipaa": "Chief Compliance Officer + IT Security Team",
            "audit": "Audit Manager + Revenue Cycle Director",
            "coding": "Coding Compliance Manager + Revenue Cycle",
            "documentation": "Medical Records Director + Clinical Leaders",
            "reporting": "Quality and Compliance Team",
            "baa": "Compliance Officer + Procurement",
        }
        
        team = team_assignments.get(area, "Compliance Office")
        
        if risk in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            team += " (Report to Board)"
        
        return team
    
    @classmethod
    def generate_compliance_report(cls, analysis: Dict) -> str:
        """Generate a formatted compliance analysis report"""
        report = f"""
COMPLIANCE REGULATORY UPDATE ANALYSIS
=====================================
Type: {analysis["compliance_type"].upper()}
Risk Level: {analysis["risk_level"].upper()} - {analysis["priority"]}
Affected Departments: {", ".join(analysis["affected_departments"])}

KEY REQUIREMENTS:
{chr(10).join(f"• {req}" for req in analysis["key_requirements"])}

RECOMMENDED ACTIONS:
{chr(10).join(f"{i+1}. {action}" for i, action in enumerate(analysis["recommended_actions"][:7]))}

Deadline: {analysis["deadline"]}
Responsible Team: {analysis["responsible_team"]}
Analysis Date: {analysis["analysis_date"]}
Source: {analysis.get("source", "Unknown")}
"""
        return report
