import httpx

email = {
    "from": "mailroom@resend.dev",
    "to": ["delivered@resend.dev"],
    "subject": "Hello from the demo",
    "text": "One practice email.",
}

response = httpx.post("http://localhost:4000/emails", json=email)

print(response.status_code)
body = response.json()
print(body)
print(type(body))
