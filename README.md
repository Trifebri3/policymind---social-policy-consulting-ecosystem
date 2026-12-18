# POLICYMIND

**Social Policy & NGO Decision Intelligence Platform**

POLICYMIND is a hybrid Natural Language Processing (NLP), System Thinking, and multi-program planning platform designed to help NGOs, civil society organizations, philanthropic institutions, and regional policy teams transform fragmented field issues and documents into structured root-cause maps, SDG synergy analytics, and executive policy reports.

- **Live Platform:** https://policymind.ihi.my.id
- **Backend Stack:** Python 3.12+, FastAPI, SQLAlchemy, MySQL, Scikit-Learn, PyMuPDF, python-docx
- **Frontend Stack:** React, Vite, TypeScript, Tailwind CSS, Recharts

## Core Capabilities

- **Modular 12-Stage NLP Pipeline (`backend/app/nlp/`):** Multi-format document ingestion (PDF, DOCX, XLSX, CSV, HTML, TXT), language detection, Unicode NFKC normalization, sentence-aware chunking, multi-domain classification, 12-type NER, negation/modality-aware relation extraction, atomic claim extraction, and evidence provenance linking.
- **Multi-Domain Issue Predictor (`models/scraped_predictor/`):** Trained on 3,345 cleaned Indonesian and global socio-environmental records across 8 policy domains (`climate`, `economy`, `education`, `environment`, `food_security`, `governance`, `health`, `social_development`) using TF-IDF (12,000 unigram/bigram features) + class-balanced One-vs-Rest Logistic Regression (Macro F1: `0.9222`, Micro F1: `0.9296`).
- **One-Workspace NGO Experience:** Guided 7-stage analysis workflow integrating dynamic Causal Loop Diagrams (CLD) with grassroots sub-network drill-down and fundamental hub ranking (`Rank #1–#3`), plain-language SDG synergy/trade-off analytics, program planning with risk anticipation, and executive PDF/DOCX report export.
- **Admin AI Engine & Training Studio:** Real-time monitoring of NLP/RAG/LLM components, dataset statistics, 8x8 Confusion Matrix visualization, and runtime configuration.

## Local Development

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

### Testing

```bash
# Backend tests
cd backend && pytest -v

# Frontend tests
cd frontend && npx vitest run
```
