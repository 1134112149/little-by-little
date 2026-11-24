1. Create a new **private** repository `little-by-little-workbench` under GitHub user `1134112149`; keep `WeKnora` untouched.
2. Upload this folder as repository root (or ask the connected assistant to upload after repo exists).
3. Check `frontend/`, `supabase/`, `worker/`, `demo/`, `tests/`, and `docs/`.
4. Run `npm test`, review source for secrets, and compare the Vercel frontend against the deployed production version.
5. Treat `demo/` as **synthetic only**, not real user data.
6. Confirm real JWT, four roles, RAG evidence, no business writes and dual-account isolation before production.
