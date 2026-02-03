# Property Scoring Tool

A web application for scoring and prioritizing property leads based on urgency, location, and value factors. Built with FastAPI (Python) backend and Next.js (React) frontend.

## Features

- **CSV Upload**: Import property leads from any CSV format
- **Fuzzy Column Mapping**: Auto-suggests mappings for your columns
- **Knock Score Calculation**: Deterministic scoring based on:
  - Urgency (auction proximity, preforeclosure freshness)
  - Territory/Location priority
  - Property value bands
  - Ownership duration
- **Filtering & Sorting**: Filter by territory, lead type, top N/%, cap per territory
- **Export**: Download scored and filtered results as CSV
- **Configurable Presets**: Save/load custom scoring configurations

## Quick Start

### Using Docker (Recommended)

```bash
# Clone and navigate to the project
cd "Property Scoring Tool"

# Build and run
docker-compose up --build

# Access the app
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
```

### Local Development

**Backend:**
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

## CSV Format

Your CSV should include columns for property data. Column names can vary - the tool will help map them.

### Required Fields
| Canonical Name | Description | Example Columns |
|---------------|-------------|-----------------|
| owner_name | Property owner name | "Owner", "Seller Name", "Full Name" |
| address | Street address | "Address", "Street", "Property Address" |
| city | City name | "City", "Municipality" |

### Optional Fields
| Canonical Name | Description | Example Columns |
|---------------|-------------|-----------------|
| state | State code (defaults to OK) | "State", "ST" |
| value_or_arv | Property value/ARV | "Value", "ARV", "Estimated Value" |
| ownership_years | Years of ownership | "Tenure", "Years Owned" |
| auction_date | Foreclosure auction date | "Auction Date", "Sale Date" |
| preforeclosure_date | Preforeclosure filing date | "Preforeclosure Date", "NOD Date" |
| list_added_date | When lead was added (fallback) | "Date Added", "Import Date" |

## Scoring Logic

### Lead Type Classification
- **FORECLOSURE**: Has auction_date
- **PREFORECLOSURE**: Has preforeclosure_date (no auction)
- **EQUITY**: Neither date present

### Knock Score Components

**1. Urgency Points (0-70)**

*Foreclosure (days to auction):*
| Days | Points |
|------|--------|
| ≤14 | 70 |
| 15-30 | 55 |
| 31-60 | 40 |
| 61-120 | 25 |
| >120 | 10 |
| Past | 15 |

*Preforeclosure (days since filing):*
| Days | Points |
|------|--------|
| ≤14 | 65 |
| 15-30 | 45 |
| 31-60 | 30 |
| >60 | 10 |

**2. Location Points (0-10)**

Based on Territory Priority:
| Priority | Location | Points |
|----------|----------|--------|
| 1 | SW OKC | 10 |
| 2 | Moore | 9 |
| 3 | NW OKC | 8 |
| 4 | Midwest City | 7 |
| 5 | Del City | 6 |
| 6-10 | Various | 5 |
| 11-12 | Various | 4 |
| 13 | Shawnee | 3 |
| 14 | Spencer | 2 |
| 16 | Other | 0 |

**3. Value Points (0-14)**
| Value Range | Points |
|-------------|--------|
| $230k-$260k | 14 |
| $200k-$230k | 10 |
| $260k-$300k | 10 |
| $25k-$200k | 5 |
| Other | 0 |

**4. Ownership Points (0-20)**
| Years | Points |
|-------|--------|
| ≥20 | 20 |
| 10-19 | 10 |
| <10 | 0 |

**5. Penalty Points**
- Value > $350k: -25 points

### Sorting
1. Primary: Territory_Priority (ascending)
2. Secondary: Knock_Score (descending)

## Presets

Presets store complete scoring configurations. Create custom presets to:
- Adjust urgency tier thresholds and points
- Modify value bands
- Change penalty thresholds
- Customize territory priorities

### Managing Presets

1. Click "Preset: [name]" in the results view
2. Create new preset with "+" button
3. Edit configuration with "Edit Config" button
4. Save changes (cannot modify "default" preset)

### Adding a New Preset Programmatically

```python
import requests

preset = {
    "name": "high_value_focus",
    "config": {
        "urgency_tiers": { ... },
        "value_bands": [
            {"min": 300000, "max": 400000, "points": 14},
            # ... custom bands
        ],
        "penalty": {"threshold": 500000, "points": -25},
        # ... other config
    }
}

response = requests.post("http://localhost:8000/api/presets", json=preset)
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/upload | Upload CSV file |
| POST | /api/mapping/suggest | Get column mapping suggestions |
| POST | /api/score | Score leads with mapping |
| POST | /api/filter | Apply filters to scored results |
| POST | /api/export | Export filtered CSV |
| GET | /api/presets | List all presets |
| GET | /api/presets/{name} | Get preset by name |
| POST | /api/presets | Create new preset |
| PUT | /api/presets/{name} | Update preset |
| DELETE | /api/presets/{name} | Delete preset |

## Running Tests

```bash
cd backend

# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest

# Run specific test file
pytest tests/test_territory.py -v

# Run with coverage
pytest --cov=app tests/
```

## Project Structure

```
property-scoring-tool/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # API endpoints
│   │   ├── core/                # Business logic
│   │   │   ├── scoring_engine.py
│   │   │   ├── territory.py
│   │   │   └── defaults.py
│   │   ├── models/              # Schemas & database
│   │   └── utils/               # CSV & date handling
│   └── tests/                   # Unit tests
├── frontend/
│   └── src/
│       ├── app/                 # Next.js pages
│       ├── components/          # React components
│       └── lib/                 # API client & types
├── docker-compose.yml
└── README.md
```

## Deployment

### Single Server (Docker Compose)

1. Copy the project to your server
2. Update CORS origins in docker-compose.yml
3. Run `docker-compose up -d`
4. Access via server IP on port 3000

### Cloud Deployment

**Backend (Railway/Render):**
- Deploy the `backend` folder
- Set environment variables: `DATABASE_PATH`, `CORS_ORIGINS`

**Frontend (Vercel):**
- Deploy the `frontend` folder
- Set environment variable: `NEXT_PUBLIC_API_URL` to your backend URL

## License

Private - Internal use only
