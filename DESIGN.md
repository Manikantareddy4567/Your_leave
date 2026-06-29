# Leave Request CLI — System Design

## Architecture: Layered (3-tier)

```
CLI Layer        →  src/cli/         (argparse commands, user I/O)
Service Layer    →  src/services/    (business logic, validation)
Data Layer       →  src/db/ + models/ (SQLite, ORM-style models)
```

## Design Principles
- Single Responsibility: each module does one thing
- Dependency Inversion: CLI calls services, services call DB — never reversed
- Fail-fast validation at service layer, never in CLI or DB
- All DB access through Repository pattern (no raw SQL in business logic)

## Data Model

Employee
  - id (PK), name, email, department, role (employee | manager)

LeaveRequest
  - id (PK), employee_id (FK), leave_type, start_date, end_date,
    days, reason, status (PENDING | APPROVED | REJECTED | CANCELLED),
    approved_by (FK nullable), created_at, updated_at

LeaveBalance
  - id (PK), employee_id (FK), year, casual_total, casual_used,
    sick_total, sick_used, annual_total, annual_used

## Leave Rules (Business Logic)
- Casual: 12 days/year
- Sick:   15 days/year
- Annual: 21 days/year
- No overlapping leaves for same employee
- Cannot cancel APPROVED/REJECTED requests
- Only managers can approve/reject
- Weekend days not counted in leave days
