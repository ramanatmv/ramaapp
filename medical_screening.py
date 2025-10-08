"""
Hybrid Medical Screening System
- Hard-coded safety gates for absolute contraindications
- LLM-enhanced risk assessment for nuanced cases
"""

import logging
from typing import Dict, List, Tuple
from dataclasses import dataclass
import google.generativeai as genai
import os

logger = logging.getLogger(__name__)
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

@dataclass
class MedicalScreeningResult:
    risk_level: str  # 'low', 'moderate', 'high', 'critical'
    clearance_required: bool
    absolute_contraindications: List[str]
    relative_contraindications: List[str]
    risk_factors: List[str]
    specific_recommendations: List[str]
    professional_referrals: List[str]
    can_generate_plan: bool
    reasoning: str

class HybridMedicalScreener:
    """
    Combines rule-based safety gates with LLM-enhanced assessment.
    """
    
    # ACSM cardiovascular risk factors
    CV_RISK_FACTORS = {
        'age': {'male': 45, 'female': 55},
        'keywords': [
            'hypertension', 'high blood pressure', 'cholesterol',
            'diabetes', 'prediabetic', 'smoking', 'smoker',
            'family history heart', 'sedentary', 'obesity'
        ]
    }
    
    # Absolute contraindications - NO PLAN GENERATION
    ABSOLUTE_CONTRAINDICATIONS = {
        'cardiovascular': [
            'recent heart attack', 'heart attack <6 months',
            'unstable angina', 'uncontrolled arrhythmia',
            'severe heart failure', 'active myocarditis',
            'severe aortic stenosis'
        ],
        'pulmonary': [
            'acute pulmonary embolism', 'severe copd exacerbation'
        ],
        'metabolic': [
            'uncontrolled diabetes', 'diabetic ketoacidosis',
            'severe hypoglycemia', 'a1c >10'
        ],
        'neurological': [
            'recent stroke <3 months', 'uncontrolled seizures',
            'severe balance disorder'
        ],
        'musculoskeletal': [
            'active fracture', 'severe osteoporosis with fracture risk',
            'recent major surgery <3 months'
        ],
        'pregnancy': [
            'pregnancy complications', 'preeclampsia',
            'placenta previa', 'high-risk pregnancy'
        ],
        'other': [
            'active cancer treatment', 'severe anemia',
            'acute infection', 'fever'
        ]
    }
    
    # Relative contraindications - PLAN WITH MODIFICATIONS
    RELATIVE_CONTRAINDICATIONS = {
        'controlled_conditions': [
            'controlled diabetes', 'controlled hypertension',
            'well-managed asthma', 'stable heart condition'
        ],
        'past_injuries': [
            'previous knee injury', 'history of stress fracture',
            'chronic back pain', 'old surgery >6 months'
        ],
        'lifestyle': [
            'pregnancy <6 months', 'breastfeeding',
            'shift work', 'high stress'
        ]
    }
    
    def __init__(self):
        self.llm = genai.GenerativeModel('gemini-2.0-flash')
    
    def screen_user(self, form_data: dict) -> MedicalScreeningResult:
        """
        Perform medical screening on user data.
        
        Args:
            form_data: Raw form data (values can be strings or lists)
            
        Returns:
            MedicalScreeningResult with risk assessment
        """
        
        # Safe extraction helper
        def safe_get(key, default=''):
            """Safely extract value handling both list and string formats"""
            value = form_data.get(key, default)
            if isinstance(value, list):
                return value[0] if value else default
            return value if value else default
        
        try:
            # Extract health data safely
            health_conditions = safe_get('health_conditions', '').lower()
            mobility_restrictions = safe_get('mobility_restrictions', '').lower()
            medications = safe_get('medications', '').lower()
            
            # Age and BMI
            age_str = safe_get('age', '0')
            age = int(age_str) if age_str else 0
            
            bmi_category = safe_get('bmi_category', 'normal').lower()
            
            # Additional health info
            chest_pain = safe_get('chest_pain', 'no').lower()
            shortness_of_breath = safe_get('shortness_of_breath', 'no').lower()
            dizziness = safe_get('dizziness', 'no').lower()
            
            # Combine health text for analysis
            combined_health_text = f"{health_conditions} {mobility_restrictions} {medications} {chest_pain} {shortness_of_breath} {dizziness}".lower()
            gender = safe_get('gender', 'unknown').lower()
            
            logger.info(f"Screening: age={age}, conditions={health_conditions[:50] if health_conditions else 'none'}")
            
            # Initialize screening result
            absolute_contraindications = []
            relative_contraindications = []
            risk_factors = []
            specific_recommendations = []
            professional_referrals = set()
            
            clearance_required = False
            can_generate_plan = True
            risk_level = 'low'
            
            # Step 1: Check absolute contraindications (hard-coded, no LLM)
            absolute_contras = self._check_absolute_contraindications(combined_health_text)
            
            if absolute_contras:
                logger.critical(f"ABSOLUTE CONTRAINDICATIONS DETECTED: {absolute_contras}")
                return MedicalScreeningResult(
                    risk_level='critical',
                    clearance_required=True,
                    absolute_contraindications=absolute_contras,
                    relative_contraindications=[],
                    risk_factors=[],
                    specific_recommendations=[
                        'Exercise plan cannot be generated without medical clearance',
                        'Consult physician before starting any exercise program'
                    ],
                    professional_referrals=self._get_specialist_referrals(absolute_contras),
                    can_generate_plan=False,
                    reasoning=f"Detected absolute contraindications per ACSM guidelines: {', '.join(absolute_contras)}"
                )
            
            # Step 2: Count ACSM cardiovascular risk factors
            cv_risk_factors = self._count_cv_risk_factors(age, gender, combined_health_text)
            
            # Step 3: Check relative contraindications
            relative_contras = self._check_relative_contraindications(combined_health_text)
            
            # Step 4: LLM-enhanced nuanced assessment
            llm_assessment = self._llm_enhanced_assessment(
                age, gender, health_conditions, mobility_restrictions,
                cv_risk_factors, relative_contras
            )
            
            # Step 5: Determine final risk level and clearance requirement
            risk_level, clearance_required = self._determine_risk_level(
                cv_risk_factors, relative_contras, llm_assessment
            )
            
            return MedicalScreeningResult(
                risk_level=risk_level,
                clearance_required=clearance_required,
                absolute_contraindications=[],
                relative_contraindications=relative_contras,
                risk_factors=cv_risk_factors,
                specific_recommendations=llm_assessment.get('recommendations', []),
                professional_referrals=llm_assessment.get('referrals', []),
                can_generate_plan=True,  # Can generate but with modifications
                reasoning=llm_assessment.get('reasoning', '')
            )
        
        except Exception as e:
            logger.error(f"Medical screening failed: {e}")
            # Return conservative result on error
            return MedicalScreeningResult(
                risk_level='moderate',
                clearance_required=True,
                absolute_contraindications=[],
                relative_contraindications=[],
                risk_factors=[],
                specific_recommendations=['Medical clearance recommended due to screening limitations'],
                professional_referrals=['Primary care physician'],
                can_generate_plan=False,
                reasoning=f"Screening error occurred: {str(e)}"
            )
    
    def _check_absolute_contraindications(self, health_text: str) -> List[str]:
        """Hard-coded safety gate - no LLM involved."""
        found = []
        
        for category, conditions in self.ABSOLUTE_CONTRAINDICATIONS.items():
            for condition in conditions:
                # Use flexible matching
                condition_keywords = condition.split()
                if all(keyword in health_text for keyword in condition_keywords[:2]):
                    found.append(f"{category}: {condition}")
        
        return found
    
    def _count_cv_risk_factors(self, age: int, gender: str, health_text: str) -> List[str]:
        """Count ACSM cardiovascular risk factors."""
        factors = []
        
        # Age criteria
        if (gender == 'male' and age >= 45) or (gender == 'female' and age >= 55):
            factors.append(f"Age ≥ {45 if gender == 'male' else 55} years")
        
        # Check for risk factor keywords
        for keyword in self.CV_RISK_FACTORS['keywords']:
            if keyword in health_text:
                factors.append(keyword.replace('_', ' ').title())
        
        return factors
    
    def _check_relative_contraindications(self, health_text: str) -> List[str]:
        """Check for relative contraindications."""
        found = []
        
        for category, conditions in self.RELATIVE_CONTRAINDICATIONS.items():
            for condition in conditions:
                if condition in health_text:
                    found.append(condition)
        
        return found
    
    def _llm_enhanced_assessment(
        self, age: int, gender: str, 
        health_conditions: str, mobility_restrictions: str,
        cv_risk_factors: List[str], relative_contras: List[str]
    ) -> Dict:
        """
        Use LLM for nuanced assessment of relative contraindications.
        """
        
        prompt = f"""You are a clinical exercise physiologist conducting pre-participation screening per ACSM guidelines (2021).

USER PROFILE:
- Age: {age}, Gender: {gender}
- Health Conditions: {health_conditions if health_conditions else 'None reported'}
- Mobility Restrictions: {mobility_restrictions if mobility_restrictions else 'None reported'}
- CV Risk Factors (already counted): {len(cv_risk_factors)}
- Relative Contraindications Detected: {', '.join(relative_contras) if relative_contras else 'None'}

YOUR TASK:
1. Assess if medical clearance is needed (ACSM recommends clearance if ≥2 CV risk factors OR symptomatic)
2. Identify specific exercise modifications needed
3. Recommend which specialists to consult (be SPECIFIC - not just "doctor")
4. Rate overall exercise readiness: 'ready', 'ready_with_modifications', 'clearance_recommended'

CRITICAL: Do NOT diagnose or offer medical advice. Frame as "per ACSM guidelines" or "research suggests."

Return ONLY JSON:
{{
    "clearance_needed": true/false,
    "readiness": "ready" | "ready_with_modifications" | "clearance_recommended",
    "recommendations": ["specific modification 1", "modification 2"],
    "referrals": ["Board-certified cardiologist (for CV screening)", "Physical therapist (for movement assessment)"],
    "reasoning": "Brief clinical reasoning based on ACSM criteria"
}}
"""
        
        try:
            response = self.llm.generate_content(prompt)
            response_text = response.text.strip()
            
            # Clean JSON
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            elif response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            import json
            assessment = json.loads(response_text.strip())
            return assessment
            
        except Exception as e:
            logger.error(f"LLM assessment failed: {e}")
            # Fallback to conservative assessment
            return {
                "clearance_needed": len(cv_risk_factors) >= 2,
                "readiness": "clearance_recommended" if len(cv_risk_factors) >= 2 else "ready_with_modifications",
                "recommendations": ["Start conservatively", "Monitor for symptoms"],
                "referrals": ["Primary care physician"],
                "reasoning": "Conservative recommendation due to assessment limitations"
            }
    
    def _determine_risk_level(
        self, cv_risk_factors: List[str], 
        relative_contras: List[str],
        llm_assessment: Dict
    ) -> Tuple[str, bool]:
        """
        Determine final risk level and clearance requirement.
        """
        
        # ACSM 2021 guidelines: ≥2 risk factors = moderate risk, recommend clearance
        if len(cv_risk_factors) >= 2:
            return 'high', True
        elif len(cv_risk_factors) == 1 or relative_contras:
            return 'moderate', llm_assessment.get('clearance_needed', False)
        else:
            return 'low', False
    
    def _get_specialist_referrals(self, absolute_contras: List[str]) -> List[str]:
        """Map contraindications to specific specialist types."""
        referrals = set()
        
        for contra in absolute_contras:
            if 'heart' in contra or 'cardiac' in contra:
                referrals.add('Board-certified cardiologist')
            elif 'diabetes' in contra or 'metabolic' in contra:
                referrals.add('Endocrinologist')
            elif 'stroke' in contra or 'neurological' in contra:
                referrals.add('Neurologist')
            elif 'pregnancy' in contra:
                referrals.add('Obstetrician (OB-GYN)')
            elif 'fracture' in contra or 'surgery' in contra:
                referrals.add('Orthopedic surgeon or Physical therapist')
        
        if not referrals:
            referrals.add('Primary care physician')
        
        return list(referrals)

# Global instance
medical_screener = HybridMedicalScreener()