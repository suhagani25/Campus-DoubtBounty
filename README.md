# Campus DoubtBounty 🎓

## Project Overview

Campus DoubtBounty is a collaborative learning platform where students can ask questions, answer doubts, help other students and earn points through participation.

This project is being developed by a team of five members.

---

# Person 1 – Authentication & Account Management

## 1. Work Completed by Person 1

Person 1 has worked on the backend authentication and account management module.

The following features have been implemented:

- User Registration API
- User Login API
- Password Hashing using bcrypt
- JWT Token Generation
- JWT Token Verification
- Protected API for logged-in users
- Role-based Permission Checking
- Campus Management APIs
- Subject Management APIs

## 2. Project Files Created

| File                  | Purpose                                              |
| --------------------- | ---------------------------------------------------- |
| `auth.py`             | JWT token generation, verification and role checking |
| `routers/accounts.py` | User registration, login and profile APIs            |
| `routers/campuses.py` | Campus listing and campus creation                   |
| `routers/subjects.py` | Subject listing, creation and status update          |
| `database.py`         | PostgreSQL database connection                       |
| `schemas.py`          | Request data validation                              |
| `main.py`             | FastAPI application and router registration          |
| `database/schema.sql` | SQL commands for creating database tables            |

## 3. Authentication APIs

### Register API

**Endpoint:** `POST /auth/register`

Purpose:

- Creates a new user account.
- Checks whether the email is already registered.
- Hashes the password using bcrypt.
- Saves user details in the PostgreSQL database.

### Login API

**Endpoint:** `POST /auth/login`

Purpose:

- Checks the user's email and password.
- Verifies the password using bcrypt.
- Generates a JWT access token after successful login.

### Current User API

**Endpoint:** `GET /auth/me`

Purpose:

- Checks the JWT token.
- Verifies whether the user is logged in.
- Returns the logged-in user's ID, name, email and role.

This API is protected and requires a valid Bearer token.

## 4. JWT Authentication

JWT is used to authenticate users.

The authentication flow:

1. User registers an account.
2. User logs in using email and password.
3. Backend verifies the password.
4. Backend generates a JWT token.
5. User sends the token to protected APIs.
6. Backend verifies the token before allowing access.

## 5. Password Security

Passwords are not stored as plain text.

The bcrypt library is used to:

- Hash passwords during registration.
- Verify passwords during login.

## 6. User Roles

The project uses these roles:

- `member` – Regular student account.
- `campus_admin` – Campus-level administrator.
- `org_admin` – Organization-level administrator.

Role-based permission checking is implemented using `require_roles()` in `auth.py`.

Currently, campus and subject creation APIs require the `org_admin` role.

## 7. Campus Management APIs

| Method | Endpoint     | Purpose             |
| ------ | ------------ | ------------------- |
| GET    | `/campuses/` | Get all campuses    |
| POST   | `/campuses/` | Create a new campus |

Only users with the `org_admin` role can create a campus.

## 8. Subject Management APIs

| Method | Endpoint                        | Purpose                          |
| ------ | ------------------------------- | -------------------------------- |
| GET    | `/subjects/`                    | Get all active subjects          |
| POST   | `/subjects/`                    | Create a new subject             |
| PATCH  | `/subjects/{subject_id}/status` | Activate or deactivate a subject |

Only users with the `org_admin` role can create or update subjects.

## 9. PostgreSQL Database

The following tables have been created:

### users

Stores user account information:

- id
- name
- email
- password_hash
- role
- created_at
- campus_id

### campuses

Stores campus information:

- id
- name
- location
- created_at

### subjects

Stores subject information:

- id
- name
- slug
- is_active
- created_at

SQL setup file:

`backend/database/schema.sql`

Run this file in pgAdmin Query Tool to create the required tables.

## 10. How to Run the Backend

### Step 1: Clone the repository

```bash
git clone <repository-url>
cd Campus-DoubtBounty
```

### Step 2: Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r backend/requirements.txt
```

### Step 4: Configure environment

Create your own `.env` file using `.env.example` as a reference.

Configure your PostgreSQL connection details and required secrets.

Never upload your actual `.env` file to GitHub.

### Step 5: Set up database

Create a PostgreSQL database in pgAdmin and run:

`backend/database/schema.sql`

### Step 6: Start FastAPI

```bash
cd backend
uvicorn main:app --reload
```

Backend URL:

[http://127.0.0.1:8000/docs?#/](http://127.0.0.1:8000/docs?#/)

Swagger API documentation:

[http://127.0.0.1:8000/docs?#/](http://127.0.0.1:8000/docs?#/)

## 11. API Testing Completed

The following authentication tests have been performed:

- User registration – Successful
- Duplicate email registration – Returns 409 Conflict
- User login – Successful
- JWT token generation – Successful
- Protected `/auth/me` API – Successful after authorization

Campus and Subject APIs should also be tested by the team.

## 12. Important Notes for Other Team Members

1. Read the existing authentication code before creating new APIs.
2. Use the existing PostgreSQL database connection from `database.py`.
3. Use `get_current_user` when an API needs a logged-in user.
4. Use `require_roles()` when an API needs role-based permissions.
5. Do not store plain-text passwords.
6. Do not create another authentication system.
7. Keep your code in separate routers or modules according to your assigned responsibility.
8. Test your APIs using Swagger before integrating them.

**Important:** Registration currently uses the database's default role. An organization admin account must have the `org_admin` role assigned before testing campus and subject creation.

---

## 13. Team Work Division

| Member   | Responsibility                                       |
| -------- | ---------------------------------------------------- |
| Person 1 | Authentication, accounts, campuses and subjects      |
| Person 2 | Doubts and wallet system                             |
| Person 3 | Answers, voting and answer acceptance                |
| Person 4 | Leaderboard, profiles, moderation and weekly digest  |
| Person 5 | Seed data, expiry, testing, frontend and integration |

## Current Status

**Person 1:** Authentication and account APIs implemented.

**Remaining project work:** Other team members will implement their assigned modules and integrate them with the existing backend.

## Project Goal

To build a platform where students can ask doubts, share knowledge, help each other and earn recognition for their contributions.
