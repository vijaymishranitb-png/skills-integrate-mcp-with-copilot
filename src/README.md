# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.

## Staff login

Only signed-in teachers can register or unregister students. Activity listings and
participant names remain publicly viewable.

1. Copy `.env.example` to `.env` and set `SESSION_SECRET` to a random value of at
   least 32 characters. Keep `.env` private and do not commit it.
2. Copy `src/teachers.example.json` to `src/teachers.json`. The local credentials
   file is ignored by Git.
3. Generate a salted password hash without putting the password in shell history:

   ```
   python -c "from getpass import getpass; from src.auth import hash_password; print(hash_password(getpass('Teacher password: ')))"
   ```

4. Add one entry per teacher to `src/teachers.json`:

   ```
   {
     "teachers": [
       {
         "username": "teacher-name",
         "password_hash": "paste-the-generated-hash-here"
       }
     ]
   }
   ```

Set `SESSION_COOKIE_SECURE=false` in `.env` only when testing over plain HTTP on
localhost. Use HTTPS and leave it enabled for shared or deployed environments.
