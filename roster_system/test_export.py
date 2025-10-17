import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'roster_system.settings')
django.setup()

import requests

response = requests.get('http://127.0.0.1:8000/rosters/2/export/')
print(f'Status code: {response.status_code}')
print(f'Content-Type: {response.headers.get("Content-Type")}')
print(f'Content-Length: {len(response.content)}')

with open('test.xlsx', 'wb') as f:
    f.write(response.content)

print('File saved!')

