# Typo Corrector — AI-Powered (BERT)

A full-stack typo detection and correction system using **BERT** (bert-base-uncased) for masked-language-model predictions, **FastAPI** for the backend API, and a **Chrome Extension** popup UI.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Chrome Extension (Manifest V3)                      │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ popup.js │  │ content.js   │  │ background.js │  │
│  │ (UI)     │  │ (page input  │  │ (msg broker)  │  │
│  │          │  │  monitoring) │  │               │  │
│  └──────────┘  └──────────────┘  └───────────────┘  │
│          │              │                │           │
└──────────┼──────────────┼────────────────┼───────────┘
           │              │                │
           ▼              ▼                ▼
     ┌─────────────────────────────────────────┐
     │  FastAPI Backend (localhost:8000)        │
     │  ┌────────────────────────────────────┐  │
     │  │ /api/correct  — correction route   │  │
     │  │ /health       — model status       │  │
     │  └────────────────────────────────────┘  │
     │                    │                     │
     │  ┌────────────┐ ┌──────────────────┐     │
     │  │ Spell-     │ │ BERT fill-mask   │     │
     │  │ checker    │ │ pipeline         │     │
     │  └────────────┘ └──────────────────┘     │
     └──────────────────────────────────────────┘
```

## Quick Start

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
cd ..
uvicorn backend.main:app --reload --port 8000
```

The first launch downloads **bert-base-uncased** (~420 MB).

### 2. Chrome Extension

1. Open `chrome://extensions`
2. Enable **Developer mode**
3. Click **Load unpacked** → select the `extension/` folder
4. Click the extension icon to open the popup

## API

### `POST /api/correct`

```json
{
  "text": "I am writting a sentance with typos",
  "top_k": 3
}
```

**Response:**

```json
{
  "original": "I am writting a sentance with typos",
  "corrected": "I am writing a sentence with typos",
  "corrections": [
    {
      "original_word": "writting",
      "corrected_word": "writing",
      "confidence": 0.87,
      "alternatives": ["written", "writes"],
      "start": 5,
      "end": 13
    }
  ]
}
```

## Tech Stack

| Layer     | Tech                                    |
| --------- | --------------------------------------- |
| Model     | BERT (bert-base-uncased) via HuggingFace |
| Backend   | FastAPI + Uvicorn                       |
| Spelling  | pyspellchecker (pre-filter)             |
| Extension | Chrome Manifest V3                      |
| UI        | Vanilla JS + CSS (dark mode)            |
