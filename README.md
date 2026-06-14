# Question Answer System

An AI-powered document-to-quiz system. Upload a document (PDF, Word, PowerPoint, or image) and the system automatically extracts text, classifies content, and generates quiz questions with answers and explanations.

## Features

- **Multi-format document support**: PDF, DOCX, DOC, PPT/PPTX, PNG, JPG
- **AI-powered question generation**: Automatically identifies and extracts questions from document content, including multiple choice, true/false, short answer, and fill-in-the-blank types
- **Answer extraction**: AI extracts correct answers and explanations from the document
- **Image OCR**: Extracts text from images embedded in documents using vision models
- **Multi-provider AI**: Switch between Anthropic, OpenAI, DeepSeek, and Qwen for text and vision tasks independently
- **Rule-based fallback**: Works without API keys using regex-based extraction for structured documents
- **Progress tracking**: Real-time progress updates during document processing
- **Question browsing**: Filter by type, search, and browse extracted questions with page references

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python), SQLAlchemy (async), SQLite |
| Frontend | React 18, TypeScript, Tailwind CSS, React Router, TanStack Query |
| AI | Multi-provider LLM integration (Anthropic, OpenAI, DeepSeek, Qwen) |
| Document Parsing | python-docx, PyPDF2, python-pptx, olefile |

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm

### Setup

**1. Clone the repository**

```bash
git clone https://github.com/YOUR_USERNAME/question-answer-system.git
cd question-answer-system
```

**2. Configure environment**

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and add at least one AI provider API key. The system works with any of: Anthropic, OpenAI, DeepSeek, or Qwen.

**3. Install backend dependencies**

```bash
cd backend
pip install -r requirements.txt
```

**4. Install frontend dependencies**

```bash
cd frontend
npm install
```

**5. Start the application**

On Windows, double-click `start.bat` or run:

```bash
# Terminal 1 - Backend (port 8000)
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend (port 5173)
cd frontend
npm run dev
```

Open http://localhost:5173 in your browser. The API docs are available at http://localhost:8000/docs.

**6. Stop the application**

On Windows, double-click `stop.bat`, or close the terminal windows.

### Without API Keys

The system includes a rule-based extraction mode that works without any AI provider. It uses regex patterns to identify questions and answers in structured documents. AI providers are recommended for best results with unstructured content.

## Project Structure

```
question-answer-system/
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI route handlers
│   │   ├── core/          # Configuration and database setup
│   │   ├── models/        # SQLAlchemy ORM models
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   └── services/      # Business logic (parsing, extraction, AI)
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/    # React components
│       ├── hooks/         # Custom React hooks
│       ├── pages/         # Page components
│       └── types/         # TypeScript type definitions
├── start.bat              # Windows launcher
├── stop.bat               # Windows stopper
└── README.md
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/upload` | Upload a document file |
| GET | `/api/documents` | List all uploaded documents |
| GET | `/api/documents/{id}` | Get document details |
| DELETE | `/api/documents/{id}` | Delete a document |
| GET | `/api/documents/{id}/questions` | Get questions for a document |
| POST | `/api/questions/{id}/answer` | Submit an answer for grading |

## Configuration

All configuration is done via environment variables in `backend/.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `ACTIVE_PROVIDER` | AI provider for text tasks | `deepseek` |
| `VISION_PROVIDER` | AI provider for image/OCR tasks | `qwen` |
| `MAX_FILE_SIZE_MB` | Maximum upload file size | `50` |

## License

MIT
