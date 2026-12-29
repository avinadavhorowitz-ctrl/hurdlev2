# The Hurdle (Web Edition)

A Flask + Neon (PostgreSQL) + JavaScript web version of The Hurdle with:
- Login & registration screen (new users require admin approval)
- Admin panel to approve/revoke/delete users and add/remove words from `options` and `guesses`
- Neon PostgreSQL storage for both user accounts and wordlists
- Ready for deployment on GitHub + Render

## 1. Set up Neon
1. Create a free PostgreSQL database at https://neon.tech.
2. Copy the **Connection String** (`postgresql://...`).

## 2. Seed Your Wordlists (One-Time)
Copy your original `Script1.js` (containing `const options = [...]` and `const guesses = [...]`) into this folder, create a `.env` file based on `.env.example`, and run:
```bash
pip install -r requirements.txt
python seed_words.py Script1.js
```

## 3. Deploy to GitHub + Render
1. Push this project folder to a new GitHub repository (make sure `.env` is NOT committed).
2. In Render, click **New + -> Web Service** and connect your GitHub repo.
3. Render will detect `render.yaml` / `Procfile` automatically, or set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Add these **Environment Variables** in Render:
   - `DATABASE_URL` (your Neon connection string)
   - `SECRET_KEY` (any long random string)
   - `ADMIN_USERNAME` (e.g. `admin`)
   - `ADMIN_PASSWORD` (your chosen admin password)
5. Deploy!
