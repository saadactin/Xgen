import urllib.request
import json

# Test the top processes API endpoint
url = "http://127.0.0.1:8000/database/sqlserver/b235f393-94d6-481f-bdaa-4851ab90a99a/top-processes/"

try:
    with urllib.request.urlopen(url) as response:
        status_code = response.getcode()
        content = response.read().decode('utf-8')
        
        print(f"Status Code: {status_code}")
        print(f"Response Content: {content}")
        
        if status_code == 200:
            try:
                data = json.loads(content)
                print(f"JSON Data: {json.dumps(data, indent=2)}")
            except json.JSONDecodeError as e:
                print(f"Failed to parse JSON: {e}")
                
except Exception as e:
    print(f"Request failed: {e}")