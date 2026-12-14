DELIMITER $$
CREATE TRIGGER trg_check_shift_assignment
BEFORE INSERT ON Shift_Assignment
FOR EACH ROW
BEGIN
    IF (SELECT status FROM Employee WHERE employee_id = NEW.employee_id) = 'Inactive' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Shift cannot be assigned to an inactive employee';
    END IF;
    IF EXISTS (
        SELECT 1 FROM Leave_Request
        WHERE employee_id = NEW.employee_id
          AND status = 'Approved'
          AND NEW.work_date BETWEEN start_date AND end_date
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Employee is on approved leave on this date';
    END IF;
END$$
CREATE TRIGGER trg_cancel_shifts_on_leave
AFTER UPDATE ON Leave_Request
FOR EACH ROW
BEGIN
    IF NEW.status = 'Approved' AND OLD.status <> 'Approved' THEN
        UPDATE Shift_Assignment SET status = 'Cancelled'
        WHERE employee_id = NEW.employee_id
          AND status = 'Scheduled'
          AND work_date BETWEEN NEW.start_date AND NEW.end_date;
    END IF;
END$$
DELIMITER ;
