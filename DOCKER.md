# GearProof local stack

PostgreSQL 18, Django/Gunicorn, React/Vite build, and Nginx use the same deployment
shape as `mak_portal`. GearProof does not include MAK data, ERP services, or public
access to uploaded evidence files.

1. Copy `.env.example` to `.env`. Set `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY`, and
   `DEMO_PASSWORD` to your own values. Set `ADMIN_USERNAME` and `ADMIN_PASSWORD`
   to create a local Django administrator with the seed command.
   For access from another device, add the server IP to `DJANGO_ALLOWED_HOSTS` and
   its full portal URL (including port) to `DJANGO_CSRF_TRUSTED_ORIGINS`.
2. Run `docker compose up --build -d`.
3. For sample data, run `docker compose exec backend python manage.py seed_demo` once.
4. Open `http://localhost:8081`. API documentation: `/api/docs/`.

For local development without building images, use
`docker compose -f compose.dev.yaml up -d --no-build`. The Python and Node
dependencies install into persistent Docker volumes when the services start.
The same `seed_demo` command works after the backend is ready.
The development proxy also serves Django admin at `/admin/`.

Demo usernames are `mine_demo` and `supplier_demo`; both use the password set in
`DEMO_PASSWORD`. The seed command does not delete or replace existing data. Its
sample text attachments are labelled as demo records, not field photographs.
The demo records are preserved from the earlier portal flow. New part requests,
supplier offers, and PDF instructions can be created from the new menus.

To create actual organizations and user accounts, use `/admin/`. Create an
`Organization`, Django `User`, and a `Membership` connecting them.

To stop the stack without deleting data, run `docker compose down`.

## Blockchain баримт

`.env` дотор `CHAIN_ID=11155111`, Sepolia `CHAIN_RPC_URL`, test ETH-тэй relayer-ийн `CHAIN_RELAYER_PRIVATE_KEY`-г тохируулна. `contracts/ProofRegistry.sol` гэрээг Sepolia-д deploy хийгээд хаягийг `CHAIN_CONTRACT_ADDRESS`-д оруулна. Private key-г Git-д оруулахгүй. Дараа нь `docker compose exec backend python manage.py anchor_proofs` (development үед `.venv/bin/python manage.py anchor_proofs`) ажиллуулна. Энэ нь холболт, эвдрэл, шийдвэрийн SHA-256 hash-ийг гэрээнд бичнэ. UI нь transaction receipt, гэрээний хаяг, гэрээнд хадгалсан hash-ийг RPC-ээс шалгаж байж баталгаажсан гэж харуулна. RPC, wallet, гэрээ байхгүй үед бүртгэл зөвхөн системд хадгалагдаж `Сүлжээнд бичигдээгүй` төлөвтэй байна.
