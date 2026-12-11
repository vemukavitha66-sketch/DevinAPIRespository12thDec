import httpx

JSONPLACEHOLDER_URL = "https://jsonplaceholder.typicode.com/users"
REQRES_URL = "https://reqres.in/api/users"


def fetch_users() -> list[dict]:
    response = httpx.get(JSONPLACEHOLDER_URL, timeout=10.0)
    response.raise_for_status()
    return response.json()


def fetch_reqres_users(page: int = 1) -> list[dict]:
    response = httpx.get(REQRES_URL, params={"page": page}, timeout=10.0)
    response.raise_for_status()
    return response.json()["data"]


def main() -> None:
    try:
        users = fetch_users()
    except httpx.HTTPError as exc:
        print(f"Could not reach the JSONPlaceholder API: {exc}")
        users = []
    for user in users:
        company = user.get("company", {}).get("name", "")
        print(f"{user['id']:>2}  {user['name']} <{user['email']}> — {company}")

    try:
        reqres_users = fetch_reqres_users()
    except httpx.HTTPError as exc:
        print(f"Could not reach the reqres.in API: {exc}")
        reqres_users = []
    print("\nreqres.in users:")
    for user in reqres_users:
        name = f"{user['first_name']} {user['last_name']}"
        print(f"{user['id']:>2}  {name} <{user['email']}>")


if __name__ == "__main__":
    main()
