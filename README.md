# PackOps Lab

Persian RTL learning simulator for PackTerm 1. This is the secure **local MVP**: seven chapters, practice and timed exams, server-side grading, per-browser progress, explanations and persistent SQLite history.

## Run
```sh
docker compose up --build -d
docker compose ps
```
Open http://127.0.0.1:8088. No cloud account, no secrets, no external browser resources. Stop with `docker compose down` (keeps progress). `docker compose down -v` deletes local progress.

## Architecture
NGINX (loopback only) → Python stdlib HTTP API → SQLite named volume. API is on an internal network. Frontend uses HTML, CSS and JavaScript with self-hosted Vazirmatn (OFL). The deliberately small dependency footprint is appropriate for local quizzes. PostgreSQL, Redis, RabbitMQ and a separate worker are potential later stages, not pretend dependencies.

## Security boundary
No user code execution, shell, Docker socket, privileged containers or external calls. Question answers are server-side; exam mode has a server deadline. Random HttpOnly SameSite=Strict cookie isolates browser histories, POST requests validate Origin, request sizes are capped, queries parameterized, containers have resource limits and a read-only root. Only NGINX publishes a port, on 127.0.0.1.

**Do not expose or proxy this development stack to the internet.** Local browser identity is not authentication. Before deployment, implement a verified PackOps login/entitlement handshake server-side, session rotation/revocation, purchase checks (including cancellation), TLS/Secure cookies, per-user quotas, audit and backups. Never trust a client-provided user ID or purchase flag. Any future running of arbitrary student code must be on separately isolated disposable workers, not the application host.

## Tests
```sh
python3 -m unittest discover -s tests -v
```

## Course material
Persian learning pages include 7 chapters + PackStore capstone, original repository lab code, a curated local ZIP, source slide references, conceptual interactive models, 29 exercises and acceptance criteria. The original course repository is read-only and unmodified. Simulations run bounded browser logic, never arbitrary student code.

## Visual learning experience
The home route is an original interactive SVG isometric course. Each concept is broken into small, navigable steps, with meaningful scene state, browser-side completion, lesson search and references to the original slides. /practice keeps the quiz and full lab materials. No network calls, animation libraries or arbitrary code execution in the visual engine. The third-party kubestronaut-learn course is an interaction reference only; its art and source code were not copied.
