# BudgetBuddy

A small budget app, and the pipeline that takes it from a git push to production on AWS EKS.
Final project of the DevOps23 course at Bar-Ilan, by Guy Sher and Orel Melech.

![Architecture](docs/architecture.png)

## The app

| Part | What it is | Port |
|---|---|---|
| `backend/` | FastAPI API for income and expense transactions, stored in SQLite | 8000 |
| `frontend/` | Flask web page that shows the dashboard and calls the API | 5000 |

API routes: `GET /healthz`, `GET/POST /transactions`, `GET/PUT/DELETE /transactions/{id}`, `GET /summary`.
Web routes: `GET /` (dashboard), `GET /healthz`, `GET /version` (the commit and the pod that answered).

## Run it on your machine

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn backend.main:app --port 8000 &
flask --app frontend.app run --port 5000
```

Open http://localhost:5000

Tests:

```bash
pytest                 # unit tests
ruff check . && mypy   # lint and types
```

## The pipeline

Every change goes through a branch and a pull request. Nobody pushes to `main`.

| Workflow | When | What it does |
|---|---|---|
| `branch.yml` | push to any branch except main | lint and unit tests |
| `pr.yml` | pull request to main | lint, unit tests, build both images, integration tests on the built images, code scan (bandit, pip-audit), dependency review, Trivy on both images |
| `codeql.yml` | pull request and push to main | CodeQL for Python |
| `merge.yml` | push to main (after a merge) | push both images to Docker Hub, deploy to staging, smoke test, then deploy to production and smoke test |
| `deploy.yml` | called by merge.yml and rollback.yml | deploy one image tag to one environment, then smoke test it |
| `rollback.yml` | by hand (workflow_dispatch) | deploy an older commit SHA to staging or production |

`main` is protected: a pull request, one approval and the required checks, with no bypass.
The `yuval-pr-trainer` bot reviews every pull request.

Images: Docker Hub `guysh420/devops-project`, tags `api-<commit sha>` and `web-<commit sha>`.

## The infrastructure

`infra/` is Terraform for AWS us-east-1:

- a VPC with two public subnets and no NAT gateway
- an EKS cluster `devops-project` with two t3.medium worker nodes
- an IAM role `devops-project-pipeline` that GitHub Actions takes with OIDC, so no AWS keys are stored in GitHub. It trusts only the `staging` and `production` environments of this repository, and may change only the `web-staging` and `web` namespaces.
- a $20 monthly AWS budget alert

```bash
cd infra
terraform init
terraform apply
aws eks update-kubeconfig --name devops-project --region us-east-1
kubectl create namespace web-staging
kubectl create namespace web
```

Before `terraform destroy`, delete the namespaces so the load balancers are removed first:

```bash
kubectl delete namespace web-staging web
terraform destroy
```

## Environments

| GitHub environment | Namespace | Deploys |
|---|---|---|
| staging | `web-staging` | after every merge |
| production | `web` | only after the staging smoke test passes |

Only `web` has a load balancer. `api` is a ClusterIP service, reachable only inside the cluster.

## Roll back

Actions → Rollback → Run workflow → choose the environment and paste the full commit SHA of an older merge.
The workflow checks that both images exist on Docker Hub, then deploys them and runs the smoke test.
