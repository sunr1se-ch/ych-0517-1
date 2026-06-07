import requests

# Test backend API directly
res = requests.get('http://localhost:8000/batches')
print('Backend API Status: ' + str(res.status_code))
if res.status_code == 200:
    data = res.json()
    print('Count: ' + str(len(data)))
    for b in data[:5]:
        batch_no = b.get('batch_no', 'N/A')
        status = b.get('status', 'N/A')
        moisture = b.get('moisture_diff', 'N/A')
        curl = b.get('last_curl', 'N/A')
        print('  ' + batch_no + ' - ' + status + ' - moisture_diff=' + str(moisture) + ', last_curl=' + str(curl))

print()

# Test via frontend proxy
res2 = requests.get('http://localhost:5175/api/batches')
print('Frontend Proxy Status: ' + str(res2.status_code))
if res2.status_code == 200:
    data2 = res2.json()
    print('Count: ' + str(len(data2)))

print()

# Test thresholds
res3 = requests.get('http://localhost:5175/api/config/thresholds')
print('Thresholds Status: ' + str(res3.status_code))
print('Thresholds: ' + str(res3.json()))
