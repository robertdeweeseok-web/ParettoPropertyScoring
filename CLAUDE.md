# Paretto (Grunt #7)

A web application for scoring and prioritizing property leads for real estate investors in the Oklahoma City metro area.

**What is a Grunt?** Every tool or automation is called a "Grunt" - a simple worker that does one task really well. Paretto's job is to score and prioritize property leads so you know which doors to knock first.

## Live Production URLs

- **Frontend**: https://paretto-property-scoring.vercel.app
- **Backend API**: https://parettopropertyscoring-production.up.railway.app
- **GitHub Repository**: https://github.com/robertdeweeseok-web/ParettoPropertyScoring

## Quick Start

### Production (Live)
Visit https://paretto-property-scoring.vercel.app to use the application immediately.

### Local Development

#### Backend (Port 8000)
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend (Port 3000)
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
│   │   │   ├── territory.py       # Territory assignment + OKC zip fallback
│   │   │   ├── column_mapper.py   # Fuzzy column matching
│   │   │   ├── defaults.py        # Default scoring config + routes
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
│       │   ├── FilterPanel.tsx    # Territory/lead type/route multi-select filters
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

- **AUCTION**: Properties going to foreclosure auction (Red) - Letter: `A`
- **PREFORECLOSURE**: Properties in pre-foreclosure stage (Yellow) - Letter: `F`
- **PROBATE**: Probate leads without auction/foreclosure (Orange) - Letter: `P`
- **OTHER**: Equity and other lead types (Orange) - Letter: `O`

**Classification priority**: Auction > Preforeclosure > Probate > Other. If a lead has both "Auction" and "Probate" in ListId, it is classified as AUCTION.

---

## Current Scoring Parameters

### How Scoring Works

1. Each property gets points in 4 categories
2. Raw scores are calculated by adding all points (max 100)
3. Final score is **normalized to 0-100** (best lead = 100, worst = 0)
4. **Duplicates removed**: Duplicate addresses are removed, keeping the highest scoring row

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

**For PROBATE and OTHER leads**: 0 urgency points

---

## Territory Priorities

Lower number = higher priority = more points

| Priority | Cities |
|----------|--------|
| 1 | SW Oklahoma City (addresses with SW or S, or SW zip codes) |
| 2 | Moore |
| 3 | NW Oklahoma City (default OKC) |
| 4 | Midwest City |
| 5 | Del City |
| 6 | Newalla, The Village, Nichols Hills |
| 7 | Choctaw, Harrah, Jones |
| 8 | Edmond, Luther |
| 9 | Mustang, Yukon, Bethany, Warr Acres |
| 10 | Norman |
| 11 | El Reno |
| 12 | Noble |
| 13 | Shawnee, Mcloud, Tecumseh |
| 14 | Spencer, Piedmont, Guthrie, Newcastle, Blanchard, Tuttle |
| 15 | Purcell, Lexington, Slaughterville, Sperry |
| 16 | Unknown/Other cities (NE OKC also deprioritized here) |

### OKC Quadrant Detection

OKC addresses are assigned to SW, NW, or NE based on two methods:

1. **Address direction** (primary): Standalone direction words in the street address (e.g., "1234 NE 50th St"). Uses word-boundary regex to avoid false matches inside words like "Hefner", "Diane", "Pinewood".
2. **Zip code fallback**: When the address has no direction signal, the zip code is used to determine the quadrant. A mapping of OKC zip codes to quadrants is in `backend/app/core/territory.py` (`OKC_ZIP_QUADRANT`).

**SE OKC** is treated as SW (same priority). **NE OKC** is deprioritized (territory 16).

---

## Recommended Routes

Filterable driving routes for the OKC metro area. Routes use city names and OKC direction keys.

| Route | Cities |
|-------|--------|
| Route 1: South Metro | SW OKC, Moore, Norman, Del City, Midwest City, Collinsville, Newalla, Purcell, Washington, Choctaw, Noble |
| Route 2: North Metro | NW OKC, Nichols Hills, The Village |
| Route 3: Edmond Area | Edmond, Luther, Guthrie |
| Route 4: Northeast Metro | NE OKC, Spencer, Jones |
| Route 5: West Metro | Bethany, Yukon, El Reno, Mustang, Warr Acres, Piedmont |

**Note**: Not all OKC metro cities are covered by routes. Cities like Shawnee, Harrah, Lexington, etc. are scored but not in any route.

**File**: Route config is in `backend/app/core/defaults.py` under the `"routes"` key.

---

## Road Warrior Export

### Format
- **CSV file** with Windows-style line endings (CRLF)
- Name format: `A91 Brandon 2/4` (Type + Score + Name + Date if auction)
- **Custom filename**: User can specify export filename before downloading

### Address Mapping
- **Road Warrior address fields** (House Number, Street Name, City, State, Zip) use the **mailing address**
- **Note field** contains the **property address** (e.g., "Property: 1302 S Blackwelder Ave Oklahoma City")
- Falls back to property address if mailing address is empty

### Colors
- **Red**: Auction leads
- **Yellow**: Preforeclosure leads
- **Orange**: Probate and Other leads

### Lead Type Letters
- `A` = Auction, `F` = Preforeclosure, `P` = Probate, `O` = Other

### Data Validation (rows are skipped if):
- Mailing address house number is "0", empty, or is a PO Box
- City is less than 3 characters
- State is not exactly 2 characters
- Commas in fields are replaced with spaces

### Columns
```
Name, Building/House Number, Street Name, City, State/Region, Postal, Country, Color, Phone, Note, Latitude, Longitude, Visit Time
```

---

## Data Flow

1. **Upload**: User uploads CSV, stored in memory, fuzzy column mapping suggested
2. **Map**: User confirms/adjusts column mappings (including mailing address fields)
3. **Normalize**: Dates parsed, values converted, ownership duration parsed from "X Month" format
4. **Auction dates from tags**: TagId field is the source of truth. Tag-parsed dates ALWAYS override the auction_date column. If tag has no auction date, auction_date is cleared.
5. **Score**: Each row scored with all point categories (territory uses zip code fallback for OKC)
6. **Deduplicate**: Remove duplicate addresses, keeping highest scoring row
7. **Normalize**: Raw scores converted to 0-100 scale
8. **Filter**: Multi-select filters for territory, lead type, and recommended routes
9. **Export**: Can export to Road Warrior format (CSV) with custom filename

## Auction Date Parsing

Auction dates are extracted from the TagId field, not a separate column. **TagId is the source of truth** - if tag_id has data for a row, it always overrides any mapped auction_date column.

**Formats supported**:
- `Auction date: 2/4/2026` -> Feb 4, 2026
- `Auction Date : 1/21/2026` -> Jan 21, 2026
- `Auction 02/26` -> Feb 1, 2026 (assumes 1st of month)

**Multiple dates**: If multiple auction dates exist, uses the MOST RECENT one.

**Frontend date display**: Uses direct string parsing (not `new Date()`) to avoid JavaScript timezone issues that caused off-by-one errors in US timezones.

**File**: `backend/app/utils/date_parser.py`

## Column Mapping

Canonical fields mapped from CSV columns via fuzzy matching:

| Field | Description |
|-------|-------------|
| `first_name` | Owner first name (required) |
| `address` | Property street address (required) |
| `city` | Property city (required) |
| `last_name`, `owner_name` | Owner name fields |
| `state`, `zip_code` | Property state/zip |
| `value_or_arv` | Property estimated value |
| `ownership_years` | Ownership duration (parses "X Month" format) |
| `list_id` | RESimpli ListId (for lead type classification) |
| `tag_id` | RESimpli TagId (for auction date parsing) |
| `auction_date`, `preforeclosure_date`, `list_added_date` | Date fields |
| `mailing_address` | Mailing street address (used in Road Warrior export) |
| `mailing_city`, `mailing_state`, `mailing_zip` | Mailing location fields |

**File**: `backend/app/core/column_mapper.py`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/upload` | POST | Upload CSV, get file_id and column suggestions |
| `/api/score` | POST | Score leads with column mapping |
| `/api/filter` | POST | Filter scored results by territory/lead type/route |
| `/api/export/roadwarrior` | POST | Export for Road Warrior app |
| `/api/presets` | GET | List scoring presets |
| `/api/presets` | POST | Create new preset |
| `/api/health` | GET | Health check |

---

## Deployment

### Infrastructure
- **Frontend Hosting**: Vercel (deployed from GitHub)
- **Backend Hosting**: Railway (deployed from GitHub)
- **Database**: SQLite with Railway persistent volume at `/app/data`

### Environment Variables

#### Railway (Backend)
- `CORS_ORIGINS`: `https://paretto-property-scoring.vercel.app,https://paretto-property-scoring-git-*.vercel.app`
- `PORT`: Auto-assigned by Railway (dynamic)

#### Vercel (Frontend)
- `NEXT_PUBLIC_API_URL`: `https://parettopropertyscoring-production.up.railway.app`

### Deployment Process
1. Push changes to GitHub repository
2. Railway auto-deploys backend (or manual trigger in Deployments tab)
3. Vercel auto-deploys frontend (or manual trigger in Deployments tab)

**Note**: GitHub webhook auto-deployment may require manual triggers in Railway/Vercel UI if webhooks aren't properly configured.

---

## Resolved Issues

### Auction Dates Wrong in Road Warrior Export
**Problem**: Dates like "9/30" appeared that didn't match actual tag data.

**Root causes**:
1. Tag dates weren't overriding the auction_date column - old code only parsed from tag when auction_date was NULL
2. JavaScript `new Date("2025-10-01")` parsed as UTC, but `getDate()` used local time, causing off-by-one in US timezones (Oct 1 UTC = Sep 30 CDT)
3. `parse_date()` had an overly aggressive pandas fallback that parsed ambiguous strings

**Solution**:
- TagId now ALWAYS overrides auction_date when tag has data
- Frontend parses date strings directly instead of using `new Date()`
- Pandas fallback requires full date pattern before parsing

**Files**: `backend/app/utils/csv_handler.py`, `backend/app/utils/date_parser.py`, `frontend/src/components/ResultsTable.tsx`

### False NE Direction Matches
**Problem**: OKC addresses like "Hefner Village Blvd", "Diane Dr", "Pinewood Dr" were classified as NE OKC because "NE" appeared inside the word.

**Root cause**: Direction detection used `"NE" in address` which matched substrings.

**Solution**: Changed to word-boundary regex `\bNE\b` so only standalone "NE" matches. Added zip code fallback for addresses with no direction signal.

**File**: `backend/app/core/territory.py`

### Road Warrior Upload Failing
**Problem**: Road Warrior rejected CSV uploads with vague "Upload Issue" error.

**Root cause**: Rows with house number "0" caused Road Warrior to reject the entire file.

**Solution**: Export now skips rows with invalid house numbers, city/state data, and PO Box mailing addresses.

**File**: `backend/app/utils/roadwarrior_export.py`

### Filter Options Disappearing
**Problem**: When selecting a territory or lead type filter, other options would disappear.

**Root cause**: Available filter options were derived from filtered results instead of original data.

**Solution**: Store all territories and lead types from initial scoring, use those for filter options regardless of current filter state.

**Files**: `frontend/src/app/page.tsx`, `frontend/src/components/FilterPanel.tsx`

### Pytest Dependency Conflict
**Problem**: Railway deployments failed with `ResolutionImpossible` error.

**Root cause**: `pytest==8.0.0` conflicted with `pytest-asyncio==0.23.4` which requires `pytest<8`.

**Solution**: Changed pytest version to `pytest>=7.0.0,<8.0.0` in requirements.txt.

### TypeScript Compilation Errors
**Problem 1**: Vercel build failed with "Type 'Set<number>' can only be iterated through when using '--downlevelIteration' flag"

**Solution**: Added `"downlevelIteration": true` to `tsconfig.json` compilerOptions.

**Problem 2**: Lucide React icon `HelpCircle` doesn't accept `title` prop.

**Solution**: Moved `title` attribute to parent div element.
