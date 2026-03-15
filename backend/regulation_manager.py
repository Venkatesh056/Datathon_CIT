"""
Regulation Source Manager
Centralized configuration for regulatory sources, categorized by intent.
Tags each source with category (reimbursement_policy, compliance_regulation, medical_safety_update, clinical_guideline_update)
"""

from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime

class RegulationCategory(str, Enum):
    """Categories of regulatory updates"""
    REIMBURSEMENT_POLICY = "reimbursement_policy"
    COMPLIANCE_REGULATION = "compliance_regulation"
    MEDICAL_SAFETY_UPDATE = "medical_safety_update"
    CLINICAL_GUIDELINE_UPDATE = "clinical_guideline_update"


class RegulatorySource:
    """Represents a regulatory source with metadata"""
    def __init__(
        self,
        source_id: str,
        name: str,
        category: RegulationCategory,
        url: str,
        organization: str,
        description: str,
        check_interval_minutes: int = 60,
        active: bool = True,
        aliases: Optional[List[str]] = None
    ):
        self.source_id = source_id
        self.name = name
        self.category = category
        self.url = url
        self.organization = organization
        self.description = description
        self.check_interval_minutes = check_interval_minutes
        self.active = active
        self.aliases = aliases or []
        self.last_checked = None
        self.last_found_count = 0

    def to_dict(self):
        return {
            "source_id": self.source_id,
            "name": self.name,
            "category": self.category.value,
            "url": self.url,
            "organization": self.organization,
            "description": self.description,
            "check_interval_minutes": self.check_interval_minutes,
            "active": self.active,
            "aliases": self.aliases,
            "last_checked": self.last_checked.isoformat() if self.last_checked else None,
            "last_found_count": self.last_found_count
        }


class RegulationSourceManager:
    """Manages all regulatory sources across 3 categories"""
    
    SOURCES = {
        # REIMBURSEMENT POLICY - Insurance Payers
        "united_health": RegulatorySource(
            source_id="united_health",
            name="UnitedHealth",
            category=RegulationCategory.REIMBURSEMENT_POLICY,
            url="https://www.unitedhealthcare.com/policy-updates",
            organization="UnitedHealth",
            description="Major health insurance payer - reimbursement policy updates",
            aliases=["UnitedHealth", "UnitedHealthcare", "UHC"],
        ),
        "aetna": RegulatorySource(
            source_id="aetna",
            name="Aetna",
            category=RegulationCategory.REIMBURSEMENT_POLICY,
            url="https://www.aetna.com/health-care-professionals/clinical-policy-bulletins.html",
            organization="Aetna",
            description="Major health insurance payer - coverage and reimbursement policies",
            aliases=["Aetna", "Aetna Inc"],
        ),
        "bcbs": RegulatorySource(
            source_id="bcbs",
            name="Blue Cross Blue Shield",
            category=RegulationCategory.REIMBURSEMENT_POLICY,
            url="https://www.bcbs.com/provider-updates",
            organization="BCBS",
            description="Multi-state HMO/PPO plans - medical policy updates",
            aliases=["BCBS", "BlueCross", "Blue Cross Blue Shield", "Anthem"],
        ),
        "cms": RegulatorySource(
            source_id="cms",
            name="CMS (Medicare)",
            category=RegulationCategory.REIMBURSEMENT_POLICY,
            url="https://www.cms.gov/newsroom",
            organization="CMS",
            description="Centers for Medicare & Medicaid Services - fee schedule and coverage updates",
            aliases=["CMS", "Medicare", "Medicaid"],
        ),
        "medicaid": RegulatorySource(
            source_id="medicaid",
            name="Medicaid",
            category=RegulationCategory.REIMBURSEMENT_POLICY,
            url="https://www.medicaid.gov/",
            organization="CMS",
            description="State Medicaid programs - coverage and reimbursement policy changes",
            aliases=["Medicaid", "State Medicaid"],
        ),

        # COMPLIANCE REGULATION - Government Compliance
        "hipaa": RegulatorySource(
            source_id="hipaa",
            name="HIPAA Compliance",
            category=RegulationCategory.COMPLIANCE_REGULATION,
            url="https://www.hhs.gov/hipaa/",
            organization="HHS - Office for Civil Rights",
            description="Health Insurance Portability and Accountability Act requirements",
            check_interval_minutes=720,  # Check less frequently
            aliases=["HIPAA", "HHS Privacy Rule"],
        ),
        "oig_exclusions": RegulatorySource(
            source_id="oig_exclusions",
            name="OIG Exclusions",
            category=RegulationCategory.COMPLIANCE_REGULATION,
            url="https://oig.hhs.gov/exclusions/",
            organization="HHS - OIG",
            description="Office of Inspector General exclusions list for billing violations",
            check_interval_minutes=1440,
            aliases=["OIG Exclusions", "OIG List"],
        ),
        "ncci_edits": RegulatorySource(
            source_id="ncci_edits",
            name="NCCI Bundling Edits",
            category=RegulationCategory.COMPLIANCE_REGULATION,
            url="https://www.cms.gov/ncci",
            organization="CMS",
            description="National Correct Coding Initiative bundling and coding compliance",
            check_interval_minutes=1440,
            aliases=["NCCI Edits", "Correct Coding Initiative"],
        ),
        "joint_commission": RegulatorySource(
            source_id="joint_commission",
            name="TJC Standards",
            category=RegulationCategory.COMPLIANCE_REGULATION,
            url="https://www.jointcommission.org/",
            organization="The Joint Commission",
            description="Accreditation and patient safety compliance standards",
            check_interval_minutes=1440,
            aliases=["Joint Commission", "TJC", "JCAHO"],
        ),

        # MEDICAL SAFETY - FDA/CDC Safety Alerts
        "fda": RegulatorySource(
            source_id="fda",
            name="FDA Safety Alerts",
            category=RegulationCategory.MEDICAL_SAFETY_UPDATE,
            url="https://www.fda.gov/safety/",
            organization="FDA",
            description="Drug recalls, device alerts, safety communications",
            check_interval_minutes=360,  # Check every 6 hours
            aliases=["FDA", "Food and Drug Administration"],
        ),
        "cdc": RegulatorySource(
            source_id="cdc",
            name="CDC Outbreak Alerts",
            category=RegulationCategory.MEDICAL_SAFETY_UPDATE,
            url="https://www.cdc.gov/",
            organization="CDC",
            description="Communicable disease surveillance, outbreak alerts, guidelines",
            check_interval_minutes=360,
            aliases=["CDC", "Centers for Disease Control"],
        ),
        "who": RegulatorySource(
            source_id="who",
            name="WHO Health Alerts",
            category=RegulationCategory.MEDICAL_SAFETY_UPDATE,
            url="https://www.who.int/",
            organization="WHO",
            description="World Health Organization - global health emergencies and guidelines",
            check_interval_minutes=1440,
            aliases=["WHO", "World Health Organization"],
        ),
        "patientsafety": RegulatorySource(
            source_id="patientsafety",
            name="Patient Safety Alerts",
            category=RegulationCategory.MEDICAL_SAFETY_UPDATE,
            url="https://www.ismp.org/",
            organization="ISMP",
            description="Institute for Safe Medication Practices - safety alerts and guidance",
            check_interval_minutes=360,
            aliases=["ISMP", "Patient Safety", "Medication Safety"],
        ),

        # CLINICAL GUIDELINES - Best Practice Updates
        "acc": RegulatorySource(
            source_id="acc",
            name="ACC/AHA Guidelines",
            category=RegulationCategory.CLINICAL_GUIDELINE_UPDATE,
            url="https://www.acc.org/guidelines",
            organization="American College of Cardiology",
            description="Clinical practice guidelines for cardiology and cardiovascular care",
            check_interval_minutes=1440,
            aliases=["ACC", "AHA", "American College of Cardiology"],
        ),
        "asco": RegulatorySource(
            source_id="asco",
            name="ASCO Guidelines",
            category=RegulationCategory.CLINICAL_GUIDELINE_UPDATE,
            url="https://www.asco.org/research-guidelines",
            organization="ASCO",
            description="Oncology clinical practice guidelines and research updates",
            check_interval_minutes=1440,
            aliases=["ASCO", "American Society of Clinical Oncology"],
        ),
        "idsa": RegulatorySource(
            source_id="idsa",
            name="IDSA Guidelines",
            category=RegulationCategory.CLINICAL_GUIDELINE_UPDATE,
            url="https://www.idsociety.org/guidelines/",
            organization="IDSA",
            description="Infectious disease clinical practice guidelines",
            check_interval_minutes=1440,
            aliases=["IDSA", "Infectious Diseases Society of America"],
        ),
    }

    @classmethod
    def get_all_sources(cls) -> List[Dict]:
        """Get all sources as dictionaries"""
        return [source.to_dict() for source in cls.SOURCES.values()]

    @classmethod
    def get_sources_by_category(cls, category: RegulationCategory) -> List[Dict]:
        """Get all sources for a specific category"""
        return [
            source.to_dict()
            for source in cls.SOURCES.values()
            if source.category == category and source.active
        ]

    @classmethod
    def get_active_sources(cls) -> List[Dict]:
        """Get all active sources"""
        return [source.to_dict() for source in cls.SOURCES.values() if source.active]

    @classmethod
    def get_source_by_id(cls, source_id: str) -> Optional[Dict]:
        """Get a specific source by ID"""
        if source_id in cls.SOURCES:
            return cls.SOURCES[source_id].to_dict()
        return None

    @classmethod
    def get_source_by_name(cls, name: str) -> Optional[Dict]:
        """Find source by name or alias"""
        name_lower = name.lower().strip()
        for source in cls.SOURCES.values():
            if source.name.lower() == name_lower:
                return source.to_dict()
            for alias in source.aliases:
                if alias.lower() == name_lower:
                    return source.to_dict()
        return None

    @classmethod
    def get_categories(cls) -> List[str]:
        """Get all category names"""
        return [cat.value for cat in RegulationCategory]

    @classmethod
    def categorize_update(cls, source_name: str, title: str, description: str) -> str:
        """Determine category based on source and keywords"""
        source = cls.get_source_by_name(source_name)
        if source:
            return source["category"]
        
        # Fallback: keyword-based categorization
        text = f"{title} {description}".lower()
        
        if any(kw in text for kw in ["recall", "alert", "safety", "adverse", "side effect", "alert", "outbreak"]):
            return RegulationCategory.MEDICAL_SAFETY_UPDATE.value
        elif any(kw in text for kw in ["hipaa", "privacy", "security", "compliance", "audit", "requirement"]):
            return RegulationCategory.COMPLIANCE_REGULATION.value
        elif any(kw in text for kw in ["guideline", "standard", "best practice", "recommendation"]):
            return RegulationCategory.CLINICAL_GUIDELINE_UPDATE.value
        else:
            return RegulationCategory.REIMBURSEMENT_POLICY.value

    @classmethod
    def update_source_metadata(cls, source_id: str, last_checked: datetime, found_count: int):
        """Update source check metadata"""
        if source_id in cls.SOURCES:
            cls.SOURCES[source_id].last_checked = last_checked
            cls.SOURCES[source_id].last_found_count = found_count
