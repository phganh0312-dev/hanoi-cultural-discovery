# MySQL database

This directory contains a structure-only snapshot, a public-content demo seed, and documentation generated from the project's current MySQL database.

## Requirements

- MySQL Server 8.0 or compatible MySQL 8.x.
- MySQL command-line client (`mysql`).
- Python 3.10+ and the project requirements for running the API.

## Install MySQL

Install MySQL Community Server 8.x and its command-line client for your operating system. On Windows, use the MySQL Installer and make sure the MySQL service is running. Set a local administrator password during setup; use your own local credentials in `.env`.

## Create an empty local database

`schema.sql` creates and selects the database `do_an_1`, then creates all 16 tables, columns, keys, indexes, and foreign-key constraints captured from the current MySQL instance. Import it into a fresh local database.

**Do not run these commands against the populated database used by the current project.** Use an isolated MySQL instance or an empty database. If the target database needs another name, replace `do_an_1` in the `CREATE DATABASE` and `USE` statements in `schema.sql`, use that same name in the seed command, and set `DB_NAME` to match.

On a shell that supports input redirection:

```sh
mysql -u root -p --default-character-set=utf8mb4 < database/schema.sql
```

From PowerShell, run the same client command through `cmd`:

```powershell
cmd /c "mysql -u root -p --default-character-set=utf8mb4 < database\schema.sql"
```

The command prompts for the local MySQL password. It does not connect to or update the database used to create this snapshot.

## Import demo content

```powershell
cmd /c "mysql -u root -p do_an_1 < database\seed_demo.sql"
```

The seed contains existing public categories, cultural places, tags, events, event schedules, and their mapping rows. It excludes accounts, sessions, reviews, favorites, visit history, personal places, and diary data. Import it once into the newly created database; it is not a reset or repeatable migration script.

## Configure the API

From the repository root, copy `.env.example` to `.env` and set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` for the local database. Keep `.env` private. Generate a private `JWT_SECRET_KEY` for authentication. `OPENAI_API_KEY` is needed only for the AI assistant. Never commit real credentials.

For Vite, copy `frontend/.env.example` to `frontend/.env` if you need to change `VITE_API_BASE_URL`; `/api` works with the development proxy in `frontend/vite.config.js`.

## Start and verify locally

In one terminal at the repository root:

```powershell
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open the Vite URL shown in the terminal. The default API proxy forwards `/api` to FastAPI at `http://127.0.0.1:8000`. Check the database connection at `http://127.0.0.1:8000/health/db` and the available API routes at `http://127.0.0.1:8000/docs`.

To confirm the imported schema and demo rows:

```powershell
mysql -u root -p do_an_1 -e "SHOW TABLES; SELECT COUNT(*) AS places FROM place; SELECT COUNT(*) AS events FROM event;"
```

See [Database_Design.md](Database_Design.md) and [ERD.png](ERD.png) for the schema overview.
