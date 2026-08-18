# MediTranslate frontend

Responsive Next.js interface for browsing and translating English medical articles into Vietnamese.

## Run locally

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. The frontend uses interactive sample data while the feature APIs are being added to the FastAPI backend. Set the future API base URL through `NEXT_PUBLIC_API_URL` when those endpoints are available.

## Routes

- `/` — Home and article discovery
- `/auth` — Login and registration
- `/profile` — User profile
- `/favorites` — Saved articles
- `/history` — Translation history
- `/translate/progress` — Translation processing
- `/translate/result` — Bilingual result and PDF export dialog
