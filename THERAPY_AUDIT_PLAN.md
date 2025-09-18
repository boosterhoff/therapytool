# Therapy Office Audit Manager - Minimal Implementation Plan

## Project Overview
A minimal web application focused on core functionality: comparing Excel reports for appointment and billing data alignment.

## Technology Stack
- **Backend**: Flask (Python) - simpler than FastAPI
- **Frontend**: Single HTML page with basic CSS and vanilla JavaScript
- **Data Processing**: pandas, openpyxl
- **Fuzzy Matching**: fuzzywuzzy
- **Deployment**: Simple Flask server

## Minimal Project Structure
```
therapy-audit-tool/
├── app.py                   # Single Flask application file
├── static/
│   ├── style.css           # Basic styling
│   └── script.js           # Core functionality
├── templates/
│   └── index.html          # Single page application
├── uploads/                # Temporary file storage
├── requirements.txt
└── README.md
```

## Core Functionality (Strong & Focused)

### 1. Single Flask App (app.py)
**Routes:**
- `GET /` - Main page with upload form
- `POST /compare` - Process files and return results
- `GET /download/<filename>` - Download comparison report

### 2. Robust Data Processing
**File Processing:**
- Excel file validation (format, size, structure)
- Automatic column detection for names and dates
- Multiple date format handling
- Data cleaning and normalization

**Comparison Engine:**
- Exact name + date matching
- Fuzzy string matching (80% threshold)
- Case-insensitive comparison
- Date tolerance (±1 day flexibility)

### 3. Clear Results Categories
- **Matched Records**: Appointments with corresponding charges
- **Missing Charges**: Appointments without charge slips
- **Missing Appointments**: Charges without appointments
- **Name Mismatches**: Similar names flagged for review

### 4. Minimal UI Features
**Single Page Interface:**
- Two file upload inputs (scheduler + billing reports)
- Simple column selection dropdowns
- Results displayed in basic HTML tables
- Download button for Excel report

## Implementation (2-3 Days)

### Day 1: Core Processing
1. **Flask App Setup**
   - Single app.py with all routes
   - File upload handling
   - Basic HTML template

2. **Excel Processing Engine**
   - pandas for file reading
   - Column detection logic
   - Data cleaning functions

### Day 2: Comparison Logic
1. **Matching Algorithms**
   - Exact matching implementation
   - Fuzzy matching with fuzzywuzzy
   - Date comparison with tolerance

2. **Results Generation**
   - Categorize matches/mismatches
   - Generate summary statistics
   - Export to Excel format

### Day 3: UI & Deployment
1. **Basic Interface**
   - Simple, functional HTML form
   - Results display tables
   - Basic CSS for readability

2. **Deployment**
   - Requirements.txt
   - Simple Flask server setup
   - Domain configuration

## Essential Features (No Fluff)

### Smart Column Detection
- Scan Excel headers for name/date patterns
- Simple dropdown selection for manual override
- Basic validation (ensure columns exist)

### Robust Matching Engine
- **Exact Match**: Name + date identical
- **Fuzzy Match**: 80% name similarity + exact date
- **Date Tolerance**: ±1 day for date mismatches
- Case-insensitive throughout

### Clear Output
- HTML tables with color coding (green=match, red=missing)
- Excel download with separate sheets per category
- Summary counts at top

## Technical Requirements

### Dependencies (Minimal)
```
Flask==2.3.3
pandas==2.1.0
openpyxl==3.1.2
fuzzywuzzy==0.18.0
python-Levenshtein==0.21.1
```

### File Structure (4 files total)
```
app.py          # All backend logic (200-300 lines)
index.html      # Single page template (100 lines)
style.css       # Basic styling (50 lines)
requirements.txt # Dependencies (5 lines)
```

### Core Functions (app.py)
1. `upload_files()` - Handle file uploads
2. `detect_columns()` - Find name/date columns
3. `compare_data()` - Main comparison logic
4. `generate_report()` - Create Excel output
5. `clean_data()` - Normalize names/dates

### Deployment (Simple)
- Direct Flask development server
- No Docker/containers needed
- Point domain to server:5000
- Basic file upload security only

## Success Criteria
- Process 5,000+ records in <60 seconds
- Handle common Excel formats (.xlsx, .xls)
- 90%+ accuracy in matching
- Works in any modern browser
- Zero configuration needed

This minimal approach delivers the core audit functionality without unnecessary complexity while maintaining professional reliability.

## Implementation Goalposts (Context Reset Points)

### **Goalpost 1: Project Foundation** ✅
**Deliverable:** Working Flask app skeleton with file uploads
- Create `app.py` with basic Flask routes
- Create `templates/index.html` with upload form
- Create `static/style.css` with basic styling
- Create `requirements.txt`
- Test: Can upload files and see them received

**Context Reset Instructions:**
"I have a basic Flask app that can receive file uploads. Now implement the Excel processing engine that can read both files and detect name/date columns automatically."

---

### **Goalpost 2: Excel Processing Engine** ✅
**Deliverable:** Smart Excel file processing and column detection
- Implement `read_excel_file()` function
- Build `detect_columns()` for auto-detection of names/dates
- Add `clean_data()` for normalization
- Test: Can read Excel files and identify relevant columns

**Context Reset Instructions:**
"I have Excel processing that reads files and detects columns. Now implement the core comparison logic that matches records between the two reports using exact and fuzzy matching."

---

### **Goalpost 3: Comparison Engine** ✅
**Deliverable:** Core matching algorithms working
- Implement exact name + date matching
- Add fuzzy string matching (80% threshold)
- Build date tolerance logic (±1 day)
- Categorize results into matched/missing records
- Test: Can compare two Excel files and identify matches/mismatches

**Context Reset Instructions:**
"I have a working comparison engine that matches records. Now build the results display interface and Excel export functionality."

---

### **Goalpost 4: Results & Export** ✅
**Deliverable:** Complete working application
- Display results in HTML tables with color coding
- Implement Excel export with multiple sheets
- Add summary statistics
- Polish the UI for usability
- Test: Full end-to-end workflow works

**Context Reset Instructions:**
"I have a complete working app. Now configure it for deployment to lucinetools.grievely.com."

---

### **Goalpost 5: Deployment** ✅
**Deliverable:** Live application at lucinetools.grievely.com
- Configure production Flask settings
- Set up domain pointing
- Test live deployment
- Create user documentation

**Final Result:** Production-ready therapy audit tool

## Quick Reference for Each Goalpost

**Files to create progressively:**
1. **GP1:** `app.py`, `templates/index.html`, `static/style.css`, `requirements.txt`
2. **GP2:** Add Excel processing functions to `app.py`
3. **GP3:** Add comparison logic to `app.py`
4. **GP4:** Add results display and export to templates/app
5. **GP5:** Production configuration and deployment

**Testing at each stage:**
- GP1: File upload works
- GP2: Excel files load and columns detected
- GP3: Comparison produces categorized results
- GP4: Full workflow with downloadable reports
- GP5: Live site functions correctly