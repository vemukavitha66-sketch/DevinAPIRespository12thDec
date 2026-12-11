# Employee Management API

A Python REST API built with FastAPI for employee management (issue #1).

## Features

- Add, retrieve, list, update, and delete employees
- Request/response validation with Pydantic
- Auto-generated API documentation (Swagger UI and ReDoc)
- Web UI built with Streamlit (`streamlit_app.py`)
- Unit tests with pytest

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the API

```bash
uvicorn app.main:app --reload
```

## Run the UI

With the API running, start the Streamlit UI:

```bash
streamlit run streamlit_app.py
```

Then open <http://localhost:8501>. The UI expects the API at
`http://localhost:8000` (configurable in the sidebar).

## API documentation

Once the server is running:

- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- OpenAPI schema: <http://localhost:8000/openapi.json>

## Endpoints

| Method | Path | Description |
| ------ | ---- | ----------- |
| POST | `/employees` | Add an employee |
| GET | `/employees` | List all employees |
| GET | `/employees/{id}` | Retrieve employee details |
| PATCH | `/employees/{id}` | Update employee information |
| DELETE | `/employees/{id}` | Delete an employee |

## Run the tests

```bash
pytest -v
```
