import httpx
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Employee Management", page_icon=":busts_in_silhouette:")
st.title("Employee Management")

api_url = st.sidebar.text_input("API base URL", value="http://localhost:8000").rstrip("/")


def api(method: str, path: str, **kwargs) -> httpx.Response:
    return httpx.request(method, f"{api_url}{path}", timeout=10.0, **kwargs)


def fetch_employees() -> list[dict]:
    try:
        response = api("GET", "/employees")
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        st.error(f"Could not reach the API at {api_url}: {exc}")
        return []


def show_response(response: httpx.Response) -> None:
    if response.status_code == 422:
        st.error(f"Validation error: {response.json().get('detail')}")
    elif response.is_error:
        st.error(f"API error {response.status_code}: {response.json().get('detail')}")
    else:
        st.success("Done!")


list_tab, add_tab, update_tab, delete_tab = st.tabs(
    ["Employees", "Add employee", "Update employee", "Delete employee"]
)

with list_tab:
    if st.button("Refresh"):
        st.rerun()
    employees = fetch_employees()
    if employees:
        st.dataframe(pd.DataFrame(employees), use_container_width=True, hide_index=True)
    else:
        st.info("No employees found.")

with add_tab:
    with st.form("add_employee"):
        name = st.text_input("Name")
        email = st.text_input("Email")
        department = st.text_input("Department")
        role = st.text_input("Role")
        salary = st.number_input("Salary", min_value=0.0, step=1000.0)
        if st.form_submit_button("Add employee"):
            payload = {
                "name": name,
                "email": email,
                "department": department,
                "role": role,
                "salary": salary,
            }
            try:
                show_response(api("POST", "/employees", json=payload))
            except httpx.HTTPError as exc:
                st.error(f"Could not reach the API: {exc}")

with update_tab:
    employees = fetch_employees()
    if employees:
        selected = st.selectbox(
            "Employee",
            employees,
            format_func=lambda e: f"{e['id']} — {e['name']}",
        )
        with st.form("update_employee"):
            name = st.text_input("Name", value=selected["name"])
            email = st.text_input("Email", value=selected["email"])
            department = st.text_input("Department", value=selected["department"])
            role = st.text_input("Role", value=selected["role"])
            salary = st.number_input(
                "Salary", min_value=0.0, step=1000.0, value=float(selected["salary"])
            )
            if st.form_submit_button("Update employee"):
                payload = {
                    "name": name,
                    "email": email,
                    "department": department,
                    "role": role,
                    "salary": salary,
                }
                try:
                    show_response(
                        api("PUT", f"/employees/{selected['id']}", json=payload)
                    )
                except httpx.HTTPError as exc:
                    st.error(f"Could not reach the API: {exc}")
    else:
        st.info("No employees to update.")

with delete_tab:
    employees = fetch_employees()
    if employees:
        selected = st.selectbox(
            "Employee to delete",
            employees,
            format_func=lambda e: f"{e['id']} — {e['name']} ({e['email']})",
        )
        if st.button("Delete employee", type="primary"):
            try:
                response = api("DELETE", f"/employees/{selected['id']}")
                if response.status_code == 204:
                    st.success(f"Deleted {selected['name']}.")
                else:
                    show_response(response)
            except httpx.HTTPError as exc:
                st.error(f"Could not reach the API: {exc}")
    else:
        st.info("No employees to delete.")
