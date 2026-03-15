"""
Medical Safety Analyzer
Analyzes medical safety updates including drug recalls, device alerts, and outbreak alerts.
Extracts affected products, populations, and clinical actions.
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum


class SafetyAlertType(str, Enum):
    """Types of medical safety alerts"""
    DRUG_RECALL = "drug_recall"
    DEVICE_ALERT = "device_alert"
    MEDICATION_SAFETY = "medication_safety"
    OUTBREAK_ALERT = "outbreak_alert"
    GUIDELINE_UPDATE = "guideline_update"
    INFECTION_CONTROL = "infection_control"


class SaferySeverity(str, Enum):
    """Severity of safety alerts"""
    INFORMATIONAL = "informational"
    WARNING = "warning"
    SERIOUS = "serious"
    CRITICAL = "critical"


class MedicalSafetyAnalyzer:
    """Analyzes medical safety regulatory updates and alerts"""
    
    # Alert type detection keywords
    RECALL_KEYWORDS = [
        "recall", "withdrawn", "removed from market", "product recall",
        "batch recall", "lot recall", "contamination", "defective",
        "manufacturing issue", "quality issue"
    ]
    
    DEVICE_KEYWORDS = [
        "device", "equipment", "implant", "hardware", "malfunction",
        "failure", "device failure", "equipment failure", "sensor",
        "monitor", "pump", "valve", "stent"
    ]
    
    DRUG_KEYWORDS = [
        "drug", "medication", "medicine", "pharmaceutical", "pill",
        "capsule", "injection", "infusion", "adverse effect",
        "side effect", "contraindication", "toxicity"
    ]
    
    OUTBREAK_KEYWORDS = [
        "outbreak", "epidemic", "pandemic", "communicable disease",
        "infectious disease", "disease surveillance", "case report",
        "cluster", "emerging infection", "nosocomial"
    ]
    
    SEVERITY_KEYWORDS = {
        SaferySeverity.CRITICAL: [
            "death", "deaths", "fatal", "lethal", "serious injury",
            "permanent disability", "life-threatening", "critical",
            "emergency", "emergency response", "rapid"
        ],
        SaferySeverity.SERIOUS: [
            "serious", "hospitalization", "severe", "adverse event",
            "complication", "requiring treatment", "significant injury"
        ],
        SaferySeverity.WARNING: [
            "warning", "caution", "precaution", "monitoring",
            "observation", "potential risk", "risk for"
        ],
        SaferySeverity.INFORMATIONAL: [
            "informational", "update", "notice", "notification",
            "reminder", "guidance"
        ]
    }
    
    @staticmethod
    def _detect_alert_type(text: str) -> SafetyAlertType:
        """Detect the type of safety alert"""
        text_lower = text.lower()
        
        if any(kw in text_lower for kw in MedicalSafetyAnalyzer.RECALL_KEYWORDS):
            if any(kw in text_lower for kw in MedicalSafetyAnalyzer.DRUG_KEYWORDS):
                return SafetyAlertType.DRUG_RECALL
            elif any(kw in text_lower for kw in MedicalSafetyAnalyzer.DEVICE_KEYWORDS):
                return SafetyAlertType.DEVICE_ALERT
            return SafetyAlertType.DRUG_RECALL
        
        if any(kw in text_lower for kw in MedicalSafetyAnalyzer.DEVICE_KEYWORDS):
            return SafetyAlertType.DEVICE_ALERT
        
        if any(kw in text_lower for kw in MedicalSafetyAnalyzer.OUTBREAK_KEYWORDS):
            return SafetyAlertType.OUTBREAK_ALERT
        
        if any(kw in text_lower for kw in MedicalSafetyAnalyzer.DRUG_KEYWORDS):
            return SafetyAlertType.MEDICATION_SAFETY
        
        return SafetyAlertType.GUIDELINE_UPDATE
    
    @staticmethod
    def _assess_severity(text: str) -> SaferySeverity:
        """Assess severity level of the alert"""
        text_lower = text.lower()
        
        for severity in [SaferySeverity.CRITICAL, SaferySeverity.SERIOUS, 
                        SaferySeverity.WARNING, SaferySeverity.INFORMATIONAL]:
            keywords = MedicalSafetyAnalyzer.SEVERITY_KEYWORDS.get(severity, [])
            if any(kw in text_lower for kw in keywords):
                return severity
        
        return SaferySeverity.WARNING
    
    @staticmethod
    def _extract_affected_products(title: str, description: str) -> List[Dict]:
        """Extract product names and details from alert"""
        products = []
        combined = f"{title}\n{description}"
        
        # Look for product names (usually capitalized or in quotes)
        import re
        
        # Pattern for quoted text
        quoted = re.findall(r'"([^"]+)"', combined)
        for item in quoted:
            products.append({
                "name": item,
                "type": "product_name",
                "confidence": "high"
            })
        
        # Pattern for batch/lot numbers
        batches = re.findall(r'(?:Batch|Lot|Batch No\.?|Lot No\.?)\s*[:\-]?\s*([A-Z0-9\-]+)', combined, re.IGNORECASE)
        for batch in batches:
            products.append({
                "name": batch,
                "type": "batch_number",
                "confidence": "high"
            })
        
        # Pattern for NDC codes
        ndcs = re.findall(r'(?:NDC|National Drug Code)\s*[:\-]?\s*([\d\-]+)', combined, re.IGNORECASE)
        for ndc in ndcs:
            products.append({
                "name": ndc,
                "type": "ndc_code",
                "confidence": "high"
            })
        
        return products
    
    @staticmethod
    def _extract_affected_populations(description: str) -> List[str]:
        """Extract patient populations affected by the alert"""
        populations = []
        text_lower = description.lower()
        
        population_keywords = {
            "pediatric": ["pediatric", "children", "child", "infant", "neonatal", "neonate"],
            "geriatric": ["elderly", "geriatric", "aging", "older adults", "seniors"],
            "pregnant": ["pregnant", "pregnancy", "pregnant women", "prenatal", "maternal"],
            "diabetic": ["diabetic", "diabetes", "hyperglycemic", "insulin-dependent"],
            "cardiac": ["cardiac", "heart disease", "heart failure", "coronary", "cardiovascular"],
            "renal": ["renal", "kidney", "kidney disease", "renal failure", "dialysis"],
            "hepatic": ["hepatic", "liver", "liver disease", "cirrhosis"],
            "immunocompromised": ["immunocompromised", "immune disorder", "HIV", "AIDS", "transplant"],
            "oncology": ["oncology", "cancer", "chemotherapy", "tumor", "malignancy"],
        }
        
        for pop, keywords in population_keywords.items():
            if any(kw in text_lower for kw in keywords):
                populations.append(pop)
        
        return populations if populations else ["General population"]
    
    @staticmethod
    def _extract_clinical_actions(alert_type: SafetyAlertType) -> List[str]:
        """Get recommended clinical actions based on alert type"""
        actions = {
            SafetyAlertType.DRUG_RECALL: [
                "IMMEDIATE: Stop using affected medication batches",
                "Verify inventory against recall lot/batch numbers",
                "Identify and contact patients who received recalled medication",
                "Document patient notifications with date and method",
                "Work with pharmacy to obtain replacements",
                "Report adverse events to FDA MedWatch if observed",
                "Update electronic health records with recall information"
            ],
            SafetyAlertType.DEVICE_ALERT: [
                "IMMEDIATE: Cease use of affected device model/serial numbers",
                "Secure all affected equipment to prevent use",
                "Inventory check for affected devices in use",
                "Identify patients with implanted devices - notify clinicians",
                "Document device pull-out/returns",
                "Report any device failures observed to manufacturer",
                "Coordinate with biomedical engineering for device replacement"
            ],
            SafetyAlertType.OUTBREAK_ALERT: [
                "Alert infection prevention and occupational health",
                "Implement enhanced surveillance for suspected cases",
                "Review and activate isolation/PPE protocols",
                "Coordinate with public health authorities",
                "Screen staff for exposures",
                "Educate clinical staff on recognition and prevention",
                "Document all suspected and confirmed cases"
            ],
            SafetyAlertType.MEDICATION_SAFETY: [
                "Review prescribing patterns for affected medication",
                "Educate providers about new safety information",
                "Update pharmacy protocols and alerts",
                "Monitor patients currently on medication",
                "Consider therapeutic alternatives if appropriate",
                "Monitor for reported adverse events"
            ],
            SafetyAlertType.GUIDELINE_UPDATE: [
                "Review updated clinical guideline in detail",
                "Assess current practice alignment",
                "Update clinical pathways and protocols",
                "Educate clinical staff on changes",
                "Monitor compliance with new guideline",
                "Evaluate impact on patient outcomes",
                "Document educational activities"
            ]
        }
        
        return actions.get(alert_type, [
            "Review alert details",
            "Assess impact on operations",
            "Implement appropriate controls",
            "Monitor and document compliance"
        ])
    
    @classmethod
    def analyze_safety_alert(
        cls,
        title: str,
        description: str,
        source_name: str = "Unknown"
    ) -> Dict:
        """
        Analyze a medical safety regulatory alert
        
        Returns:
            {
                "alert_type": str,
                "severity": str,
                "affected_products": List[Dict],
                "affected_populations": List[str],
                "clinical_actions": List[str],
                "reporting_requirements": List[str],
                "timeline": str,
                "responsible_dept": str,
                "analysis_date": str
            }
        """
        combined_text = f"{title}\n{description}"
        
        # Detect alert type
        alert_type = cls._detect_alert_type(combined_text)
        
        # Assess severity
        severity = cls._assess_severity(combined_text)
        
        # Extract product information
        products = cls._extract_affected_products(title, description)
        
        # Extract affected populations
        populations = cls._extract_affected_populations(description)
        
        # Get clinical actions
        actions = cls._extract_clinical_actions(alert_type)
        
        # Extract timeline if mentioned
        timeline = cls._extract_timeline(description)
        
        return {
            "alert_type": alert_type.value,
            "severity": severity.value,
            "severity_priority": cls._severity_to_priority(severity),
            "affected_products": products,
            "affected_populations": populations,
            "clinical_actions": actions,
            "reporting_requirements": cls._get_reporting_requirements(alert_type),
            "timeline": timeline,
            "responsible_dept": cls._assign_clinical_dept(alert_type),
            "escalation_required": severity in [SaferySeverity.CRITICAL, SaferySeverity.SERIOUS],
            "analysis_date": datetime.now().isoformat(),
            "source": source_name
        }
    
    @staticmethod
    def _extract_timeline(text: str) -> str:
        """Extract timeline information from alert"""
        text_lower = text.lower()
        
        if "immediately" in text_lower or "urgent" in text_lower or "emergency" in text_lower:
            return "Immediate (within 24 hours)"
        elif "within 24" in text_lower:
            return "Within 24 hours"
        elif "within 48" in text_lower:
            return "Within 48 hours"
        elif "within 7" in text_lower or "within one week" in text_lower:
            return "Within 7 days"
        elif "within 15" in text_lower or "within two weeks" in text_lower:
            return "Within 15 days"
        elif "recall" in text_lower:
            return "Per FDA/manufacturer timeline (typically 15-30 days)"
        
        return "Follow source guidance"
    
    @staticmethod
    def _severity_to_priority(severity: SaferySeverity) -> str:
        """Convert severity to action priority"""
        mapping = {
            SaferySeverity.CRITICAL: "P0 - IMMEDIATE ACTION REQUIRED",
            SaferySeverity.SERIOUS: "P1 - URGENT (within 24 hours)",
            SaferySeverity.WARNING: "P2 - IMPORTANT (within 1-3 days)",
            SaferySeverity.INFORMATIONAL: "P3 - ROUTINE (within 1 week)",
        }
        return mapping.get(severity, "P2 - IMPORTANT")
    
    @staticmethod
    def _assign_clinical_dept(alert_type: SafetyAlertType) -> str:
        """Assign responsible clinical department"""
        dept_assignments = {
            SafetyAlertType.DRUG_RECALL: "Pharmacy + Medical Staff",
            SafetyAlertType.DEVICE_ALERT: "Biomedical Engineering + Clinical Engineering + Surgery",
            SafetyAlertType.OUTBREAK_ALERT: "Infection Prevention + Occupational Health + Emergency Dept",
            SafetyAlertType.MEDICATION_SAFETY: "Pharmacy + Medical Staff",
            SafetyAlertType.GUIDELINE_UPDATE: "Medical Staff + Department Leadership",
            SafetyAlertType.INFECTION_CONTROL: "Infection Prevention + Epidemiology",
        }
        return dept_assignments.get(alert_type, "Clinical Operations")
    
    @staticmethod
    def _get_reporting_requirements(alert_type: SafetyAlertType) -> List[str]:
        """Get reporting requirements based on alert type"""
        requirements = {
            SafetyAlertType.DRUG_RECALL: [
                "FDA MedWatch report (if adverse events observed)",
                "Manufacturer notification of product receipt/usage",
                "Hospital incident/hazard reporting",
                "Staff injury reporting if applicable"
            ],
            SafetyAlertType.DEVICE_ALERT: [
                "FDA MedWatch report (if device failure caused injury)",
                "Manufacturer adverse event notification",
                "Biomedical engineering failure analysis",
                "Hospital incident reporting"
            ],
            SafetyAlertType.OUTBREAK_ALERT: [
                "Public Health Department disease reporting (within 24 hours typically)",
                "CDC case reporting if notifiable disease",
                "Healthcare-associated infection reporting",
                "Staff exposure reporting",
                "Hospital epidemiology documentation"
            ],
            SafetyAlertType.MEDICATION_SAFETY: [
                "FDA MedWatch (if serious adverse event observed)",
                "Pharmacy adverse drug event reporting",
                "Hospital medication error/safety reporting"
            ]
        }
        
        return requirements.get(alert_type, [
            "Hospital safety reporting",
            "Incident documentation"
        ])
    
    @classmethod
    def generate_safety_alert_report(cls, analysis: Dict) -> str:
        """Generate formatted safety analysis report"""
        report = f"""
MEDICAL SAFETY ALERT ANALYSIS
==============================
Alert Type: {analysis["alert_type"].upper()}
Severity: {analysis["severity"].upper()} - {analysis["severity_priority"]}
Escalation Required: {"YES - Notify Leadership" if analysis["escalation_required"] else "No"}

AFFECTED PRODUCTS:
{chr(10).join(f"• {p.get('name')} [{p.get('type')}]" for p in analysis["affected_products"]) if analysis["affected_products"] else "• Generic/Unspecified"}

AFFECTED POPULATIONS:
{chr(10).join(f"• {pop}" for pop in analysis["affected_populations"])}

IMMEDIATE CLINICAL ACTIONS:
{chr(10).join(f"{i+1}. {action}" for i, action in enumerate(analysis["clinical_actions"][:5]))}

REPORTING REQUIREMENTS:
{chr(10).join(f"• {req}" for req in analysis["reporting_requirements"])}

Timeline: {analysis["timeline"]}
Responsible Department: {analysis["responsible_dept"]}
Analysis Date: {analysis["analysis_date"]}
Source: {analysis.get("source", "Unknown")}
"""
        return report
