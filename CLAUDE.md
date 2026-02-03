# Paretto (Grunt #7)

A web application for scoring and prioritizing property leads for real estate investors in the Oklahoma City metro area.

**What is a Grunt?** Every tool or automation is called a "Grunt" - a simple worker that does one task really well. Paretto's job is to score and prioritize property leads so you know which doors to knock first.

## Quick Start

### Backend (Port 8000)
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (Port 3000)
```bash
cd frontend
npm install
npm run dev
```

## Limits

- **Maximum rows**: 2,000 per file (for performance)
- **Maximum file size**: 10 MB

## Project Structure

```
Property Scoring Tool/
├── backend/                 # FastAPI Python backend
│   ├── app/
│   │   ├── api/routes/      # API endpoints
│   │   │   ├── upload.py    # CSV upload endpoint
│   │   │   ├── scoring.py   # Scoring endpoint
│   │   │   ├── export.py    # Export endpoints (CSV, Road Warrior)
│   │   │   ├── presets.py   # Preset management
│   │   │   └── mapping.py   # Column mapping suggestions
│   │   ├── core/
│   │   │   ├── scoring_engine.py  # Main scoring logic
│   │   │   ├── territory.py       # Territory assignment
│   │   │   ├── column_mapper.py   # Fuzzy column matching
│   │   │   ├── defaults.py        # Default scoring config
│   │   │   └── config.py          # App configuration (MAX_ROWS, MAX_FILE_SIZE)
│   │   ├── utils/
│   │   │   ├── csv_handler.py     # CSV parsing/normalization
│   │   │   ├── date_parser.py     # Date parsing (auction dates from tags)
│   │   │   └── roadwarrior_export.py  # Road Warrior format export
│   │   └── models/
│   │       ├── schemas.py         # Pydantic models
│   │       └── database.py        # SQLite for presets
│   └── tests/
├── frontend/                # Next.js React frontend
│   └── src/
│       ├── app/             # Next.js app router
│       │   ├── layout.tsx   # App layout with title "Paretto (Grunt #7)"
│       │   └── page.tsx     # Main app page
│       ├── components/      # React components
│       │   ├── FilterPanel.tsx    # Territory/lead type multi-select filters
│       │   ├── ResultsTable.tsx   # Scored leads table with color-coded badges
│       │   └── ...
│       └── lib/
│           ├── api.ts       # API client
│           └── types.ts     # TypeScript types
├── Example input/           # Sample input CSV files
├── Example Output/          # Sample Road Warrior output files
└── Nonworking input/        # Files that failed (for debugging)
```

## Lead Types

- **AUCTION**: Properties going to foreclosure auction (Red)
- **PREFORECLOSURE**: Properties in pre-foreclosure stage (Yellow)
- **OTHER**: Probate, equity, and other lead types (Orange)

---

## Current Scoring Parameters

### How Scoring Works

1. Each property gets points in 4 categories
2. Raw scores are calculated by adding all points (max 100)
3. Final score is **normalized to 0-100** (best lead = 100, worst = 0)

### Scoring Weights

| Category | Weight | Max Points |
|----------|--------|------------|
| **Ownership** | 50% | 50 pts |
| **Value** | 20% | 20 pts |
| **Location** | 17% | 17 pts |
| **Urgency** | 13% | 13 pts |

### Point Categories

#### 1. Ownership Points (0-50 max) - THE BIGGEST FACTOR

| Years Owned | Points |
|-------------|--------|
| 20+ years | 50 |
| 15-19 years | 40 |
| 10-14 years | 30 |
| 5-9 years | 15 |
| < 5 years | 0 |

#### 2. Value Points (0-20 max)

| Property Value | Points |
|----------------|--------|
| $150K - $250K | 20 (sweet spot) |
| $100K - $149K | 16 |
| $250K - $300K | 12 |
| $50K - $99K | 6 |
| $300K - $350K | 4 |
| Outside ranges | 0 |

#### 3. Location Points (0-17 max)

| Territory Priority | Points |
|--------------------|--------|
| 1 (SW OKC) | 17 |
| 2 (Moore) | 15 |
| 3 (NW OKC) | 13 |
| 4-5 | 10 |
| 6-10 | 7 |
| 11-14 | 4 |
| 15-16 | 0 |

#### 4. Urgency Points (0-13 max) - Same for AUCTION and PREFORECLOSURE

| Days to Event | Points |
|---------------|--------|
| ≤ 14 days | 13 |
| ≤ 30 days | 10 |
| ≤ 60 days | 7 |
| ≤ 120 days | 4 |
| > 120 days | 2 |
| No date / Past | 2 |

**For OTHER leads**: 0 points

---

## Territory Priorities

Lower number = higher priority = more points

| Priority | Cities |
|----------|--------|
| 1 | SW Oklahoma City (addresses with SW or S) |
| 2 | Moore |
| 3 | NW Oklahoma City (default OKC) |
| 4 | Midwest City |
| 5 | Del City, Yukon, Bethany, Warr Acres |
| 6 | Newalla, The Village, Nichols Hills |
| 7 | Choctaw, Harrah, Jones |
| 8 | Edmond, Luther |
| 9 | Mustang |
| 10 | Norman |
| 11 | El Reno |
| 12 | Noble |
| 13 | Shawnee, Mcloud, Tecumseh |
| 14 | Spencer, Piedmont, Guthrie, Newcastle, Blanchard, Tuttle |
| 15 | Purcell, Lexington, Slaughterville, Sperry |
| 16 | Unknown/Other cities (NE OKC also deprioritized here) |

---

## Road Warrior Export

### Format
- **CSV file** with Windows-style line endings (CRLF)
- Name format: `A91 Brandon 2/4` (Type + Score + Name + Date if auction)
- **Custom filename**: User can specify export filename before downloading

### Colors
- **Red**: Auction leads
- **Yellow**: Preforeclosure leads
- **Orange**: Other leads (Probate, Equity, etc.)

### Data Validation (rows are skipped if):
- House number is "0" or empty
- City is less than 3 characters
- State is not exactly 2 characters
- Commas in fields are replaced with spaces

### Columns
```
Name, Building/House Number, Street Name, City, State/Region, Postal, Country, Color, Phone, Note, Latitude, Longitude, Visit Time
```

---

## Data Flow

1. **Upload**: User uploads CSV → stored in memory, fuzzy column mapping suggested
2. **Map**: User confirms/adjusts column mappings
3. **Normalize**: Dates parsed, values converted, ownership duration parsed from "X Month" format
4. **Score**: Each row scored with all point categories
5. **Normalize**: Raw scores converted to 0-100 scale
6. **Filter**: Multi-select filters for territory and lead type (filters persist while selecting multiple)
7. **Export**: Can export to Road Warrior format (CSV) with custom filename

## Auction Date Parsing

Auction dates are extracted from the TagId field, not a separate column.

**Formats supported**:
- `Auction date: 2/4/2026` → Feb 4, 2026
- `Auction Date : 1/21/2026` → Jan 21, 2026
- `Auction 02/26` → Feb 1, 2026 (assumes 1st of month)

**Multiple dates**: If multiple auction dates exist, uses the MOST RECENT one.

**File**: `backend/app/utils/date_parser.py`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload` | POST | Upload CSV, get file_id and column suggestions |
| `/api/score` | POST | Score leads with column mapping |
| `/api/filter` | POST | Filter scored results by territory/lead type |
| `/api/export/roadwarrior` | POST | Export for Road Warrior app |
| `/api/presets` | GET | List scoring presets |
| `/api/presets` | POST | Create new preset |
| `/api/health` | GET | Health check |

---

## Resolved Issues

### Road Warrior Upload Failing
**Problem**: Road Warrior rejected CSV uploads with vague "Upload Issue" error.

**Root cause**: Rows with house number "0" caused Road Warrior to reject the entire file.

**Solution**: Export now skips rows with:
- House number = "0" or empty
- Invalid city/state data
- Commas are replaced with spaces to avoid CSV quoting issues

**File**: `backend/app/utils/roadwarrior_export.py`

### Filter Options Disappearing
**Problem**: When selecting a territory or lead type filter, other options would disappear.

**Root cause**: Available filter options were derived from filtered results instead of original data.

**Solution**: Store all territories and lead types from initial scoring, use those for filter options regardless of current filter state.

**Files**: `frontend/src/app/page.tsx`, `frontend/src/components/FilterPanel.tsx`
