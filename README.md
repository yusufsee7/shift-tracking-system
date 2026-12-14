# Business Shift Tracking System

A relational database for tracking employee shifts, attendance, leave requests and monthly payroll in businesses such as restaurants, cafés and retail stores — with a small web interface on top.

Developed as the group project of the **COE307 Database Management Systems** course at İstinye University by **Yusuf Sever** and **Zülal Begüm Özgün**.

## Features

- **Employees and roles:** departments, roles, hourly rates, active/inactive status
- **Shift scheduling:** shift templates and daily assignments (one shift per employee per day)
- **Attendance and overtime:** actual check-in/check-out times and overtime hours
- **Leave management:** leave requests with approval by a manager
- **Payroll:** monthly salary = regular hours × hourly rate + overtime hours × hourly rate × 1.5

## Database

- 7 tables: `Role`, `Department`, `Employee`, `Shift`, `Shift_Assignment`, `Leave_Request`, `Payroll`
- Normalized to **3NF**, with primary keys, foreign keys, `UNIQUE` and `CHECK` constraints
- Stored procedures, stored functions, views, triggers and transactions (JOIN, GROUP BY, HAVING, subqueries)

Triggers:

| Trigger | What it does |
| --- | --- |
| `trg_check_shift_assignment` | Blocks a new shift for an inactive employee or an employee on approved leave |
| `trg_cancel_shifts_on_leave` | Cancels the employee's scheduled shifts when a leave request is approved |

## Interface

A web interface built with **Python** and **Streamlit**, connected to the MySQL database:

| Page | Search / list | Insert | Update |
| --- | --- | --- | --- |
| Employees | by name, department, status | new employee | contact info, rate, status, department, role |
| Shift Assignments | by date range, department, status | assign a shift | check-in/out times, overtime, status |
| Leave Requests | by name, status | new request | approve / reject |
| Payroll | by period, payment status | calculate a month's salaries | mark as paid |

## Project Structure

```
database/
  schema_and_data.sql   # CREATE TABLE statements and sample data
  triggers.sql          # triggers
app/
  app.py                # Streamlit interface
  requirements.txt
```

## How to Run

1. Create the database in MySQL:
   ```bash
   mysql -u root -p < database/schema_and_data.sql
   mysql -u root -p shift_tracking_db < database/triggers.sql
   ```
2. Write your MySQL user and password in `DB_CONFIG` at the top of `app/app.py`.
3. Install the packages and start the interface:
   ```bash
   cd app
   pip install -r requirements.txt
   streamlit run app.py
   ```
   The app opens at http://localhost:8501.

## Technologies

MySQL · SQL · Python · Streamlit · pandas · mysql-connector-python
