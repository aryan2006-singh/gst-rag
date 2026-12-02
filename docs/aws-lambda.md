# Running gst-rag on AWS Lambda

> **Status: a design, not a live deployment.** The code here builds and the
> Terraform validates, but nothing has been applied to AWS and no image has been
> built from it yet. The live site runs on Vercel (see the Vercel backend PR);
> this is kept as the paid-cloud alternative for when the full models are wanted.

The full search pipeline (bge-small embeddings, BM25, RRF fusion, MiniLM
cross-encoder reranker) in one container image, on Lambda behind a function URL
in `ap-south-1` (Mumbai). Everything is Terraform in `infra/`; deploys come from
GitHub Actions through OIDC, so no AWS keys are stored in GitHub.

It searches the 40-document CBIC starter corpus. No accuracy score is claimed:
there is no hand-labelled gold set yet.

```
git push master ─▶ GitHub Actions ─▶ pytest ─▶ docker build (Dockerfile.lambda)
                        │                         │
                        └─ OIDC ─▶ IAM role ──────┴▶ ECR ─▶ lambda update-function-code
                                                              │
                         browser ─▶ function URL ─▶ Lambda (Web Adapter ─▶ uvicorn ─▶ FastAPI + React)
                                                              │
                                      CloudWatch logs ─▶ alarms ─▶ SNS email
Budget alert ─▶ same email
```

## What is where

| File | Purpose |
|---|---|
| `Dockerfile.lambda` | Lambda image. Models and index are baked in at build time. (`Dockerfile` is the light Render image.) |
| `infra/` | Terraform: budget, ECR, Lambda + URL, logs, alarms, GitHub OIDC role |
| `.github/workflows/ci.yml` | Tests, frontend build, `terraform validate` on every PR |
| `.github/workflows/deploy-lambda.yml` | Build, push, deploy on `master`. Skipped until `AWS_ROLE_ARN` is set |
| `scripts/measure_lambda.py` | Measures first-request and warm latency of the deployed URL |

## One-time setup (this creates real AWS resources)

1. Sign in: `aws login` (or `aws configure sso`), then `aws sts get-caller-identity` to check.
2. Create the infrastructure. The budget is created in the same apply.

   ```bash
   cd infra
   cp terraform.tfvars.example terraform.tfvars   # set alert_email
   terraform init
   terraform apply -target=aws_ecr_repository.app   # the image needs a repo first
   ```
3. Push a first image (Lambda cannot be created without one):

   ```bash
   REPO=$(terraform output -raw ecr_repository_url)
   aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin "${REPO%%/*}"
   docker build -f ../Dockerfile.lambda --provenance=false -t "$REPO:latest" ..
   docker push "$REPO:latest"
   terraform apply
   ```
4. Click the confirmation link AWS emails for the SNS subscription, and the budget emails need no confirmation.
5. In GitHub, **Settings > Secrets and variables > Actions > Variables**, add
   `AWS_ROLE_ARN` (`terraform output github_deploy_role_arn`) and optionally
   `LAMBDA_URL` (`terraform output function_url`, used by the smoke test).
   After that, every push to `master` deploys.

If the account already has a GitHub OIDC provider, set
`create_github_oidc_provider = false`.

## Costs and trade-offs

- Lambda bills per request and per GB-second; at demo traffic that should be
  close to nothing, but check current pricing. The budget defaults to $5/month.
- The first request after idle loads torch and both models, so it is slow.
  Provisioned concurrency would remove that but costs money all day.
- The function URL is public. `reserved_concurrency` caps worst-case spend;
  the app also rate-limits per client (60/min).

## Measuring

```bash
python scripts/measure_lambda.py "$(terraform -chdir=infra output -raw function_url)"
```

To force a cold start first, change an environment variable on the function.
Cold-start time, warm latency and real cost (Cost Explorer after a few days)
are the numbers to put in a portfolio write-up, and nothing else.

## Tearing it down

`terraform destroy` in `infra/` removes everything it created.

## Verified so far

The app code path was run locally with the real models and reranker on, and
the Terraform passes `fmt` and `validate`. The Lambda image itself has not been
built here (Docker Hub rate-limited the build), and nothing has been applied to
AWS, so the first CI build is its first real test.
