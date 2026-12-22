import requests

for origin in (
    "http://localhost:8081",
    "http://localhost:8082",
    "http://localhost:9999",
):
    response = requests.options(
        "http://localhost:8000/v1/predict",
        timeout=5,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    allowed = response.headers.get("access-control-allow-origin") == origin
    print(f"{origin:24} -> {response.status_code} {'autorisee' if allowed else 'REFUSEE'}")
