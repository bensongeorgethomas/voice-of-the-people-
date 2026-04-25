# Voice of the People - Backend Setup

## 1. Installation
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## 2. Running the Server
Run the FastAPI application:
```bash
python main.py
```
Server will be available at: `http://localhost:8003`

## 3. Database Configuration
By default, the backend will try local PostgreSQL first:
`postgresql+psycopg2://postgres:1234@localhost:5432/voice_of_people`

If that is unavailable, it automatically falls back to local SQLite:
`sqlite:///./voice_of_people.db`

You can override the database explicitly with environment variables in `backend/.env`:
- `DATABASE_URL=...` (preferred)
- `SQLALCHEMY_DATABASE_URL=...`

## 4. Usage
- **Signup**: Open `../userreports/usersignup.html`
- **Login**: Open `../userreports/userlogin.html`
- **Report Issue**: Open `../userreports/reportissue.html`
