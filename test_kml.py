
import os
import subprocess
import webbrowser
import requests

url = "http://127.0.0.1:5000/map"

response = requests.get(url)

print("Статус:", response.status_code)
print("текст:", response.text)
