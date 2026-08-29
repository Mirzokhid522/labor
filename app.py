import os
from flask import Flask, render_template
import requests
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
FRED_API_KEY = os.getenv('FRED_API_KEY')

def fetch_fred_series(series_id, start_date="2025-01-01"):
    """Helper function to fetch data from FRED API starting from 2025."""
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        'series_id': series_id,
        'api_key': FRED_API_KEY,
        'file_type': 'json',
        'sort_order': 'asc',
        'observation_start': start_date
    }
    
    response = requests.get(url, params=params)
    if response.status_code != 200:
        return [], []
    
    data = response.json().get('observations', [])
    data = [d for d in data if d['value'] != '.']
    
    dates = [d['date'] for d in data]
    values = [float(d['value']) for d in data]
    return dates, values

@app.route('/')
def labor_dashboard():
    series_map = {
        'unemployment_rate': 'UNRATE',
        'nonfarm_payrolls': 'PAYEMS',
        'labor_force': 'CLF16OV',
        'participation_rate': 'CIVPART',
        'employment_population_ratio': 'EMRATIO',
        'job_openings': 'JTSJOR',
        'jolts_hires': 'JTSHIR',
        'jolts_quits': 'JTSQUR',
        'jolts_layoffs': 'JTSLDR',
        'unemployed_levels': 'UNEMPLOY'
    }
    
    processed_data = {}
    common_months = []
    
    for key, series_id in series_map.items():
        dates, vals = fetch_fred_series(series_id, start_date="2025-01-01")
        processed_data[key] = vals
        if key == 'unemployment_rate':
            common_months = dates

    recent_months = common_months
    unrate = processed_data['unemployment_rate']
    labor_force = processed_data['labor_force']
    participation_rate = processed_data['participation_rate']
    empratio = processed_data['employment_population_ratio']
    job_openings = processed_data['job_openings']
    jolts_hires = processed_data['jolts_hires']
    jolts_quits = processed_data['jolts_quits']
    jolts_layoffs = processed_data['jolts_layoffs']
    unemployed_levels = processed_data['unemployed_levels']
    
    # Fetch weekly Initial Claims (ICSA) with exact weekly timestamps
    ic_dates, ic_vals = fetch_fred_series('ICSA', start_date="2025-01-01")

    # Safely compute absolute monthly NFP change
    payroll_dates, raw_payrolls_list = fetch_fred_series('PAYEMS', start_date="2025-01-01")
    payroll_dict = dict(zip(payroll_dates, raw_payrolls_list))

    nfp_changes = []
    for i, month in enumerate(recent_months):
        if i == 0:
            nfp_changes.append(0.0)
        else:
            prev_month = recent_months[i - 1]
            if month in payroll_dict and prev_month in payroll_dict:
                change = payroll_dict[month] - payroll_dict[prev_month]
                nfp_changes.append(round(change, 1))
            else:
                nfp_changes.append(0.0)

    vu_ratio = []
    for o, u in zip(job_openings, unemployed_levels):
        if u > 0:
            vu_ratio.append(round(o / u, 2))
        else:
            vu_ratio.append(0.0)

    chart_payload = {
        'months': recent_months,
        'unemployment_rate': unrate,
        'nfp_change': nfp_changes,
        'labor_force': labor_force,
        'participation_rate': participation_rate,
        'employment_population_ratio': empratio,
        'job_openings': job_openings,
        'jolts_hires': jolts_hires,
        'jolts_quits': jolts_quits,
        'jolts_layoffs': jolts_layoffs,
        'vu_ratio': vu_ratio,
        'ic_dates': ic_dates,
        'ic_vals': ic_vals
    }
    
    return render_template('index.html', data=chart_payload)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)