# AI Dinosaur Companion

The map companion is a separate React widget mounted outside Leaflet's `MapContainer`. Its procedural mascot uses React Three Fiber and Three.js; the 3D chunk is loaded after the browser is idle. Chat history is kept in `sessionStorage` for the current browser tab session and is sent with each request to OpenAI to preserve conversational context; it is not stored in the application database.

The same mint dinosaur design is used across the map and chat. Its shared 3D model wears a Hà Thành inspired áo ngũ thân and nón lá. Signed-in users can set a companion name in chat; the name belongs to the account and defaults to `Dino`.

Apply `scripts/007_user_companion_name.sql` after `scripts/006_personal_memories.sql`. It adds only `User.Dino_name` (`VARCHAR(32) NOT NULL DEFAULT 'Dino'`). `GET /auth/me` includes `dino_name`; authenticated `PATCH /auth/me/companion-name` accepts `{ "dino_name": "..." }` and updates the active account only.

## Backend configuration

Set these variables in the backend environment (for example, the existing `.env` file) and restart FastAPI:

```env
OPENAI_API_KEY=your-server-side-api-key
OPENAI_MODEL=gpt-4o-mini
```

Keep the API key on the server; do not add it to a `VITE_*` variable or commit it. The model can be changed through `OPENAI_MODEL`. The default is a low-cost text-generation model; embeddings are not used because they create vectors for semantic retrieval rather than generate chat responses. Place context is retrieved directly from MySQL for each request.

## Chat endpoint

`POST /assistant/chat` accepts the new message, up to 12 prior user/assistant messages, an optional selected place ID, and `allow_personal_context` (default `false`). Signed-in users manage diary access under account **Cài đặt**. Without consent, the backend does not read or send personal journal data. If the user enables the setting, the backend verifies their session, loads up to 24 recent journal entries belonging to that account, and sends their place names, emotions, dates, and bounded text notes to OpenAI as preference signals. Journal photos are never sent. The choice is kept for the current browser tab session and can be turned off in settings. The assistant can include relevant map places from the journal and explain how a recommendation connects to recorded experiences. Place facts are grounded in database fields; missing facts should not be invented.

The endpoint returns `503` if the server key is not configured and reports provider/database failures rather than returning a fabricated response. See [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) when selecting a different model.
