# json.loads: JSON text in, Python dicts and lists out (the opposite of json.dumps).

import json

text = '{"emails": [{"to": "ayesha@example.com", "status": 200}], "done": true}'

data = json.loads(text)

print(data["emails"][0]["to"])
print(data["emails"][0]["status"] + 1)
print(data["done"])
print(text["emails"])
