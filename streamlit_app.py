import httpx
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


def error_detail(response: httpx.Response) -> str:
    try:
        detail = response.json().get("detail")
    except ValueError:
        return response.text or "Unknown error"
    if isinstance(detail, list):
        return "; ".join(
            f"{'.'.join(str(p) for p in err.get('loc', []))}: {err.get('msg')}"
            for err in detail
        )
    return str(detail)


def show_response(response: httpx.Response) -> bool:
    if response.is_error:
        st.error(f"API error {response.status_code}: {error_detail(response)}")
        return False
    return True


@st.dialog("Confirm deletion")
def confirm_delete(employee: dict) -> None:
    st.write(f"Permanently delete **{employee['name']}** ({employee['email']})?")
    if st.button("Delete", type="primary"):
        try:
            response = api("DELETE", f"/employees/{employee['id']}")
            if response.status_code == 204:
                st.toast(f"Deleted {employee['name']}.")
                st.rerun()
            else:
                show_response(response)
        except httpx.HTTPError as exc:
            st.error(f"Could not reach the API: {exc}")


employees = fetch_employees()

list_tab, add_tab, update_tab, delete_tab = st.tabs(
    ["Employees", "Add employee", "Update employee", "Delete employee"]
)

with list_tab:
    st.button("Refresh")
    if employees:
        st.dataframe(employees, width="stretch", hide_index=True)
    else:
        st.info("No employees found.")

with add_tab:
    with st.form("add_employee"):
        name = st.text_input("Name")
        email = st.text_input("Email")
        department = st.text_input("Department")
        role = st.text_input("Role")
        salary = st.number_input(
            "Salary", min_value=0.0, step=1000.0, value=50000.0
        )
        if st.form_submit_button("Add employee"):
            payload = {
                "name": name,
                "email": email,
                "department": department,
                "role": role,
                "salary": salary,
            }
            try:
                if show_response(api("POST", "/employees", json=payload)):
                    st.toast("Employee added.")
                    st.rerun()
            except httpx.HTTPError as exc:
                st.error(f"Could not reach the API: {exc}")

with update_tab:
    if employees:
        selected = st.selectbox(
            "Employee",
            employees,
            format_func=lambda e: f"{e['id']} — {e['name']}",
        )
        emp_id = selected["id"]
        with st.form("update_employee"):
            name = st.text_input(
                "Name", value=selected["name"], key=f"name_{emp_id}"
            )
            email = st.text_input(
                "Email", value=selected["email"], key=f"email_{emp_id}"
            )
            department = st.text_input(
                "Department", value=selected["department"], key=f"dept_{emp_id}"
            )
            role = st.text_input(
                "Role", value=selected["role"], key=f"role_{emp_id}"
            )
            salary = st.number_input(
                "Salary",
                min_value=0.0,
                step=1000.0,
                value=float(selected["salary"]),
                key=f"salary_{emp_id}",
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
                    if show_response(
                        api("PATCH", f"/employees/{emp_id}", json=payload)
                    ):
                        st.toast("Employee updated.")
                        st.rerun()
                except httpx.HTTPError as exc:
                    st.error(f"Could not reach the API: {exc}")
    else:
        st.info("No employees to update.")

with delete_tab:
    if employees:
        selected = st.selectbox(
            "Employee to delete",
            employees,
            format_func=lambda e: f"{e['id']} — {e['name']} ({e['email']})",
        )
        if st.button("Delete employee", type="primary"):
            confirm_delete(selected)
    else:
        st.info("No employees to delete.")
