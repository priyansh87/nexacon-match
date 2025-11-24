from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import google.generativeai as genai
import os
import json

# ================== INIT APP & MODEL ==================

app = FastAPI(
    title="Business–AI Matching Platform",
    version="3.0.0",
    description="APIs to generate questions, analyze AI companies, and match offline businesses."
)

# Configure Gemini (set GEMINI_API_KEY in your .env or environment)
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

# ================== CONSTANTS / ONTOLOGY ==================

BUSINESS_CATEGORIES = [
    "steels_and_metals",
    "industrial_wires",
    "food_processing",
    "real_estate",
    "pharma",
    "chemicals",
]

# Broad “need areas” you care about – you can extend this list
NEED_AREAS = [
    "automation",
    "inventory_management",
    "quality_control",
    "predictive_maintenance",
    "demand_forecasting",
    "supply_chain_optimization",
    "customer_support",
    "document_automation",
]

# ================== Pydantic MODELS ==================

# ---------- 1) GENERATE QUESTIONS ----------

class QuestionGenerationInput(BaseModel):
    business_type: str = Field(..., description="Type of offline business (e.g., 'steel plant')")
    field: str = Field(..., description="Industry field (e.g., 'steels and metals')")
    problem: str = Field(..., description="Short description of the main problem they are facing")


class QuestionGenerationOutput(BaseModel):
    category: str
    inferred_needs: List[str]
    questions: List[str]


# ---------- 2) ANALYZE AI COMPANY (STRONG / MEDIUM / WEAK AREAS) ----------

class AICompanyQAInput(BaseModel):
    company_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    questions: List[str]
    answers: List[str]


class AICompanyAnalysisOutput(BaseModel):
    company_id: Optional[str] = None
    name: str
    strong_areas: List[str]
    medium_areas: List[str]
    weak_areas: List[str]
    summary: str


# ---------- 3) MATCH OFFLINE BUSINESSES TO AI COMPANIES ----------

class OfflineBusiness(BaseModel):
    id: str
    name: str
    category: str
    needs: List[str]


class AICompanyProfile(BaseModel):
    id: str
    name: str
    strong_areas: List[str] = []
    medium_areas: List[str] = []
    weak_areas: List[str] = []


class MatchingInput(BaseModel):
    offline_businesses: List[OfflineBusiness]
    ai_companies: List[AICompanyProfile]
    min_matches_per_business: int = 5


class AICompanyMatch(BaseModel):
    company_id: str
    name: str
    score: float
    match_strength: str


class MatchingOutputItem(BaseModel):
    business_id: str
    business_name: str
    matches: List[AICompanyMatch]


class MatchingOutput(BaseModel):
    results: List[MatchingOutputItem]


# ================== HELPER FUNCTIONS ==================

def infer_category(field: str, business_type: str) -> str:
    text = f"{field} {business_type}".lower()
    if "wire" in text:
        return "industrial_wires"
    if "steel" in text or "metal" in text:
        return "steels_and_metals"
    if "food" in text or "dairy" in text or "processing" in text:
        return "food_processing"
    if "real estate" in text or "builder" in text or "construction" in text:
        return "real_estate"
    if "pharma" in text or "pharmaceutical" in text or "hospital" in text:
        return "pharma"
    if "chemical" in text:
        return "chemicals"
    # default: just return field as-is or "other"
    return "other"


def infer_needs_from_problem(problem: str) -> List[str]:
    p = problem.lower()
    needs = set()

    if any(k in p for k in ["manual", "labour", "labor", "slow process", "repetitive"]):
        needs.add("automation")

    if any(k in p for k in ["inventory", "stock", "warehouse", "out of stock", "overstock"]):
        needs.add("inventory_management")

    if any(k in p for k in ["defect", "quality", "rejection", "scrap", "qc"]):
        needs.add("quality_control")

    if any(k in p for k in ["breakdown", "downtime", "maintenance"]):
        needs.add("predictive_maintenance")

    if any(k in p for k in ["forecast", "demand", "sales prediction"]):
        needs.add("demand_forecasting")

    if any(k in p for k in ["supply chain", "logistics", "distribution"]):
        needs.add("supply_chain_optimization")

    if any(k in p for k in ["support", "queries", "complaint", "customer service"]):
        needs.add("customer_support")

    if any(k in p for k in ["document", "invoice", "paperwork"]):
        needs.add("document_automation")

    # fallback: if nothing detected, still return something generic
    if not needs:
        needs.add("automation")

    return list(needs)


def call_gemini_for_questions(biz: QuestionGenerationInput, category: str, needs: List[str]) -> List[str]:
    prompt = f"""
You are an expert business consultant.

Generate 10 precise, practical questions to ask an offline business owner.
Details:
- Business type: {biz.business_type}
- Field / Industry: {biz.field}
- Main problem: {biz.problem}
- Category (internal use): {category}
- Key needs (internal use): {", ".join(needs)}

Rules:
- Output ONLY the questions.
- One question per line.
- Do NOT number them (no "1.", "2.", etc).
- No extra text before or after.
"""

    response = model.generate_content(prompt)
    text = response.text.strip()

    # split by lines and clean
    questions = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # remove leading bullets or numbers if model still adds them
        if line[0] in "-•*":
            line = line[1:].strip()
        if len(line) > 3 and line[1:3] in [") ", ". "]:
            # e.g., "1) question" or "1. question"
            line = line[3:].strip()
        questions.append(line)

    return questions


def call_gemini_for_ai_company_analysis(payload: AICompanyQAInput) -> AICompanyAnalysisOutput:
    qa_pairs = "\n".join(
        [f"Q: {q}\nA: {a}" for q, a in zip(payload.questions, payload.answers)]
    )

    areas_str = ", ".join(NEED_AREAS)

    prompt = f"""
You are evaluating an AI / software company to understand where they are strong, medium, or weak.

Company name: {payload.name}
Description: {payload.description or "N/A"}

Below are the questions the company was asked and their answers:

{qa_pairs}

You must classify the company's capability into the following standardized areas ONLY:
{areas_str}

For each of these areas, decide if the company is:
- "strong"
- "medium"
- or "weak"
based on the description and Q/A.

Return JSON ONLY in this exact format:
{{
  "strong_areas": ["area1", "area2", ...],
  "medium_areas": ["area3", ...],
  "weak_areas": ["area4", ...],
  "summary": "One paragraph summary of the company's capabilities."
}}

If an area is not mentioned at all, assume "weak" by default, but you don't need to list every area explicitly in weak_areas; just the most relevant ones.
"""

    response = model.generate_content(prompt)
    raw = response.text.strip()

    # try to extract JSON
    # remove code fences if any
    if raw.startswith("```"):
        raw = raw.strip("`")
        # after stripping, there might be "json\n{...}"
        idx = raw.find("{")
        if idx != -1:
            raw = raw[idx:]

    try:
        data = json.loads(raw)
    except Exception:
        # fallback: if parsing fails, treat everything as summary
        data = {
            "strong_areas": [],
            "medium_areas": [],
            "weak_areas": [],
            "summary": raw,
        }

    return AICompanyAnalysisOutput(
        company_id=payload.company_id,
        name=payload.name,
        strong_areas=data.get("strong_areas", []),
        medium_areas=data.get("medium_areas", []),
        weak_areas=data.get("weak_areas", []),
        summary=data.get("summary", ""),
    )


def compute_match_score(needs: List[str], ai: AICompanyProfile) -> float:
    score = 0.0
    for need in needs:
        n = need.lower()
        if n in [a.lower() for a in ai.strong_areas]:
            score += 3.0
        elif n in [a.lower() for a in ai.medium_areas]:
            score += 2.0
        elif n in [a.lower() for a in ai.weak_areas]:
            score += 1.0
        else:
            score += 0.0
    return score


def score_to_strength(score: float, max_possible: float) -> str:
    if max_possible <= 0:
        return "low"
    ratio = score / max_possible
    if ratio >= 0.7:
        return "high"
    elif ratio >= 0.4:
        return "medium"
    else:
        return "low"


# ================== ROUTES ==================

# ---------- 1) GENERATE QUESTIONS FOR OFFLINE BUSINESS ----------

@app.post("/generate-questions", response_model=QuestionGenerationOutput)
def generate_questions(input_data: QuestionGenerationInput):
    category = infer_category(input_data.field, input_data.business_type)
    needs = infer_needs_from_problem(input_data.problem)

    try:
        questions = call_gemini_for_questions(input_data, category, needs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating questions: {e}")

    return QuestionGenerationOutput(
        category=category,
        inferred_needs=needs,
        questions=questions,
    )


# ---------- 2) ANALYZE AI COMPANY (STRONG / MEDIUM / WEAK) ----------

@app.post("/analyze-ai-company", response_model=AICompanyAnalysisOutput)
def analyze_ai_company(payload: AICompanyQAInput):
    if len(payload.questions) != len(payload.answers):
        raise HTTPException(
            status_code=400,
            detail="questions and answers list must have the same length.",
        )

    try:
        analysis = call_gemini_for_ai_company_analysis(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing AI company: {e}")

    return analysis


# ---------- 3) MATCH OFFLINE BUSINESSES WITH AI COMPANIES ----------

@app.post("/match-businesses", response_model=MatchingOutput)
def match_businesses(payload: MatchingInput):
    if not payload.ai_companies:
        raise HTTPException(status_code=400, detail="No AI companies provided.")

    results: List[MatchingOutputItem] = []

    for biz in payload.offline_businesses:
        scores: List[AICompanyMatch] = []
        max_possible = 3.0 * max(1, len(biz.needs))

        for ai in payload.ai_companies:
            s = compute_match_score(biz.needs, ai)
            strength = score_to_strength(s, max_possible)
            scores.append(
                AICompanyMatch(
                    company_id=ai.id,
                    name=ai.name,
                    score=s,
                    match_strength=strength,
                )
            )

        # sort by score desc
        scores_sorted = sorted(scores, key=lambda x: x.score, reverse=True)

        # ensure at least min_matches_per_business
        top_n = payload.min_matches_per_business
        if top_n > len(scores_sorted):
            top_n = len(scores_sorted)

        results.append(
            MatchingOutputItem(
                business_id=biz.id,
                business_name=biz.name,
                matches=scores_sorted[:top_n],
            )
        )

    return MatchingOutput(results=results)
