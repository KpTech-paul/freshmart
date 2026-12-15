# FreshMart Supermarket Management System

A Docker-first supermarket management application for three Kigali branches. It includes a web POS interface, a FastAPI REST API, PostgreSQL, automated tests, SAST, GitHub Actions, Jenkins CI/CD, Kubernetes manifests, and a Helm chart.

## Technology
- Front end: HTML, CSS, vanilla JavaScript served by Nginx
- REST API: Python 3.12, FastAPI, SQLAlchemy
- Database: PostgreSQL 16
- Tests: pytest (unit + integration)
- SAST: Bandit; dependency audit: pip-audit
- CI/CD: declarative Jenkins Pipeline and GitHub Actions
- Local Kubernetes: Minikube; packaging: Helm

## Credentials and configuration
The Compose defaults use the credentials supplied for this exercise:
- `POSTGRES_USER=freshmart_user`
- `POSTGRES_PASSWORD=FreshMart123`
- `POSTGRES_DB=freshmart`

These are development/lab credentials only. Change them before any shared or production deployment. Copy `.env.example` to `.env` if you want to override defaults.

## Run with Docker Compose (Windows PowerShell)
From the project root:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

Open http://localhost:8080. API docs: http://localhost:8000/docs.
To stop: `docker compose down`.
To stop and remove the local database volume: `docker compose down -v` (this deletes database data).

The API creates its tables and inserts sample products/branches at startup. Sample data is for demonstration only.

## Test locally in containers
```powershell
# Unit tests
docker compose run --rm api python -m pytest tests/unit -v

# Integration tests against the Compose PostgreSQL service
docker compose up -d db
docker compose run --rm -e TEST_DATABASE_URL="postgresql+psycopg://freshmart_user:FreshMart123@db:5432/freshmart_test" api python -m pytest tests/integration -v
```
The integration fixture creates and drops its tables in the configured test database. It also seeds isolated sample rows for the tests. Create the separate database once:
```powershell
docker compose exec db psql -U freshmart_user -d freshmart -c "CREATE DATABASE freshmart_test;"
```
If it already exists, PostgreSQL reports that; you can continue.

## Jenkins on Windows
Create a Pipeline job and configure **Pipeline script from SCM**:
- SCM: Git
- Repository: your repository URL
- Branch: `*/main`
- Script path: `Jenkinsfile`

The Jenkins Windows service account must be able to run `git`, `docker`, and `docker compose`. Restart the Jenkins service after changing the system PATH. The provided Jenkinsfile uses Windows `bat` steps and creates test reports in the workspace.

The Jenkins pipeline builds, starts PostgreSQL, runs unit and integration tests, runs Bandit and pip-audit, builds the web/API images, and deploys the Compose stack. The deployment stage targets the Docker host available to that Jenkins agent; for a real branch-server deployment, configure a secured remote Docker context or deployment agent rather than exposing an unauthenticated Docker daemon.

## GitHub Actions
The workflow `.github/workflows/ci.yml` runs tests and security scans on pushes and pull requests. A version tag (`v*`) builds and publishes the API and web images to GitHub Container Registry (GHCR). Configure repository Actions permissions to allow package writes if publishing tagged releases.

## Minikube
The Kubernetes manifests are in `k8s/`. For a local cluster:
```powershell
minikube start
minikube addons enable ingress
minikube image build -t freshmart-api:local ./backend
minikube image build -t freshmart-web:local ./frontend
kubectl apply -f k8s/
kubectl get pods,svc
```
For local testing, add `127.0.0.1 freshmart.local` to the Windows hosts file and use `minikube tunnel` in an Administrator terminal if using the LoadBalancer service, or port-forward:
```powershell
kubectl port-forward svc/freshmart-web 8080:80
```
Then open http://localhost:8080. The frontend uses `/api` and Nginx proxies it to the API service in Compose; in Kubernetes, the supplied Nginx config proxies to `freshmart-api`.

## Helm
```powershell
helm upgrade --install freshmart ./helm/freshmart
kubectl get pods
```
For local images, set `imagePullPolicy: IfNotPresent` (already configured) and build the images into Minikube as shown above. Override secrets with a private values file:
```powershell
helm upgrade --install freshmart ./helm/freshmart -f my-private-values.yaml
```

## Main API endpoints
- `GET /health`
- `GET /api/branches`
- `GET /api/products`
- `POST /api/products`
- `POST /api/sales`
- `GET /api/sales/daily`
- `GET /api/inventory`
- `POST /api/suppliers/orders`
- `GET /api/loyalty/{phone}`

All monetary amounts are demo RWF values. This starter system is intended for coursework and is not a production-ready financial/POS platform. Production use needs authentication/authorization, payment-provider integration, audit trails, migrations, backups, secrets management, and security review.
