CREATE DATABASE shift_tracking_db;
USE shift_tracking_db;

CREATE TABLE Role (
    role_id INT NOT NULL PRIMARY KEY,
    role_name VARCHAR(50) NOT NULL,
    description VARCHAR(255) NULL
);

CREATE TABLE Department (
    department_id INT NOT NULL PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL,
    manager_id INT NULL UNIQUE
);

CREATE TABLE Employee (
    employee_id INT NOT NULL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL UNIQUE,
    hire_date DATE NOT NULL,
    hourly_rate DECIMAL(10,2) NOT NULL CHECK (hourly_rate >= 0),
    status VARCHAR(10) NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Inactive')),
    department_id INT NOT NULL,
    role_id INT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES Department(department_id),
    FOREIGN KEY (role_id) REFERENCES Role(role_id)
);

ALTER TABLE Department
    ADD FOREIGN KEY (manager_id) REFERENCES Employee(employee_id)
    ON DELETE SET NULL;

CREATE TABLE Shift (
    shift_id INT NOT NULL PRIMARY KEY,
    shift_name VARCHAR(50) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    break_duration_minutes INT NOT NULL DEFAULT 0 CHECK (break_duration_minutes >= 0),
    CONSTRAINT chk_shift_times CHECK (end_time > start_time)
);

CREATE TABLE Shift_Assignment (
    assignment_id INT NOT NULL PRIMARY KEY,
    employee_id INT NOT NULL,
    shift_id INT NOT NULL,
    work_date DATE NOT NULL,
    actual_start_time TIME NULL,
    actual_end_time TIME NULL,
    overtime_hours DECIMAL(5,2) NOT NULL DEFAULT 0.00 CHECK (overtime_hours >= 0),
    status VARCHAR(10) NOT NULL DEFAULT 'Scheduled',
    UNIQUE (employee_id, work_date),
    CONSTRAINT chk_assignment_status
        CHECK (status IN ('Scheduled', 'Completed', 'Absent', 'Cancelled')),
    CONSTRAINT chk_assignment_actual_times
        CHECK (actual_end_time IS NULL OR actual_start_time IS NULL OR actual_end_time > actual_start_time),
    FOREIGN KEY (employee_id) REFERENCES Employee(employee_id),
    FOREIGN KEY (shift_id) REFERENCES Shift(shift_id)
);

CREATE TABLE Leave_Request (
    leave_id INT NOT NULL PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type VARCHAR(30) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    reason VARCHAR(255) NULL,
    status VARCHAR(10) NOT NULL DEFAULT 'Pending',
    approved_by INT NULL,
    CONSTRAINT chk_leave_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_leave_status CHECK (status IN ('Pending', 'Approved', 'Rejected')),
    FOREIGN KEY (employee_id) REFERENCES Employee(employee_id),
    FOREIGN KEY (approved_by) REFERENCES Employee(employee_id) ON DELETE SET NULL
);

CREATE TABLE Payroll (
    payroll_id INT NOT NULL PRIMARY KEY,
    employee_id INT NOT NULL,
    payroll_period VARCHAR(7) NOT NULL,
    total_hours_worked DECIMAL(6,2) NOT NULL DEFAULT 0.00 CHECK (total_hours_worked >= 0),
    total_overtime_hours DECIMAL(6,2) NOT NULL DEFAULT 0.00 CHECK (total_overtime_hours >= 0),
    calculated_salary DECIMAL(12,2) NOT NULL DEFAULT 0.00 CHECK (calculated_salary >= 0),
    payment_status VARCHAR(10) NOT NULL DEFAULT 'Pending' CHECK (payment_status IN ('Pending', 'Paid')),
    payment_date DATE NULL,
    UNIQUE (employee_id, payroll_period),
    CONSTRAINT chk_payroll_paid_date
        CHECK ((payment_status = 'Paid' AND payment_date IS NOT NULL) OR
               (payment_status = 'Pending' AND payment_date IS NULL)),
    FOREIGN KEY (employee_id) REFERENCES Employee(employee_id)
);

INSERT INTO Role (role_id, role_name, description) VALUES
    (1, 'Top Manager', 'Hires HR and department managers, approves hire/termination requests, sees all reports and shifts'),
    (2, 'Human Resources', 'Creates shift templates, assigns shifts to employees, sends hire/termination requests, prepares monthly payroll'),
    (3, 'Employee', 'Views assigned shifts, submits leave requests to department manager, checks monthly worked hours and payment info'),
    (4, 'Department Manager', 'Sees the department shift schedule, approves/rejects leave requests of the team'),
    (5, 'Security Guard', 'Provides security of the store'),
    (6, 'Cook', 'Prepares food in the kitchen'),
    (7, 'Waiter', 'Serves customers in the dining area'),
    (8, 'Barista', 'Prepares coffee and beverages at the bar'),
    (9, 'Cashier', 'Handles payments at the cash desk'),
    (10, 'Cleaning Staff', 'Keeps the restaurant and kitchen clean');

INSERT INTO Department (department_id, department_name, manager_id) VALUES
    (1, 'Management', NULL),
    (2, 'Human Resources', NULL),
    (3, 'Kitchen', NULL),
    (4, 'Service', NULL),
    (5, 'Bar', NULL),
    (6, 'Cashier', NULL),
    (7, 'Cleaning', NULL),
    (8, 'Accounting', NULL),
    (9, 'Security', NULL),
    (10, 'Purchasing', NULL);

INSERT INTO Employee (employee_id, first_name, last_name, email, phone, hire_date, hourly_rate, status, department_id, role_id) VALUES
    (1, 'Zülal Begüm', 'Özgün', 'zulal.ozgun@example.com', '+90 532 107 13 21', '2019-03-01', 450.00, 'Active', 1, 1),
    (2, 'Yusuf', 'Sever', 'yusuf.sever@example.com', '+90 532 114 16 22', '2020-01-15', 320.00, 'Active', 2, 2),
    (3, 'Ece', 'Kıral', 'ece.kiral@example.com', '+90 532 121 19 23', '2020-06-01', 280.00, 'Active', 3, 4),
    (4, 'Berra', 'Kızak', 'berra.kizak@example.com', '+90 532 128 22 24', '2020-09-10', 270.00, 'Active', 4, 4),
    (5, 'Ömer', 'Karlı', 'omer.karli@example.com', '+90 532 135 25 25', '2021-02-01', 260.00, 'Active', 5, 4),
    (6, 'Efe', 'Orhan', 'efe.orhan@example.com', '+90 532 142 28 26', '2021-04-12', 250.00, 'Active', 6, 4),
    (7, 'Arif', 'Kırımtay', 'arif.kirimtay@example.com', '+90 532 149 31 27', '2021-05-03', 230.00, 'Active', 7, 4),
    (8, 'Merve', 'Selçuk', 'merve.selcuk@example.com', '+90 532 156 34 28', '2021-07-19', 290.00, 'Active', 8, 4),
    (9, 'Emirhan', 'Otay', 'emirhan.otay@example.com', '+90 532 163 37 29', '2021-11-01', 240.00, 'Active', 9, 4),
    (10, 'Hatice', 'Aksoy', 'hatice.aksoy@example.com', '+90 532 170 40 30', '2022-01-10', 255.00, 'Active', 10, 4),
    (11, 'Ayşe', 'Demir', 'ayse.demir@example.com', '+90 532 177 43 31', '2022-03-14', 210.00, 'Active', 2, 3),
    (12, 'Mahmut', 'Elma', 'mahmut.elma@example.com', '+90 532 184 46 32', '2022-05-02', 190.00, 'Active', 3, 6),
    (13, 'Ebrar', 'Bilgili', 'ebrar.bilgili@example.com', '+90 532 191 49 33', '2022-08-22', 185.00, 'Active', 3, 6),
    (14, 'Melisa', 'Tan', 'melisa.tan@example.com', '+90 532 198 52 34', '2023-01-09', 150.00, 'Active', 4, 7),
    (15, 'Eren', 'Acar', 'eren.acar@example.com', '+90 532 205 55 35', '2023-02-20', 150.00, 'Active', 4, 7);

UPDATE Department SET manager_id = 1 WHERE department_id = 1;
UPDATE Department SET manager_id = 2 WHERE department_id = 2;
UPDATE Department SET manager_id = 3 WHERE department_id = 3;
UPDATE Department SET manager_id = 4 WHERE department_id = 4;
UPDATE Department SET manager_id = 5 WHERE department_id = 5;
UPDATE Department SET manager_id = 6 WHERE department_id = 6;
UPDATE Department SET manager_id = 7 WHERE department_id = 7;
UPDATE Department SET manager_id = 8 WHERE department_id = 8;
UPDATE Department SET manager_id = 9 WHERE department_id = 9;
UPDATE Department SET manager_id = 10 WHERE department_id = 10;

INSERT INTO Shift (shift_id, shift_name, start_time, end_time, break_duration_minutes) VALUES
    (1, 'Morning', '08:00:00', '16:00:00', 30),
    (2, 'Afternoon', '12:00:00', '20:00:00', 30),
    (3, 'Evening', '15:00:00', '23:00:00', 30),
    (4, 'Early Morning', '06:00:00', '14:00:00', 30),
    (5, 'Office Hours', '09:00:00', '18:00:00', 60),
    (6, 'Lunch Rush', '11:00:00', '15:00:00', 15),
    (7, 'Dinner Rush', '17:00:00', '22:00:00', 15),
    (8, 'Half Day Morning', '08:00:00', '12:00:00', 0),
    (9, 'Half Day Afternoon', '13:00:00', '17:00:00', 0),
    (10, 'Weekend Long', '10:00:00', '22:00:00', 60);

INSERT INTO Shift_Assignment (assignment_id, employee_id, shift_id, work_date, actual_start_time, actual_end_time, overtime_hours, status) VALUES
    (1, 12, 1, '2026-11-02', '08:00:00', '19:00:00', 3.00, 'Completed'),
    (2, 12, 1, '2026-11-03', '08:00:00', '19:00:00', 3.00, 'Completed'),
    (3, 12, 1, '2026-11-04', '08:00:00', '19:00:00', 3.00, 'Completed'),
    (4, 12, 1, '2026-11-05', '08:00:00', '19:00:00', 3.00, 'Completed'),
    (5, 12, 1, '2026-11-06', '08:00:00', '16:00:00', 0.00, 'Completed'),
    (6, 14, 2, '2026-11-02', '12:00:00', '23:00:00', 3.00, 'Completed'),
    (7, 14, 2, '2026-11-03', '12:00:00', '23:00:00', 3.00, 'Completed'),
    (8, 14, 2, '2026-11-04', '12:00:00', '23:00:00', 3.00, 'Completed'),
    (9, 14, 2, '2026-11-05', '12:00:00', '23:00:00', 3.00, 'Completed'),
    (10, 14, 2, '2026-11-06', NULL, NULL, 0.00, 'Absent'),
    (11, 13, 4, '2026-11-02', '06:00:00', '15:00:00', 1.00, 'Completed'),
    (12, 13, 4, '2026-11-03', '06:05:00', '14:00:00', 0.00, 'Completed'),
    (13, 5, 6, '2026-11-03', NULL, NULL, 0.00, 'Cancelled'),
    (14, 12, 1, '2026-11-23', NULL, NULL, 0.00, 'Scheduled');

INSERT INTO Leave_Request (leave_id, employee_id, leave_type, start_date, end_date, reason, status, approved_by) VALUES
    (1, 12, 'Annual', '2026-12-01', '2026-12-05', 'Family vacation', 'Approved', 3),
    (2, 14, 'Sick', '2026-11-06', '2026-11-06', 'Flu, doctor report attached', 'Approved', 4),
    (3, 1, 'Annual', '2026-12-20', '2026-12-27', 'New year holiday', 'Pending', NULL),
    (4, 7, 'Excuse', '2026-11-12', '2026-11-12', 'Wedding of a relative', 'Approved', 1),
    (5, 8, 'Unpaid', '2026-11-25', '2026-11-28', 'Personal reasons', 'Rejected', 1),
    (6, 9, 'Sick', '2026-11-03', '2026-11-04', 'Dental surgery', 'Approved', 1),
    (7, 2, 'Annual', '2026-12-10', '2026-12-12', 'Moving to a new house', 'Pending', NULL),
    (8, 13, 'Excuse', '2026-11-18', '2026-11-18', 'University exam', 'Rejected', 3),
    (9, 10, 'Annual', '2027-01-05', '2027-01-09', 'Visiting hometown', 'Pending', NULL),
    (10, 5, 'Sick', '2026-10-14', '2026-10-15', 'Medical check-up', 'Approved', 1),
    (11, 8, 'Maternity', '2027-02-01', '2027-04-30', 'Maternity leave', 'Approved', 1),
    (12, 11, 'Annual', '2026-12-28', '2026-12-31', 'End of year holiday', 'Pending', NULL);

INSERT INTO Payroll (payroll_id, employee_id, payroll_period, total_hours_worked, total_overtime_hours, calculated_salary, payment_status, payment_date) VALUES
    (1, 12, '2026-09', 176.00, 14.00, 37430.00, 'Paid', '2026-10-05'),
    (2, 14, '2026-09', 168.00, 9.50, 27337.50, 'Paid', '2026-10-05'),
    (3, 1, '2026-10', 180.00, 0.00, 81000.00, 'Paid', '2026-11-05'),
    (4, 2, '2026-10', 176.00, 2.00, 57280.00, 'Paid', '2026-11-05'),
    (5, 3, '2026-10', 176.00, 6.00, 51800.00, 'Paid', '2026-11-05'),
    (6, 11, '2026-10', 172.00, 0.00, 36120.00, 'Paid', '2026-11-05'),
    (7, 12, '2026-10', 176.00, 18.50, 38712.50, 'Paid', '2026-11-05'),
    (8, 13, '2026-10', 168.00, 7.00, 33022.50, 'Paid', '2026-11-05'),
    (9, 14, '2026-10', 160.00, 12.00, 26700.00, 'Pending', NULL),
    (10, 10, '2026-10', 152.00, 4.00, 40290.00, 'Pending', NULL),
    (11, 6, '2026-10', 176.00, 3.50, 45312.50, 'Pending', NULL),
    (12, 7, '2026-10', 144.00, 5.00, 34845.00, 'Pending', NULL),
    (13, 9, '2026-10', 120.00, 0.00, 28800.00, 'Pending', NULL),
    (14, 5, '2026-10', 160.00, 1.50, 42185.00, 'Pending', NULL);
