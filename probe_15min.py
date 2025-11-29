import requests
import json

def probe_15min():
    print("Probing Open-Meteo for 15-minute upper air data...")
    
    lat = 51.5
    lon = -0.12
    
    # Try requesting minutely_15 for pressure levels
    variables = ["windspeed_1000hPa", "winddirection_1000hPa"]
    
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "minutely_15": ",".join(variables), # Try this parameter
        "forecast_days": 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "minutely_15" in data:
                print("SUCCESS: 15-minute data available.")
                print(f"Keys: {data['minutely_15'].keys()}")
                print(f"Length: {len(data['minutely_15']['windspeed_1000hPa'])}")
            else:
                print("FAILURE: 'minutely_15' key missing in response.")
        else:
            print(f"FAILURE: Status {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    probe_15min()
