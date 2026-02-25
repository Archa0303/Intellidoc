# IntelliDoc - AI-Powered Intelligent Document Management System

An advanced document processing system that uses OCR, NLP, and ML to extract, validate, and verify official documents like Aadhaar cards, PAN cards, certificates, and medical bills.

## Features

### Core Features
- **Smart OCR Extraction** - AI-powered text extraction using Tesseract with preprocessing
- **Document Classification** - ML-based automatic document type detection
- **Field Extraction** - Hybrid regex + NER approach for accurate field extraction
- **Data Validation** - Format and checksum validation for extracted fields

### Advanced Security Features
- **Tampering Detection** - Error Level Analysis (ELA) to detect document manipulation
- **QR Code Validation** - Extract and cross-validate QR code data
- **Face Detection** - Automatic extraction of passport photos from ID cards

### Modern UI
- **Glassmorphism Design** - Beautiful frosted glass aesthetic
- **Smooth Animations** - Framer Motion powered transitions
- **Responsive Layout** - Works on desktop and mobile
- **Real-time Processing** - Live status updates during processing

## Tech Stack

### Backend
- **Flask** - Python web framework
- **OpenCV** - Image preprocessing and face detection
- **Tesseract OCR** - Optical character recognition
- **spaCy** - Named entity recognition
- **scikit-learn** - Document classification
- **SQLAlchemy** - Database ORM

### Frontend
- **React 18** - UI library
- **Framer Motion** - Animations
- **Recharts** - Data visualization
- **Axios** - HTTP client

### DevOps
- **Docker** - Containerization
- **Nginx** - Reverse proxy
- **Gunicorn** - WSGI server

## Project Structure

```
IntelliDoc/
├── backend/
│   ├── config.py              # Configuration settings
│   ├── app.py                 # Flask application factory
│   ├── models/                # Database models
│   ├── routes/                # API endpoints
│   ├── services/              # Business logic
│   │   ├── preprocessing_service.py
│   │   ├── ocr_service.py
│   │   ├── classifier_service.py
│   │   ├── ner_service.py
│   │   ├── extraction_service.py
│   │   ├── validation_service.py
│   │   ├── tampering_service.py
│   │   ├── qr_service.py
│   │   └── face_service.py
│   └── utils/                 # Utility functions
├── frontend/
│   ├── src/
│   │   ├── components/        # Reusable components
│   │   ├── pages/             # Page components
│   │   ├── services/          # API service
│   │   └── styles/            # CSS files
│   └── public/
├── docker-compose.yml
└── README.md
```

## Installation

### Prerequisites
- Python 3.10+
- Node.js 18+
- Tesseract OCR
- Docker (optional)

### Local Development

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/intellidoc.git
cd intellidoc
```

2. **Set up backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

3. **Set up frontend**
```bash
cd frontend
npm install
```

4. **Create environment file**
```bash
cp .env.example .env
# Edit .env with your settings
```

5. **Run the application**

Backend:
```bash
cd backend
flask run
```

Frontend:
```bash
cd frontend
npm start
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build

# Access the application
# Frontend: http://localhost
# Backend API: http://localhost:5000
```

## API Endpoints

### Upload & Processing
- `POST /api/upload` - Upload a document
- `POST /api/process/<doc_id>` - Process uploaded document
- `GET /api/status/<doc_id>` - Check processing status
- `GET /api/results/<doc_id>` - Get extraction results

### Documents
- `GET /api/documents` - List all documents
- `GET /api/documents/<doc_id>` - Get document details
- `DELETE /api/documents/<doc_id>` - Delete document
- `GET /api/export/<doc_id>/<format>` - Export (json/csv/pdf)

### Security
- `GET /api/security/<doc_id>/tampering` - Tampering analysis
- `GET /api/security/<doc_id>/qr-data` - QR code data
- `GET /api/security/<doc_id>/face` - Face detection results
- `GET /api/security/<doc_id>/report` - Full security report

### Dashboard
- `GET /api/dashboard/stats` - Overall statistics
- `GET /api/dashboard/chart-data` - Chart data
- `GET /api/dashboard/recent` - Recent documents

## Supported Documents

| Document Type | Fields Extracted |
|--------------|------------------|
| Aadhaar Card | Name, DOB, Gender, Aadhaar Number, Address |
| PAN Card | Name, DOB, PAN Number, Father's Name |
| Certificate | Name, Institution, Course, Date, Grade |
| Medical Bill | Patient Name, Hospital, Date, Amount, Diagnosis |

## Security Features

### Error Level Analysis (ELA)
Detects image manipulation by analyzing JPEG compression artifacts. Edited regions appear brighter in the ELA visualization.

### QR Code Validation
For Aadhaar cards, extracts embedded QR data and cross-validates with OCR-extracted information to detect potential forgeries.

### Face Detection
Uses Haar Cascade classifiers to detect and extract passport photos from ID documents for biometric verification.

## Screenshots

The application features a modern glassmorphism UI with:
- Drag-and-drop document upload
- Real-time processing visualization
- Interactive results display
- Comprehensive security reports
- Analytics dashboard

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Tesseract OCR by Google
- spaCy by Explosion AI
- OpenCV community
- React and Flask communities
