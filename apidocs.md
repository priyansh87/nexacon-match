# API Request Bodies

## 1. /generate-questions Request Body
{
  "business_type": "Steel Rolling Mill",
  "field": "steels and metals",
  "problem": "Frequent production delays and high rejection due to quality inconsistency"
}


## 2. /analyze-ai-company Request Body
{
  "company_id": "AI_001",
  "name": "FactoryAI Solutions",
  "description": "We build AI automation tools for factories and supply chains.",
  "questions": [
    "Do you offer automation solutions?",
    "Do you support inventory management optimization?",
    "Does your system detect quality defects?",
    "Do you provide predictive maintenance analytics?",
    "Do you offer document automation tools?"
  ],
  "answers": [
    "Yes, our automation platform is our strongest product.",
    "We have a module for inventory tracking, still in mid-stage development.",
    "We provide AI-based defect detection, widely used in manufacturing.",
    "Predictive maintenance is not our main focus but we have basic analytics.",
    "No, we do not currently support document automation."
  ]
}


## 3. /match-businesses Request Body
{
  "offline_businesses": [
    {
      "id": "B1",
      "name": "Shree Steel Works",
      "category": "steels_and_metals",
      "needs": ["automation", "quality_control", "predictive_maintenance"]
    },
    {
      "id": "B2",
      "name": "Prime Foods Processing",
      "category": "food_processing",
      "needs": ["inventory_management", "quality_control", "supply_chain_optimization"]
    }
  ],
  "ai_companies": [
    {
      "id": "AI_001",
      "name": "FactoryAI Solutions",
      "strong_areas": ["automation", "quality_control"],
      "medium_areas": ["inventory_management"],
      "weak_areas": ["document_automation"]
    },
    {
      "id": "AI_002",
      "name": "PredictPro AI",
      "strong_areas": ["predictive_maintenance", "forecasting"],
      "medium_areas": ["quality_control"],
      "weak_areas": ["automation"]
    },
    {
      "id": "AI_003",
      "name": "DocsGenius AI",
      "strong_areas": ["document_automation"],
      "medium_areas": ["inventory_management"],
      "weak_areas": ["automation", "quality_control"]
    },
    {
      "id": "AI_004",
      "name": "SupplyOpti AI",
      "strong_areas": ["supply_chain_optimization", "inventory_management"],
      "medium_areas": [],
      "weak_areas": ["automation"]
    }
  ],
  "min_matches_per_business": 5
}
