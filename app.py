from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import difflib
import re
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'therapy-audit-secret-key-change-in-production'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}

# Create uploads directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    """Check if uploaded file has allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def read_excel_file(file_path):
    """Read Excel file and return DataFrame with smart header detection"""
    try:
        # First, read the file to detect the structure
        df_check = pd.read_excel(file_path, nrows=15)

        print(f"Analyzing file structure for: {file_path}")

        # Look for scheduler report pattern - check for header-like row with common appointment columns
        header_row = None
        for i in range(len(df_check)):
            row_values = [str(val).lower() for val in df_check.iloc[i].values if pd.notna(val)]
            # Check if this row contains typical appointment columns
            if any('patient name' in val for val in row_values) and any('service date' in val or 'create date' in val for val in row_values):
                header_row = i
                print(f"Found header row at index {i}")
                break

        if header_row is not None:
            # This is a scheduler report with headers at the detected row
            # First read to see the actual header values
            df_raw = pd.read_excel(file_path)
            header_values = df_raw.iloc[header_row].values

            # Find where the real headers start (skip NaN columns)
            start_col = 0
            for i, val in enumerate(header_values):
                if pd.notna(val) and 'date' in str(val).lower():
                    start_col = i
                    break

            # Read with the correct header row and usecols to get the data columns
            valid_cols = []
            col_names = []
            for i, val in enumerate(header_values[start_col:], start_col):
                if pd.notna(val):
                    valid_cols.append(i)
                    col_names.append(str(val))
                # Don't stop at first NaN - there might be more columns after gaps

            # If no valid columns found, try to find them manually
            if not valid_cols:
                print("No valid columns found with date pattern, checking all columns...")
                for i, val in enumerate(header_values):
                    if pd.notna(val) and str(val).strip():
                        valid_cols.append(i)
                        col_names.append(str(val))

            print(f"Found valid columns at positions {valid_cols} with names: {col_names}")

            # Read the data using the identified columns
            df = pd.read_excel(file_path, header=header_row, usecols=valid_cols)
            df.columns = col_names

            print(f"Read scheduler report with headers: {df.columns.tolist()}")

            # Filter out rows and add provider information
            # First, identify provider sections and assign provider to each appointment
            df_raw_full = pd.read_excel(file_path)

            # Create a provider mapping for each row
            current_provider = None
            provider_mapping = {}

            for i, row in df_raw_full.iterrows():
                first_col = str(row.iloc[0]) if pd.notna(row.iloc[0]) else ""

                # Check if this row contains provider information
                if 'Provider :' in first_col:
                    # Extract provider name (format: "Provider : LASTNAME,FIRSTNAME")
                    provider_parts = first_col.split('Provider :')
                    if len(provider_parts) > 1:
                        current_provider = provider_parts[1].strip()
                        print(f"Found provider section: {current_provider}")

                # Map this row to the current provider
                provider_mapping[i] = current_provider

            # Remove completely empty rows
            df = df.dropna(how='all')

            # Remove rows where any column contains metadata text patterns
            # But keep track of original row indices to map providers
            original_indices = df.index.tolist()

            metadata_patterns = ['Provider|Facility|Scheduler Column|Group By|Provider Type']
            for col in df.columns:
                if df[col].dtype == 'object':
                    mask = ~df[col].astype(str).str.contains('|'.join(metadata_patterns), na=False)
                    df = df[mask]
                    # Update original indices to match filtered rows
                    original_indices = [original_indices[i] for i, keep in enumerate(mask) if keep]

            # Add provider column based on the mapping
            df['Provider'] = [provider_mapping.get(orig_idx + header_row, 'Unknown') for orig_idx in original_indices]

            # Reset index after filtering
            df = df.reset_index(drop=True)
            print(f"After filtering: {df.shape[0]} rows remaining")
            print(f"Added provider information to scheduler data")
        else:
            # Regular Excel file or billing report
            df = pd.read_excel(file_path)
            print(f"Read regular Excel file with columns: {df.columns.tolist()}")

        return df
    except Exception as e:
        print(f"Error reading Excel file {file_path}: {str(e)}")
        return None

def detect_columns(df):
    """Auto-detect name and date columns"""
    name_patterns = ['patient name', 'name', 'client', 'patient', 'customer', 'person']
    date_patterns = ['service date', 'appointment date', 'dos', 'date of service', 'appointment', 'scheduled', 'visit', 'date']

    name_col = None
    date_col = None

    print(f"Available columns: {df.columns.tolist()}")

    # Find the best matches based on pattern priority
    best_name_col = None
    best_name_priority = len(name_patterns)
    best_date_col = None
    best_date_priority = len(date_patterns)

    for col in df.columns:
        col_lower = str(col).lower()

        # Skip "unnamed" columns
        if 'unnamed' in col_lower:
            continue

        # Check for name column - find the highest priority match
        for i, pattern in enumerate(name_patterns):
            if pattern in col_lower and i < best_name_priority:
                best_name_col = col
                best_name_priority = i
                print(f"Found name column candidate: {col} (priority {i})")
                break

        # Check for date column - find the highest priority match
        for i, pattern in enumerate(date_patterns):
            if pattern in col_lower and i < best_date_priority:
                best_date_col = col
                best_date_priority = i
                print(f"Found date column candidate: {col} (priority {i})")
                break

    name_col = best_name_col
    date_col = best_date_col

    # If auto-detection fails, use first text column for name and first date-like column for date
    if not name_col:
        for col in df.columns:
            if df[col].dtype == 'object':
                # Check if this column actually contains names (has commas, proper length)
                sample_values = df[col].dropna().head(10)
                if len(sample_values) > 0:
                    # Check if values look like names
                    name_like = sum(1 for val in sample_values if isinstance(val, str) and ',' in val and len(val) > 3)
                    if name_like > len(sample_values) * 0.5:  # More than half look like names
                        name_col = col
                        print(f"Fallback name column (name-like content): {col}")
                        break

        # If still no name column, just use first text column
        if not name_col:
            for col in df.columns:
                if df[col].dtype == 'object':
                    name_col = col
                    print(f"Fallback name column (first text): {col}")
                    break

    if not date_col:
        for col in df.columns:
            if 'date' in str(df[col].dtype).lower() or pd.api.types.is_datetime64_any_dtype(df[col]):
                date_col = col
                print(f"Fallback date column: {col}")
                break

    print(f"Final selection - Name: {name_col}, Date: {date_col}")
    return name_col, date_col

def clean_data(df, name_col, date_col):
    """Clean and normalize data"""
    cleaned_df = df.copy()

    print(f"Cleaning data with columns - Name: {name_col}, Date: {date_col}")
    print(f"Original DataFrame shape: {cleaned_df.shape}")

    # Clean names
    if name_col and name_col in cleaned_df.columns:
        # Remove rows where name is actually NaN or empty
        cleaned_df = cleaned_df.dropna(subset=[name_col])
        cleaned_df = cleaned_df[cleaned_df[name_col].astype(str).str.strip() != '']
        cleaned_df = cleaned_df[cleaned_df[name_col].astype(str).str.lower() != 'nan']

        # Clean and normalize names
        cleaned_df[name_col] = cleaned_df[name_col].astype(str).str.strip().str.title()

        print(f"After name cleaning: {cleaned_df.shape}")

    # Clean dates
    if date_col and date_col in cleaned_df.columns:
        try:
            print(f"Sample date values before conversion: {cleaned_df[date_col].head().tolist()}")
            cleaned_df[date_col] = pd.to_datetime(cleaned_df[date_col], errors='coerce')
            cleaned_df = cleaned_df.dropna(subset=[date_col])
            print(f"After date cleaning: {cleaned_df.shape}")
        except Exception as e:
            print(f"Error cleaning dates: {str(e)}")

    print(f"Final cleaned data sample:")
    if not cleaned_df.empty:
        print(cleaned_df[[name_col, date_col]].head())

    return cleaned_df

def compare_data(scheduler_df, billing_df, scheduler_name_col, scheduler_date_col, billing_name_col, billing_date_col):
    """Compare data between scheduler and billing reports"""
    results = {
        'matched_records': [],
        'missing_charges': [],
        'missing_appointments': [],
        'name_mismatches': [],
        'summary': {}
    }

    # Create copies for comparison, including provider information
    scheduler_cols = [scheduler_name_col, scheduler_date_col]
    billing_cols = [billing_name_col, billing_date_col]

    # Add provider columns if they exist
    scheduler_provider_col = None
    billing_provider_col = None

    if 'Provider' in scheduler_df.columns:
        scheduler_cols.append('Provider')
        scheduler_provider_col = 'Provider'

    if 'Provider Name' in billing_df.columns:
        billing_cols.append('Provider Name')
        billing_provider_col = 'Provider Name'

    scheduler_data = scheduler_df[scheduler_cols].copy()
    billing_data = billing_df[billing_cols].copy()

    # Standardize column names
    if scheduler_provider_col:
        scheduler_data.columns = ['name', 'date', 'provider']
    else:
        scheduler_data.columns = ['name', 'date']
        scheduler_data['provider'] = 'Unknown'

    if billing_provider_col:
        billing_data.columns = ['name', 'date', 'provider']
    else:
        billing_data.columns = ['name', 'date']
        billing_data['provider'] = 'Unknown'

    # Track matched indices
    matched_scheduler = set()
    matched_billing = set()

    # Exact matching
    for i, sched_row in scheduler_data.iterrows():
        for j, bill_row in billing_data.iterrows():
            if j in matched_billing:
                continue

            # Exact name and date match
            if (sched_row['name'].lower() == bill_row['name'].lower() and
                abs((sched_row['date'] - bill_row['date']).days) <= 1):

                results['matched_records'].append({
                    'scheduler_name': sched_row['name'],
                    'scheduler_date': sched_row['date'].strftime('%Y-%m-%d'),
                    'scheduler_provider': sched_row.get('provider', 'Unknown'),
                    'billing_name': bill_row['name'],
                    'billing_date': bill_row['date'].strftime('%Y-%m-%d'),
                    'billing_provider': bill_row.get('provider', 'Unknown'),
                    'match_type': 'exact'
                })
                matched_scheduler.add(i)
                matched_billing.add(j)
                break

    # Fuzzy matching for unmatched records
    for i, sched_row in scheduler_data.iterrows():
        if i in matched_scheduler:
            continue

        best_match = None
        best_score = 0
        best_j = None

        for j, bill_row in billing_data.iterrows():
            if j in matched_billing:
                continue

            # Check date tolerance first (±1 day)
            if abs((sched_row['date'] - bill_row['date']).days) <= 1:
                # Calculate fuzzy name similarity using difflib
                score = difflib.SequenceMatcher(None, sched_row['name'].lower(), bill_row['name'].lower()).ratio() * 100

                if score >= 80 and score > best_score:
                    best_score = score
                    best_match = bill_row
                    best_j = j

        if best_match is not None:
            results['matched_records'].append({
                'scheduler_name': sched_row['name'],
                'scheduler_date': sched_row['date'].strftime('%Y-%m-%d'),
                'scheduler_provider': sched_row.get('provider', 'Unknown'),
                'billing_name': best_match['name'],
                'billing_date': best_match['date'].strftime('%Y-%m-%d'),
                'billing_provider': best_match.get('provider', 'Unknown'),
                'match_type': f'fuzzy ({best_score}%)'
            })
            matched_scheduler.add(i)
            matched_billing.add(best_j)

    # Find missing charges (appointments without billing)
    for i, sched_row in scheduler_data.iterrows():
        if i not in matched_scheduler:
            results['missing_charges'].append({
                'name': sched_row['name'],
                'date': sched_row['date'].strftime('%Y-%m-%d'),
                'provider': sched_row.get('provider', 'Unknown')
            })

    # Find missing appointments (billing without appointments)
    for j, bill_row in billing_data.iterrows():
        if j not in matched_billing:
            results['missing_appointments'].append({
                'name': bill_row['name'],
                'date': bill_row['date'].strftime('%Y-%m-%d'),
                'provider': bill_row.get('provider', 'Unknown')
            })

    # Generate summary
    results['summary'] = {
        'total_appointments': len(scheduler_data),
        'total_charges': len(billing_data),
        'matched_records': len(results['matched_records']),
        'missing_charges': len(results['missing_charges']),
        'missing_appointments': len(results['missing_appointments']),
        'match_percentage': round((len(results['matched_records']) / len(scheduler_data)) * 100, 1) if len(scheduler_data) > 0 else 0
    }

    return results

def generate_report(results, output_path):
    """Generate Excel report with comparison results"""
    try:
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Summary sheet
            summary_df = pd.DataFrame([results['summary']])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)

            # Matched records
            if results['matched_records']:
                matched_df = pd.DataFrame(results['matched_records'])
                matched_df.to_excel(writer, sheet_name='Matched Records', index=False)

            # Missing charges
            if results['missing_charges']:
                missing_charges_df = pd.DataFrame(results['missing_charges'])
                missing_charges_df.to_excel(writer, sheet_name='Missing Charges', index=False)

            # Missing appointments
            if results['missing_appointments']:
                missing_appt_df = pd.DataFrame(results['missing_appointments'])
                missing_appt_df.to_excel(writer, sheet_name='Missing Appointments', index=False)

        return True
    except Exception as e:
        print(f"Error generating report: {str(e)}")
        return False

@app.route('/')
def index():
    """Main page with upload form"""
    return render_template('index.html')

@app.route('/compare', methods=['POST'])
def compare():
    """Process uploaded files and return comparison results"""
    # Check if files were uploaded
    if 'scheduler_file' not in request.files or 'billing_file' not in request.files:
        flash('Both scheduler and billing files are required')
        return redirect(request.url)

    scheduler_file = request.files['scheduler_file']
    billing_file = request.files['billing_file']

    # Check if files have names
    if scheduler_file.filename == '' or billing_file.filename == '':
        flash('Please select both files')
        return redirect(url_for('index'))

    # Check file types
    if not (allowed_file(scheduler_file.filename) and allowed_file(billing_file.filename)):
        flash('Only Excel files (.xlsx, .xls) are allowed')
        return redirect(url_for('index'))

    # Save uploaded files
    try:
        scheduler_filename = secure_filename(scheduler_file.filename)
        billing_filename = secure_filename(billing_file.filename)

        scheduler_path = os.path.join(app.config['UPLOAD_FOLDER'], scheduler_filename)
        billing_path = os.path.join(app.config['UPLOAD_FOLDER'], billing_filename)

        scheduler_file.save(scheduler_path)
        billing_file.save(billing_path)

        # Process the Excel files
        scheduler_df = read_excel_file(scheduler_path)
        billing_df = read_excel_file(billing_path)

        if scheduler_df is None or billing_df is None:
            flash('Error reading Excel files. Please check file format.')
            return redirect(url_for('index'))

        # Detect columns
        scheduler_name_col, scheduler_date_col = detect_columns(scheduler_df)
        billing_name_col, billing_date_col = detect_columns(billing_df)

        if not all([scheduler_name_col, scheduler_date_col, billing_name_col, billing_date_col]):
            flash('Could not detect name and date columns. Please ensure your Excel files have proper headers.')
            return redirect(url_for('index'))

        # Clean data
        scheduler_clean = clean_data(scheduler_df, scheduler_name_col, scheduler_date_col)
        billing_clean = clean_data(billing_df, billing_name_col, billing_date_col)

        # Perform comparison
        results = compare_data(scheduler_clean, billing_clean,
                             scheduler_name_col, scheduler_date_col,
                             billing_name_col, billing_date_col)

        # Generate report
        report_filename = f"audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        report_path = os.path.join(app.config['UPLOAD_FOLDER'], report_filename)

        if generate_report(results, report_path):
            results['report_filename'] = report_filename

        return render_template('index.html',
                             results=results,
                             scheduler_file=scheduler_filename,
                             billing_file=billing_filename,
                             upload_success=True)

    except Exception as e:
        flash(f'Error uploading files: {str(e)}')
        return redirect(url_for('index'))

@app.route('/download/<filename>')
def download(filename):
    """Download comparison report"""
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, download_name=filename)
        else:
            flash('Report file not found')
            return redirect(url_for('index'))
    except Exception as e:
        flash(f'Error downloading file: {str(e)}')
        return redirect(url_for('index'))

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)