# PackOps Lenz

Persian RTL learning simulator for PackTerm 1. This is an anonymous **learning preview**: seven chapters, practice and timed exams, server-side grading, per-browser progress, explanations and persistent SQLite history.

## Run
```sh
docker compose up --build -d
docker compose ps
```
Open http://127.0.0.1:8088. No cloud account, no secrets, no external browser resources. Stop with `docker compose down` (keeps progress). `docker compose down -v` deletes local progress.

## Public preview on a server

The default remains local-only. To serve the anonymous preview directly on a server IP for a short test:
```sh
LENZ_BIND_ADDRESS=0.0.0.0 LENZ_PUBLIC_ORIGIN=http://YOUR_SERVER_IP:8088 docker compose up --build -d
```
Replace the placeholder with your actual IP. This is HTTP, not encrypted. For internet use, put a TLS reverse proxy in front, keep the Compose gateway on loopback, and configure the public HTTPS origin:
```sh
LENZ_PUBLIC_ORIGIN=https://lenz.example.com docker compose up --build -d
```
Configure your existing HTTPS reverse proxy to forward requests to http://127.0.0.1:8088 and preserve the original Host. Only port 443 should be public for this arrangement. If the domain and port differ, set the exact public origin; for alternate local host ports set LENZ_PORT. Unknown hosts and cross-origin API writes are rejected. No wildcard origins or trust in arbitrary forwarded headers. The Compose project name remains stable to preserve existing data.

## Architecture
NGINX (configurable host binding) → Python stdlib HTTP API → SQLite named volume. API is on an internal network. Frontend uses HTML, CSS and JavaScript with self-hosted Vazirmatn (OFL). The deliberately small dependency footprint is appropriate for local quizzes. PostgreSQL, Redis, RabbitMQ and a separate worker are potential later stages, not pretend dependencies.

## Security boundary
No user code execution, shell, Docker socket, privileged containers or external calls. Question answers are server-side; exam mode has a server deadline. Random HttpOnly SameSite=Strict cookie isolates browser histories, POST requests validate Origin, request sizes are capped, queries parameterized, containers have resource limits and a read-only root. Only NGINX publishes a port. The default binding is loopback; the API stays isolated. Public origins are explicitly allowlisted, HTTPS cookies are Secure, static files are cached with ETags and gzip, and anonymous quiz attempts are retained for 30 days with a global capacity limit.

This preview intentionally exposes the learning material to visitors. Browser identity is anonymous, not authentication. Do not collect personal data in this preview. Before restricting access to buyers, implement verified PackOps login/entitlement checks server-side, session rotation/revocation, purchase checks (including cancellation), per-user quotas, audit and backups. Never trust a client-provided user ID or purchase flag. Any future running of arbitrary student code must be on separately isolated disposable workers, not the application host.

## Tests
```sh
python3 -m unittest discover -s tests -v
```

## Course material
Persian learning pages include 7 chapters + PackStore capstone, original repository lab code, a curated local ZIP, source slide references, conceptual interactive models, 29 exercises and acceptance criteria. The original course repository is read-only and unmodified. Simulations run bounded browser logic, never arbitrary student code.

## Visual learning experience
The home route is an original interactive SVG isometric course. Each concept is broken into small, navigable steps, with meaningful scene state, browser-side completion, lesson search and references to the original slides. /practice keeps the quiz and full lab materials. No network calls, animation libraries or arbitrary code execution in the visual engine. The third-party kubestronaut-learn course is an interaction reference only; its art and source code were not copied.

### Animated learning labs

The visual scene uses bounded sequential data packets, active and inactive connections, replay/pause and reduced-motion support. The Identity (session) and Scaling (replicas) lessons have an interactive round-robin session lab: compare local, sticky and shared session state simultaneously on three independent topology panels. Send identical requests, observe per-strategy results and recent request history, stop/restart API-1, and disconnect/reconnect Redis to explore the shared dependency. A prediction prompt, dynamic explanation, and trade-off notes turn the lab into a controlled classroom experiment. Counters and logs are illustrative browser-only simulation, not live infrastructure.

Selected programming, HTTP, cache, queue and routing steps also include executable, pre-authored JavaScript examples. Run or single-step the example; edit the bounded numeric input; inspect active lines, variables and console output. No eval, arbitrary code execution, sandbox escape, external service or installation is required. The compilation and infrastructure slides remain conceptual, not real compilers or services. Inspiration: https://systemdesigntutorial.com/m13-statelessness (interaction concept only; independently implemented).
