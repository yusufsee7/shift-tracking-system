# Business Shift Tracking System - Interface Application
# COE307 Database Management Systems
# Run with:  streamlit run app.py

import datetime as dt

import mysql.connector
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------
# Database connection settings (change these for your computer)
# ---------------------------------------------------------------
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",          # write your MySQL password here
    "database": "shift_tracking_db",
    "charset": "utf8mb4",    # needed for Turkish characters (ş, ğ, ü ...)
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def run_query(sql, params=None):
    """Runs a SELECT query and returns the result as a table."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        columns = [c[0] for c in cur.description]
        rows = cur.fetchall()
        return pd.DataFrame(rows, columns=columns)
    finally:
        conn.close()


def run_change(sql, params=None):
    """Runs an INSERT / UPDATE query and saves it with COMMIT."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def next_id(table, column):
    """Our tables do not use AUTO_INCREMENT, so we find the next id ourselves."""
    df = run_query(f"SELECT COALESCE(MAX({column}), 0) + 1 AS next_id FROM {table}")
    return int(df.iloc[0]["next_id"])


def show_db_error(err):
    # errors from our triggers (SQLSTATE 45000) have a clear message
    st.error(f"Database error: {err.msg}")


# helpers for select boxes
def departments():
    return run_query("SELECT department_id, department_name FROM Department ORDER BY department_name")


def roles():
    return run_query("SELECT role_id, role_name FROM Role ORDER BY role_id")


def employees(only_active=False):
    sql = ("SELECT employee_id, CONCAT(first_name, ' ', last_name) AS name "
           "FROM Employee")
    if only_active:
        sql += " WHERE status = 'Active'"
    return run_query(sql + " ORDER BY employee_id")


def shifts():
    return run_query("SELECT shift_id, shift_name, start_time, end_time FROM Shift ORDER BY shift_id")


def to_time(value):
    """MySQL TIME values come as timedelta, the form needs datetime.time."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, dt.timedelta):
        return (dt.datetime.min + value).time()
    return value


def clean_times(df, cols):
    for c in cols:
        df[c] = df[c].apply(lambda v: to_time(v).strftime("%H:%M") if to_time(v) else "")
    return df


# ---------------------------------------------------------------
# Page 1: Employees
# ---------------------------------------------------------------
def employees_page():
    st.header("Employees")
    tab_list, tab_add, tab_update = st.tabs(["Search employees", "Add employee", "Update employee"])

    deps = departments()
    rls = roles()

    # ----- retrieval / search -----
    with tab_list:
        c1, c2, c3 = st.columns([2, 2, 1])
        name = c1.text_input("Search by name or email")
        dep = c2.selectbox("Department", ["All"] + deps["department_name"].tolist())
        status = c3.selectbox("Status", ["All", "Active", "Inactive"])

        sql = """
            SELECT e.employee_id, e.first_name, e.last_name, e.email, e.phone,
                   e.hire_date, e.hourly_rate, e.status,
                   d.department_name, r.role_name
            FROM Employee AS e
            INNER JOIN Department AS d ON d.department_id = e.department_id
            INNER JOIN Role AS r ON r.role_id = e.role_id
            WHERE (CONCAT(e.first_name, ' ', e.last_name) LIKE %s OR e.email LIKE %s)
        """
        params = [f"%{name}%", f"%{name}%"]
        if dep != "All":
            sql += " AND d.department_name = %s"
            params.append(dep)
        if status != "All":
            sql += " AND e.status = %s"
            params.append(status)
        sql += " ORDER BY e.employee_id"

        result = run_query(sql, params)
        st.caption(f"{len(result)} employee(s) found")
        st.dataframe(result, use_container_width=True, hide_index=True)

    # ----- insertion -----
    with tab_add:
        with st.form("add_employee", clear_on_submit=True):
            c1, c2 = st.columns(2)
            first = c1.text_input("First name")
            last = c2.text_input("Last name")
            email = c1.text_input("Email")
            phone = c2.text_input("Phone")
            hire = c1.date_input("Hire date", dt.date.today())
            rate = c2.number_input("Hourly rate", min_value=0.0, step=5.0, value=150.0)
            dep_name = c1.selectbox("Department", deps["department_name"])
            role_name = c2.selectbox("Role", rls["role_name"])
            submitted = st.form_submit_button("Add employee", type="primary")

        if submitted:
            if not (first and last and email and phone):
                st.warning("Please fill in all fields.")
            else:
                new_id = next_id("Employee", "employee_id")
                dep_id = int(deps.loc[deps["department_name"] == dep_name, "department_id"].iloc[0])
                role_id = int(rls.loc[rls["role_name"] == role_name, "role_id"].iloc[0])
                try:
                    run_change(
                        """INSERT INTO Employee (employee_id, first_name, last_name, email, phone,
                               hire_date, hourly_rate, status, department_id, role_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, 'Active', %s, %s)""",
                        (new_id, first, last, email, phone, hire, rate, dep_id, role_id))
                    st.success(f"{first} {last} was added with employee_id = {new_id}.")
                except mysql.connector.Error as err:
                    show_db_error(err)

    # ----- updating -----
    with tab_update:
        emps = employees()
        choice = st.selectbox("Select employee", emps["employee_id"],
                              format_func=lambda i: f"{i} - {emps.set_index('employee_id').loc[i, 'name']}")
        row = run_query("SELECT * FROM Employee WHERE employee_id = %s", (int(choice),)).iloc[0]

        with st.form("update_employee"):
            c1, c2 = st.columns(2)
            email = c1.text_input("Email", row["email"])
            phone = c2.text_input("Phone", row["phone"])
            rate = c1.number_input("Hourly rate", min_value=0.0, step=5.0, value=float(row["hourly_rate"]))
            status = c2.selectbox("Status", ["Active", "Inactive"],
                                  index=0 if row["status"] == "Active" else 1)
            dep_list = deps["department_id"].tolist()
            dep_id = c1.selectbox("Department", dep_list, index=dep_list.index(row["department_id"]),
                                  format_func=lambda i: deps.set_index("department_id").loc[i, "department_name"])
            role_list = rls["role_id"].tolist()
            role_id = c2.selectbox("Role", role_list, index=role_list.index(row["role_id"]),
                                   format_func=lambda i: rls.set_index("role_id").loc[i, "role_name"])
            submitted = st.form_submit_button("Save changes", type="primary")

        if submitted:
            try:
                run_change(
                    """UPDATE Employee
                       SET email = %s, phone = %s, hourly_rate = %s, status = %s,
                           department_id = %s, role_id = %s
                       WHERE employee_id = %s""",
                    (email, phone, rate, status, int(dep_id), int(role_id), int(choice)))
                st.success("Employee information was updated.")
                st.dataframe(run_query("SELECT * FROM Employee WHERE employee_id = %s", (int(choice),)),
                             use_container_width=True, hide_index=True)
            except mysql.connector.Error as err:
                show_db_error(err)


# ---------------------------------------------------------------
# Page 2: Shift Assignments
# ---------------------------------------------------------------
def shifts_page():
    st.header("Shift Assignments")
    tab_list, tab_add, tab_update = st.tabs(["Search shifts", "Assign shift", "Update attendance"])

    deps = departments()

    with tab_list:
        c1, c2, c3, c4 = st.columns(4)
        start = c1.date_input("From", dt.date(2026, 11, 1))
        end = c2.date_input("To", dt.date(2026, 12, 31))
        dep = c3.selectbox("Department ", ["All"] + deps["department_name"].tolist())
        status = c4.selectbox("Status ", ["All", "Scheduled", "Completed", "Absent", "Cancelled"])

        sql = """
            SELECT sa.assignment_id, sa.work_date,
                   CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                   d.department_name, s.shift_name, s.start_time, s.end_time,
                   sa.actual_start_time, sa.actual_end_time, sa.overtime_hours, sa.status
            FROM Shift_Assignment AS sa
            INNER JOIN Employee AS e ON e.employee_id = sa.employee_id
            INNER JOIN Department AS d ON d.department_id = e.department_id
            INNER JOIN Shift AS s ON s.shift_id = sa.shift_id
            WHERE sa.work_date BETWEEN %s AND %s
        """
        params = [start, end]
        if dep != "All":
            sql += " AND d.department_name = %s"
            params.append(dep)
        if status != "All":
            sql += " AND sa.status = %s"
            params.append(status)
        sql += " ORDER BY sa.work_date, s.start_time"

        result = clean_times(run_query(sql, params),
                             ["start_time", "end_time", "actual_start_time", "actual_end_time"])
        st.caption(f"{len(result)} assignment(s) found")
        st.dataframe(result, use_container_width=True, hide_index=True)

    with tab_add:
        st.write("The trigger **trg_check_shift_assignment** stops the insert if the employee "
                 "is inactive or on approved leave.")
        emps = employees()
        shf = shifts()
        with st.form("add_shift"):
            c1, c2, c3 = st.columns(3)
            emp_id = c1.selectbox("Employee", emps["employee_id"],
                                  format_func=lambda i: emps.set_index("employee_id").loc[i, "name"])
            shift_id = c2.selectbox("Shift", shf["shift_id"],
                                    format_func=lambda i: shf.set_index("shift_id").loc[i, "shift_name"])
            day = c3.date_input("Work date", dt.date.today())
            submitted = st.form_submit_button("Assign shift", type="primary")

        if submitted:
            new_id = next_id("Shift_Assignment", "assignment_id")
            try:
                run_change(
                    """INSERT INTO Shift_Assignment (assignment_id, employee_id, shift_id, work_date, status)
                       VALUES (%s, %s, %s, %s, 'Scheduled')""",
                    (new_id, int(emp_id), int(shift_id), day))
                st.success(f"Shift assigned (assignment_id = {new_id}).")
            except mysql.connector.Error as err:
                show_db_error(err)

    with tab_update:
        data = run_query("""
            SELECT sa.assignment_id, sa.work_date,
                   CONCAT(e.first_name, ' ', e.last_name) AS name, s.shift_name
            FROM Shift_Assignment AS sa
            INNER JOIN Employee AS e ON e.employee_id = sa.employee_id
            INNER JOIN Shift AS s ON s.shift_id = sa.shift_id
            ORDER BY sa.assignment_id""")
        labels = {r.assignment_id: f"{r.assignment_id} - {r.name} - {r.work_date} ({r.shift_name})"
                  for r in data.itertuples()}
        choice = st.selectbox("Select assignment", list(labels), format_func=labels.get)
        row = run_query("SELECT * FROM Shift_Assignment WHERE assignment_id = %s", (int(choice),)).iloc[0]

        with st.form("update_shift"):
            c1, c2 = st.columns(2)
            statuses = ["Scheduled", "Completed", "Absent", "Cancelled"]
            status = c1.selectbox("Status", statuses, index=statuses.index(row["status"]))
            overtime = c2.number_input("Overtime hours", min_value=0.0, step=0.5,
                                       value=float(row["overtime_hours"]))
            check_in = c1.time_input("Actual check-in", to_time(row["actual_start_time"]) or dt.time(8, 0))
            check_out = c2.time_input("Actual check-out", to_time(row["actual_end_time"]) or dt.time(16, 0))
            no_times = st.checkbox("No check-in / check-out (e.g. absent or cancelled)",
                                   value=row["actual_start_time"] is None)
            submitted = st.form_submit_button("Save changes", type="primary")

        if submitted:
            start_t = None if no_times else check_in
            end_t = None if no_times else check_out
            try:
                run_change(
                    """UPDATE Shift_Assignment
                       SET status = %s, actual_start_time = %s, actual_end_time = %s, overtime_hours = %s
                       WHERE assignment_id = %s""",
                    (status, start_t, end_t, overtime, int(choice)))
                st.success("Attendance information was updated.")
            except mysql.connector.Error as err:
                show_db_error(err)


# ---------------------------------------------------------------
# Page 3: Leave Requests
# ---------------------------------------------------------------
def leaves_page():
    st.header("Leave Requests")
    tab_list, tab_add, tab_update = st.tabs(["Search requests", "New request", "Approve / reject"])

    with tab_list:
        c1, c2 = st.columns([2, 1])
        name = c1.text_input("Search by employee name")
        status = c2.selectbox("Status  ", ["All", "Pending", "Approved", "Rejected"])
        sql = """
            SELECT lr.leave_id, CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                   lr.leave_type, lr.start_date, lr.end_date, lr.reason, lr.status,
                   CONCAT(m.first_name, ' ', m.last_name) AS approved_by
            FROM Leave_Request AS lr
            INNER JOIN Employee AS e ON e.employee_id = lr.employee_id
            LEFT JOIN Employee AS m ON m.employee_id = lr.approved_by
            WHERE CONCAT(e.first_name, ' ', e.last_name) LIKE %s
        """
        params = [f"%{name}%"]
        if status != "All":
            sql += " AND lr.status = %s"
            params.append(status)
        result = run_query(sql + " ORDER BY lr.start_date", params)
        st.caption(f"{len(result)} request(s) found")
        st.dataframe(result, use_container_width=True, hide_index=True)

    with tab_add:
        emps = employees(only_active=True)
        with st.form("add_leave", clear_on_submit=True):
            c1, c2 = st.columns(2)
            emp_id = c1.selectbox("Employee ", emps["employee_id"],
                                  format_func=lambda i: emps.set_index("employee_id").loc[i, "name"])
            leave_type = c2.selectbox("Leave type", ["Annual", "Sick", "Excuse", "Unpaid", "Maternity"])
            start = c1.date_input("Start date", dt.date.today())
            end = c2.date_input("End date", dt.date.today())
            reason = st.text_input("Reason")
            submitted = st.form_submit_button("Send request", type="primary")

        if submitted:
            new_id = next_id("Leave_Request", "leave_id")
            try:
                run_change(
                    """INSERT INTO Leave_Request (leave_id, employee_id, leave_type, start_date,
                           end_date, reason, status, approved_by)
                       VALUES (%s, %s, %s, %s, %s, %s, 'Pending', NULL)""",
                    (new_id, int(emp_id), leave_type, start, end, reason or None))
                st.success(f"Leave request was sent (leave_id = {new_id}).")
            except mysql.connector.Error as err:
                show_db_error(err)

    with tab_update:
        st.write("When a request is approved, the trigger **trg_cancel_shifts_on_leave** "
                 "cancels the employee's scheduled shifts in these dates.")
        pending = run_query("""
            SELECT lr.leave_id, CONCAT(e.first_name, ' ', e.last_name) AS name,
                   lr.start_date, lr.end_date, lr.employee_id
            FROM Leave_Request AS lr
            INNER JOIN Employee AS e ON e.employee_id = lr.employee_id
            WHERE lr.status = 'Pending' ORDER BY lr.leave_id""")
        if pending.empty:
            st.info("There are no pending leave requests.")
            return
        labels = {r.leave_id: f"{r.leave_id} - {r.name} ({r.start_date} / {r.end_date})"
                  for r in pending.itertuples()}
        managers = run_query("""
            SELECT DISTINCT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) AS name
            FROM Employee AS e
            WHERE e.role_id IN (1, 4) ORDER BY e.employee_id""")
        with st.form("decide_leave"):
            c1, c2, c3 = st.columns([3, 2, 1])
            leave_id = c1.selectbox("Pending request", list(labels), format_func=labels.get)
            manager = c2.selectbox("Manager", managers["employee_id"],
                                   format_func=lambda i: managers.set_index("employee_id").loc[i, "name"])
            decision = c3.radio("Decision", ["Approved", "Rejected"])
            submitted = st.form_submit_button("Save decision", type="primary")

        if submitted:
            try:
                run_change("UPDATE Leave_Request SET status = %s, approved_by = %s WHERE leave_id = %s",
                           (decision, int(manager), int(leave_id)))
                st.success(f"Leave request {leave_id} is now {decision}.")
                req = pending.set_index("leave_id").loc[leave_id]
                cancelled = run_query(
                    """SELECT assignment_id, work_date, status FROM Shift_Assignment
                       WHERE employee_id = %s AND work_date BETWEEN %s AND %s""",
                    (int(req["employee_id"]), req["start_date"], req["end_date"]))
                if not cancelled.empty:
                    st.write("Shifts of the employee in these dates:")
                    st.dataframe(cancelled, use_container_width=True, hide_index=True)
            except mysql.connector.Error as err:
                show_db_error(err)


# ---------------------------------------------------------------
# Page 4: Payroll (salary calculation)
# ---------------------------------------------------------------
# salary = regular hours x hourly rate + overtime hours x hourly rate x 1.5
SALARY_SQL = """
    SELECT e.employee_id,
           CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
           d.department_name,
           e.hourly_rate,
           ROUND(SUM(TIME_TO_SEC(TIMEDIFF(sa.actual_end_time, sa.actual_start_time))) / 3600
                 - SUM(sa.overtime_hours), 2) AS regular_hours,
           SUM(sa.overtime_hours) AS overtime_hours,
           ROUND((SUM(TIME_TO_SEC(TIMEDIFF(sa.actual_end_time, sa.actual_start_time))) / 3600
                  - SUM(sa.overtime_hours)) * e.hourly_rate
                 + SUM(sa.overtime_hours) * e.hourly_rate * 1.5, 2) AS salary,
           EXISTS (SELECT 1 FROM Payroll AS p
                   WHERE p.employee_id = e.employee_id AND p.payroll_period = %s) AS already_saved
    FROM Shift_Assignment AS sa
    INNER JOIN Employee AS e ON e.employee_id = sa.employee_id
    INNER JOIN Department AS d ON d.department_id = e.department_id
    WHERE sa.status = 'Completed'
      AND LEFT(sa.work_date, 7) = %s
    GROUP BY e.employee_id, employee_name, d.department_name, e.hourly_rate
    ORDER BY e.employee_id
"""


def payroll_page():
    st.header("Payroll")
    tab_list, tab_calc, tab_pay = st.tabs(["Search payroll", "Calculate salaries", "Pay salaries"])

    periods = run_query("SELECT DISTINCT payroll_period FROM Payroll ORDER BY payroll_period DESC")

    # ----- retrieval / search -----
    with tab_list:
        c1, c2, c3 = st.columns([2, 1, 1])
        name = c1.text_input("Search by employee name ")
        period = c2.selectbox("Payroll period", ["All"] + periods["payroll_period"].tolist())
        status = c3.selectbox("Payment status", ["All", "Pending", "Paid"])

        sql = """
            SELECT p.payroll_id, p.payroll_period,
                   CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                   d.department_name, e.hourly_rate,
                   p.total_hours_worked AS regular_hours, p.total_overtime_hours AS overtime_hours,
                   p.calculated_salary, p.payment_status, p.payment_date
            FROM Payroll AS p
            INNER JOIN Employee AS e ON e.employee_id = p.employee_id
            INNER JOIN Department AS d ON d.department_id = e.department_id
            WHERE CONCAT(e.first_name, ' ', e.last_name) LIKE %s
        """
        params = [f"%{name}%"]
        if period != "All":
            sql += " AND p.payroll_period = %s"
            params.append(period)
        if status != "All":
            sql += " AND p.payment_status = %s"
            params.append(status)
        result = run_query(sql + " ORDER BY p.payroll_period DESC, p.payroll_id", params)
        result["payment_date"] = result["payment_date"].apply(lambda v: "" if v is None or pd.isna(v) else v)

        m1, m2, m3 = st.columns(3)
        m1.metric("Records", len(result))
        m2.metric("Total salary", f"{result['calculated_salary'].astype(float).sum():,.2f}")
        m3.metric("Average salary",
                  f"{result['calculated_salary'].astype(float).mean():,.2f}" if len(result) else "0.00")
        st.dataframe(result, use_container_width=True, hide_index=True)

    # ----- salary calculation (insertion inside a transaction) -----
    with tab_calc:
        st.write("Salaries are calculated from the **completed shifts** of the month: "
                 "regular hours x hourly rate + overtime hours x hourly rate x 1.5.")
        month = st.text_input("Month (YYYY-MM)", "2026-11")

        preview = run_query(SALARY_SQL, (month, month))
        if preview.empty:
            st.info("There are no completed shifts in this month.")
        else:
            preview["already_saved"] = preview["already_saved"].map({1: "Yes", 0: "No"})
            st.dataframe(preview, use_container_width=True, hide_index=True)
            st.caption(f"Total salary for {month}: {preview['salary'].astype(float).sum():,.2f}")

            new_rows = preview[preview["already_saved"] == "No"]
            if new_rows.empty:
                st.success("The payroll of this month is already saved.")
            elif st.button(f"Save {len(new_rows)} payroll record(s)", type="primary"):
                conn = get_connection()
                try:
                    conn.start_transaction()
                    cur = conn.cursor()
                    new_id = next_id("Payroll", "payroll_id")
                    for r in new_rows.itertuples():
                        cur.execute(
                            """INSERT INTO Payroll (payroll_id, employee_id, payroll_period,
                                   total_hours_worked, total_overtime_hours, calculated_salary,
                                   payment_status, payment_date)
                               VALUES (%s, %s, %s, %s, %s, %s, 'Pending', NULL)""",
                            (new_id, int(r.employee_id), month, float(r.regular_hours),
                             float(r.overtime_hours), float(r.salary)))
                        new_id += 1
                    conn.commit()        # all records are saved together
                    st.success(f"{len(new_rows)} payroll record(s) saved for {month}.")
                except mysql.connector.Error as err:
                    conn.rollback()      # nothing is saved if one insert fails
                    show_db_error(err)
                finally:
                    conn.close()

    # ----- updating: pay salaries -----
    with tab_pay:
        pending = run_query("""
            SELECT p.payroll_id, p.payroll_period,
                   CONCAT(e.first_name, ' ', e.last_name) AS name, p.calculated_salary
            FROM Payroll AS p
            INNER JOIN Employee AS e ON e.employee_id = p.employee_id
            WHERE p.payment_status = 'Pending'
            ORDER BY p.payroll_period, p.payroll_id""")
        if pending.empty:
            st.info("There are no pending salaries.")
            return
        labels = {r.payroll_id: f"{r.payroll_id} - {r.name} ({r.payroll_period}) - {float(r.calculated_salary):,.2f}"
                  for r in pending.itertuples()}
        with st.form("pay_salaries"):
            chosen = st.multiselect("Pending salaries", list(labels), format_func=labels.get)
            pay_date = st.date_input("Payment date", dt.date.today())
            submitted = st.form_submit_button("Mark as paid", type="primary")

        if submitted:
            if not chosen:
                st.warning("Please select at least one record.")
            else:
                marks = ", ".join(["%s"] * len(chosen))
                try:
                    run_change(f"""UPDATE Payroll SET payment_status = 'Paid', payment_date = %s
                                   WHERE payroll_id IN ({marks})""",
                               [pay_date] + [int(i) for i in chosen])
                    st.success(f"{len(chosen)} salary record(s) marked as paid.")
                    st.dataframe(run_query(f"SELECT * FROM Payroll WHERE payroll_id IN ({marks})",
                                           [int(i) for i in chosen]),
                                 use_container_width=True, hide_index=True)
                except mysql.connector.Error as err:
                    show_db_error(err)


# ---------------------------------------------------------------
# Main
# ---------------------------------------------------------------
st.set_page_config(page_title="Shift Tracking System", page_icon="🕒", layout="wide")
st.sidebar.title("🕒 Shift Tracking")
st.sidebar.caption("COE307 – Business Shift Tracking System")
page = st.sidebar.radio("Menu", ["Employees", "Shift Assignments", "Leave Requests", "Payroll"])

try:
    get_connection().close()
except mysql.connector.Error as err:
    st.error(f"Cannot connect to the database: {err.msg}")
    st.info("Check DB_CONFIG at the top of app.py (user, password, database name).")
    st.stop()

if page == "Employees":
    employees_page()
elif page == "Shift Assignments":
    shifts_page()
elif page == "Leave Requests":
    leaves_page()
else:
    payroll_page()
