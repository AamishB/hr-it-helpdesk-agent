-- Managers first (others reference them)
INSERT INTO helpdesk.employees VALUES
 ('E101','Priya Sharma','priya.sharma@acmecorp.example','+91-90000-00101','HR','HR Manager',NULL,'Bengaluru','2019-04-01'),
 ('E105','Sneha Kapoor','sneha.kapoor@acmecorp.example','+91-90000-00105','Engineering','Engineering Manager',NULL,'Bengaluru','2018-11-05'),
 ('E106','Vikram Nair','vikram.nair@acmecorp.example','+91-90000-00106','IT','IT Manager',NULL,'Pune','2017-06-19');

INSERT INTO helpdesk.employees VALUES
 ('E102','Rahul Verma','rahul.verma@acmecorp.example','+91-90000-00102','Engineering','Software Engineer','E105','Bengaluru','2022-07-11'),
 ('E103','Ananya Iyer','ananya.iyer@acmecorp.example','+91-90000-00103','HR','HR Executive','E101','Bengaluru','2023-01-16'),
 ('E104','Arjun Mehta','arjun.mehta@acmecorp.example','+91-90000-00104','IT','IT Support Engineer','E106','Pune','2021-09-01'),
 ('E107','Kavya Reddy','kavya.reddy@acmecorp.example','+91-90000-00107','Engineering','Data Analyst','E105','Hyderabad','2024-03-04'),
 ('E108','Rohan Das','rohan.das@acmecorp.example','+91-90000-00108','Sales','Sales Executive',NULL,'Mumbai','2025-08-18');

INSERT INTO helpdesk.leave_balances (employee_id, leave_type, year, entitled, used) VALUES
 ('E101','annual',2026,18,10), ('E101','sick',2026,12,1), ('E101','casual',2026,6,3),
 ('E102','annual',2026,18,6),  ('E102','sick',2026,12,2), ('E102','casual',2026,6,4),
 ('E103','annual',2026,18,15), ('E103','sick',2026,12,0), ('E103','casual',2026,6,6),
 ('E104','annual',2026,18,9),  ('E104','sick',2026,12,5), ('E104','casual',2026,6,2),
 ('E105','annual',2026,18,12), ('E105','sick',2026,12,3), ('E105','casual',2026,6,1),
 ('E106','annual',2026,18,4),  ('E106','sick',2026,12,0), ('E106','casual',2026,6,0),
 ('E107','annual',2026,18,18), ('E107','sick',2026,12,7), ('E107','casual',2026,6,5),
 ('E108','annual',2026,6,1),   ('E108','sick',2026,4,0),  ('E108','casual',2026,2,2);

INSERT INTO helpdesk.it_assets VALUES
 ('LT-0412','E102','Laptop','Dell Latitude 7440','2022-07-11','2026-07-10'),
 ('LT-0533','E107','Laptop','MacBook Air M3','2024-03-04','2027-03-03'),
 ('MN-0098','E102','Monitor','Dell P2723QE','2023-02-01','2026-01-31'),
 ('LT-0601','E108','Laptop','Lenovo ThinkPad T14','2025-08-18','2028-08-17'),
 ('PH-0021','E104','Phone','Pixel 8','2024-05-10','2026-05-09');