import httpx

email = {
    "from": "mailroom@resend.dev",
    "to": ["delivered@resend.dev"],
    "subject": "Is anyone there?",
    "text": "Port 4001 has no server.",
}

try:
    response = httpx.post("http://localhost:4001/emails", json=email)
    print(response.status_code)
except httpx.ConnectError as error:
    print("caught:", error)

print("done")
