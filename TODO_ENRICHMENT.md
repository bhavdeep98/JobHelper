# TODO: Company Dossier Enrichment

## Current Status

✅ **Basic data populated** (262 companies)
- Company names
- Founded years (239 companies)
- VC firm relationships (YC, Sequoia)
- Basic descriptions

❌ **Dossiers need enrichment**
- Founder profiles - EMPTY
- Company insights - EMPTY
- Hiring signals - EMPTY  
- Job postings - EMPTY
- Apprenticeship scores - EMPTY

---

## What Needs to Be Fixed

### 1. Fix Import Paths in Enrichment Agents

All agents in `backend/agents/` need path fixes to run from Docker:

**Files to fix:**
- `careers_discovery.py`
- `founder_analysis.py`
- `hiring_analysis.py`
- `business_model_agent.py`
- `apprenticeship_scorer.py`

**Required change:**
Add this at the top of each file:
```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

### 2. Run Enrichment Agents

Once fixed, run each agent in Docker:

```bash
# 1. Find careers pages and job postings (~30-60 min)
docker-compose exec backend python agents/careers_discovery.py

# 2. Extract founder backgrounds (~30-60 min)  
docker-compose exec backend python agents/founder_analysis.py

# 3. Analyze hiring patterns (~20-40 min)
docker-compose exec backend python agents/hiring_analysis.py

# 4. Analyze business models (~30-60 min)
docker-compose exec backend python agents/business_model_agent.py

# 5. Calculate apprenticeship scores (~10-20 min)
docker-compose exec backend python agents/apprenticeship_scorer.py
```

**Total time**: 2-4 hours  
**API cost**: ~$50-100 (GPT-4 calls for 262 companies)

### 3. Alternative: Run for Specific Companies

To save time/cost, enrich only companies you're interested in:

```bash
# Modify each agent's run_agent() function to filter by:
# - Founded year range (e.g., 2020-2025)
# - Specific VC firm (e.g., only YC)
# - Specific company IDs

# Example: Only 2020-2025 companies (4 companies)
companies = db.query(PortfolioCompany).filter(
    PortfolioCompany.founded_year >= 2020,
    PortfolioCompany.founded_year <= 2025
).all()
```

---

## Impact on Chatbot

**Current chatbot** can answer questions about:
- Which companies are in the database
- Founded years
- VC firm relationships
- Basic descriptions

**After enrichment**, chatbot can answer:
- "Which companies are founded by Stanford alumni?"
- "Show me companies with active hiring"
- "Which companies have the best apprenticeship opportunities?"
- "Tell me about the founder's background at Airbnb"

---

## Quick Win: Test Enrichment on 1 Company

Before running on all 262 companies:

1. Pick one company (e.g., a YC company you know)
2. Manually run each agent for that company ID
3. Verify dossier populates correctly
4. Check chatbot can answer questions about that company

This validates the agents work before the expensive full run.

---

## Files Created

- `backend/agents/enrich_dossiers.py` - Batch runner (needs fixes)
- This TODO document

## Next Session Checklist

- [ ] Fix import paths in all 5 enrichment agents
- [ ] Test on 1 company
- [ ] Decide: enrich all or subset?
- [ ] Run enrichment
- [ ] Verify chatbot answers improve
