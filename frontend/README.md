# Hanoi Cultural Map frontend

React and Vite frontend for browsing cultural places in Hanoi.

## Source structure

- `src/components/`: reusable header, search, place list, and map UI.
- `src/pages/`: page-level screens.
- `src/services/`: backend API requests.
- `src/assets/`: static images and icons.
- `src/App.jsx`: application entry component.
- `src/App.css` and `src/index.css`: application and global styles.

Run the backend on `http://127.0.0.1:8000`, then start the frontend:

```sh
npm run dev
```

The Vite development server proxies `/api` requests to the backend. Set
`VITE_API_BASE_URL` to override the API base URL when needed.

The simplified Hanoi boundary in `src/assets/hanoi-boundary.json` is derived
from [thanglequoc/vietnamese-provinces-database](https://github.com/thanglequoc/vietnamese-provinces-database),
distributed under the MIT license.
