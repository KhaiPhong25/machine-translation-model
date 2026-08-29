# MediTranslate frontend

Responsive Next.js interface for browsing and translating English medical articles into Vietnamese.

## Run locally

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. Copy `.env.local.example` to `.env.local` and set
`NEXT_PUBLIC_API_URL` to the backend API prefix (default: `http://localhost:8000/api/v1`).
The browser client is typed from the Swagger endpoints and supports registration,
login, article search/listing, article details, save/unsave, logout, and one automatic
refresh-token rotation/retry for protected requests.

## Run with Docker

To run the frontend independently (with the backend already available at the URL in
`.env`), run from the `frontend` directory:

```bash
docker compose up --build
```

Open `http://localhost:3000`. The frontend image is a multi-stage production build and
calls the API at `http://localhost:8000/api/v1` by default. To use another public API URL,
set `NEXT_PUBLIC_API_URL` in `.env` before building the image. This public environment
variable is embedded into the browser bundle at build time.

## Routes

- `/` — Home and article discovery
- `/auth` — Login and registration
- `/profile` — User profile
- `/favorites` — Saved articles
- `/history` — Translation history
- `/translate/progress` — Translation processing
- `/translate/result` — Bilingual result and PDF export dialog
