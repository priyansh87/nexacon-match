# Business–AI Matching Platform (FastAPI + Gemini)

This backend provides three main FastAPI endpoints:

1. Generate diagnostic questions for offline businesses.
2. Analyze AI companies and determine their strong, medium, and weak capability areas.
3. Match offline businesses to AI companies with a minimum of five matches per business.

## Features

### 1. Generate Questions API
Input:
- Business type
- Industry field
- Problem the business is facing

Output:
- Inferred category
- Inferred need-areas
- Ten diagnostic questions

### 2. Analyze AI Company API
Input:
- A list of questions and answers from the AI company

Output:
- Strong areas
- Medium areas
- Weak areas
- Summary

### 3. Business to AI Company Matching API
Input:
- Offline businesses with their need areas
- AI companies with categorized strengths

Output:
- At least five AI companies matched per business
- Match score and strength

