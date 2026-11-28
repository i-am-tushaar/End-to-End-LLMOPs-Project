# End to End LLMOps Project

An end to end **Retrieval Augmented Generation (RAG) application** with evaluation, observability, testing, Docker packaging and CI/CD to AWS using GitHub Actions and Jenkins.

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/RAG-LangChain-1C3C3C)](https://www.langchain.com/)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/Cloud-AWS-orange)](https://aws.amazon.com/)
[![Jenkins](https://img.shields.io/badge/CI%2FCD-Jenkins-D24939)](https://www.jenkins.io/)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF)](https://github.com/features/actions)

> **Status note:** The Windows Jenkins to AWS EKS deployment was demonstrated successfully (build #12). The EKS cluster and its ECR repository were then **deleted** to avoid charges, so recreate them before repeating that deployment. The ECS workflow is a historical implementation, so check your AWS account before assuming its resources still exist.

## Table of Contents

- [End to End LLMOps Project](#end-to-end-llmops-project)
  - [Table of Contents](#table-of-contents)
  - [1. Overview](#1-overview)
  - [2. Architecture](#2-architecture)
    - [The application](#the-application)
    - [Delivery](#delivery)
  - [3. How the RAG App Works](#3-how-the-rag-app-works)
  - [4. Evaluation and Testing](#4-evaluation-and-testing)
  - [5. Observability](#5-observability)
  - [6. Technology Stack](#6-technology-stack)
  - [7. CI/CD and Jenkins Pipelines](#7-cicd-and-jenkins-pipelines)
  - [8. EKS Deployment Demonstration](#8-eks-deployment-demonstration)
  - [9. Project Structure](#9-project-structure)
  - [10. Run the Project](#10-run-the-project)
  - [11. Secrets and Security](#11-secrets-and-security)
  - [12. Cost and Cleanup](#12-cost-and-cleanup)
  - [13. Current Status and Known Issues](#13-current-status-and-known-issues)
  - [14. Future Improvements](#14-future-improvements)
  - [15. What This Project Demonstrates](#15-what-this-project-demonstrates)
  - [16. Documentation](#16-documentation)

---

## 1. Overview

Users upload documents, the content is extracted and indexed, and they ask questions answered from those documents. A normal LLM answers from its general training. A RAG app first **retrieves** the relevant parts of the user's documents and gives them to the LLM as context, so answers stay grounded.

A working RAG prototype is only one part of an operational LLM app. This project also answers these questions:

1. Is the retrieved context relevant, and is the answer supported by it?
2. Does the app stay in scope, avoid leaking private data and avoid harmful output?
3. How long does a request take and what does it cost?
4. Do tests run automatically on every change?
5. Can the app be packaged, deployed and cleaned up reliably, with credentials stored safely?

## 2. Architecture

### The application

```mermaid
flowchart TD
    U[User] --> API[FastAPI Application]
    API --> UP[Document Upload]
    UP --> EXT[Text Extraction]
    EXT --> CH[Cleaning and Chunking]
    CH --> EMB[Embedding Model]
    EMB --> VS[(FAISS Vector Store)]

    U --> Q[User Question]
    Q --> RET[Retriever]
    VS --> RET
    RET --> PROMPT[Prompt with Retrieved Context]
    PROMPT --> LLM[LLM Provider]
    LLM --> ANS[Grounded Answer]
    ANS --> U

    API -. traces .-> LS[LangSmith]
    EVAL[DeepEval] -. evaluates .-> API
    TEST[Pytest] -. tests .-> API
```

### Delivery

```mermaid
flowchart LR
    DEV[Developer pushes to GitHub] --> GA[GitHub Actions]
    DEV --> JW[Windows Jenkins]
    DEV --> JD[Docker Jenkins]

    GA --> ECR[Amazon ECR]
    JW --> ECR
    JD --> ECR

    ECR --> ECS[Amazon ECS on Fargate]
    ECR --> EKS[Amazon EKS]
    ECS --> APP[Running Application]
    EKS --> APP
```

These are **alternative** workflows. You do not need to run all of them.

## 3. How the RAG App Works

**Ingestion:**

1. The user uploads one or more documents.
2. The text is extracted, cleaned and split into chunks.
3. An embedding model turns each chunk into a vector.
4. The vectors are stored in a FAISS index.

**Question answering:**

1. The user asks a question, which is also embedded.
2. The retriever finds the most relevant chunks.
3. The chunks and the question are combined into a prompt.
4. The LLM writes the answer and the app returns it.

**Retrieval optimization.** Answer quality depends on retrieval quality, so the project tests several techniques:

| Technique | What it does |
|---|---|
| Semantic search | Finds chunks by embedding similarity |
| MMR | Balances relevance with variety, to avoid repeated results |
| Cross encoder reranking | Re scores candidates to improve their order |
| Embedding model comparison | Tests how different models change retrieval metrics |

A test with `BAAI/bge-base-en-v1.5` recorded **0.98 contextual recall** and **0.85 contextual precision**.

## 4. Evaluation and Testing

DeepEval measures quality with separate golden datasets for retrieval, faithfulness, correctness, PII leakage, scope adherence and toxicity. A latency evaluation measures time to first token (TTFT) and P95 and P99 latency.

| Component | Metric | Recorded result |
|---|---|---:|
| Retriever | Contextual Recall | 95% |
| Retriever | Contextual Precision | 93% |
| Generator | Faithfulness | 98% |
| Generator | Answer Relevancy | 98% |
| Full RAG pipeline | Contextual Relevancy | 90% |
| Full RAG pipeline | Faithfulness | 96% |
| Full RAG pipeline | Answer Relevancy | 94% |
| Application | Correctness | 95% |
| Application | Completeness | 76% |
| Application | Style | 84% |
| Safety | Scope Adherence | 0.96 |
| Safety | PII Leakage score | 0.96 |
| Safety | Toxicity | 100% passed |

These are recorded project results. Scores depend on the dataset, the judge model and the metric definition, so they are not universal guarantees.

**Automated tests:** The recorded run passed **166 tests with 0 failures**, and Jenkins build #12 also reported `166 passed in 2.73s`.

```bash
uv run pytest tests/ -v
```

## 5. Observability

LangSmith traces each RAG run, so you can see which steps ran, how retrieval behaved and where time or cost went. The dashboard `Customer_Doubt_Solver_RAG_Project` tracks P95 latency and average cost. Experimental alerts were set at average cost of $7 or more and latency of 7 seconds or more. Tune these before real production use.

## 6. Technology Stack

| Area | Technologies |
|---|---|
| App | Python, FastAPI, Uvicorn |
| RAG | LangChain, FAISS |
| LLMs | Groq and Google Gemini integrations (examples: `openai/gpt-oss-20b`, `gemini-2.0-flash`) |
| Embeddings | Hugging Face and Google Generative AI (example: `sentence-transformers/all-MiniLM-L6-v2`) |
| Quality | DeepEval, Pytest, LangSmith |
| Packaging | Docker, Docker Compose |
| CI/CD | GitHub Actions, Jenkins |
| AWS | ECR, ECS with Fargate, EKS, CloudFormation, `eksctl` |
| AWS identity | IAM roles, GitHub OIDC, IAM Roles Anywhere |
| Secrets and logs | Environment variables, Kubernetes Secrets, AWS Secrets Manager, CloudWatch |

The active LLM and model depend on your environment configuration and credentials.

## 7. CI/CD and Jenkins Pipelines

**CI** checks out the code, installs dependencies and runs tests. **CD** builds an image, publishes it to a registry and deploys it. Every pipeline below runs the same tests first.

| Pipeline | Jenkins runs on | What it does | Target |
|---|---|---|---|
| `jenkins/windows-ci/` | Windows | Runs tests | None |
| `jenkins/windows-cicd-ecr/` | Windows | Tests, builds the image, pushes it to ECR | Amazon ECR |
| `jenkins/windows-cicd-eks/` | Windows | Tests, builds, pushes, deploys and verifies | Amazon EKS |
| `jenkins/docker-cicd-ecs/` | Docker container | Runs Jenkins in Docker and delivers to ECS | Amazon ECS (Fargate) |
| GitHub Actions | GitHub runner | CI tests and the ECS deployment workflow | Amazon ECS (Fargate) |

The Windows pipelines build on each other: `windows-ci`, then `windows-cicd-ecr`, then `windows-cicd-eks`. Pushing an image to ECR does **not** run the app, because ECR only stores images.

**Windows EKS pipeline stages:** Checkout, Verify Tools, Run Tests, AWS Authentication, Docker Build, Image Validation, ECR Authentication, Push to ECR, Configure EKS, Verify Kubernetes Connection, Deploy to EKS, Verify Deployment.

**Key design points:**

1. **AWS login without stored keys.** Jenkins runs outside AWS, so it uses **IAM Roles Anywhere**: a client certificate and the AWS signing helper return temporary credentials for the role `JenkinsEKSDeploymentRole` (CLI profile `jenkins-eks`).
2. **The SYSTEM account.** The Jenkins service runs as `LocalSystem`, which has its own profile, PATH and permissions. AWS config, certificates and Docker config must be available to it, and commands must be tested as that account.
3. **Docker login to ECR.** The normal Windows credential helper failed under that account. The working pipeline creates a temporary Docker config for ECR, uses it for the push and deletes it afterward.
4. **Two permission layers.** AWS IAM access and Kubernetes access are separate, so the Jenkins role also needs an EKS access entry limited to the `llmops` namespace.
5. **Docker based Jenkins.** The Docker socket gives that container wide control of the host, so use it only on a trusted machine.

**GitHub Actions** CI runs checkout, Python and `uv` setup, dependency install and Pytest. The ECS deployment workflow logs in with **GitHub OIDC** (no long lived keys), builds and pushes the image, registers the ECS task definition, deploys the service and waits for it to stabilize. Keep GitHub Actions and Jenkins independent so one push does not trigger duplicate deployments.

Details and a pipeline chooser: [`jenkins/README.md`](jenkins/README.md)

## 8. EKS Deployment Demonstration

The Windows Jenkins to EKS pipeline ran successfully end to end.

| Setting | Value |
|---|---|
| Region | `eu-north-1` |
| Jenkins job | `LLMOps-Windows-EKS-CICD` |
| ECR repository | `end-to-end-llmops` |
| EKS cluster and nodegroup | `llmops-eks-cluster`, `llmops-worker-nodes` |
| Namespace | `llmops` |
| Resources | ConfigMap `llmops-config`, Secret `llmops-secrets`, Deployment `llmops-app`, Service `llmops-service` |
| Ports | Container `8080`, Service `80` (ClusterIP, internal only) |

**Result:**

```text
Build #12: SUCCESS    Tests: 166 passed in 2.73s    Image tag: build-12
Pod: Running, READY 1/1, RESTARTS 0    Rollout: successful
```

Because the Service is internal, the health check used a local port forward:

```cmd
kubectl port-forward service/llmops-service 8082:80 -n llmops
curl http://localhost:8082/health
```

The response was `{"status":"ok"}`. The pipeline deliberately does not apply the placeholder `k8s/secret.yaml`, so it can never overwrite the real Secret, which was created separately.

**Cleanup:** After the test, `eksctl delete cluster --name llmops-eks-cluster --region eu-north-1 --wait` removed the cluster and the ECR repository was deleted. Later checks in `eu-north-1` found no matching EC2 instances, EBS volumes, NAT Gateways, load balancers, Elastic IPs or CloudWatch log groups. These checks covered specific resources in one region, so they do not prove zero charges account wide.

## 9. Project Structure

```text
End-to-End-LLMOPs-Project/
├── .github/workflows/        ci.yml, deploy.yml
├── config/                   exception, logger, model, prompts, src, utils
├── data/
├── evaluation/               adapters, component, judges, datasets
├── infra/
│   ├── eks/cluster.yaml      EKS cluster config for eksctl
│   ├── ecs/                  ECS deployment files and guide
│   └── cloudformation.yml
├── jenkins/
│   ├── README.md             pipeline chooser
│   ├── windows-ci/
│   ├── windows-cicd-ecr/
│   ├── windows-cicd-eks/     Jenkinsfile and EKS guide
│   └── docker-cicd-ecs/      Dockerfile.jenkins, compose file, plugins.txt, Jenkinsfile
├── k8s/                      namespace, configmap, secret (template), deployment, service
├── multi_doc_chat/
├── notebook/
├── static/
├── templates/
├── tests/                    api, integration, regression, unit
├── .dockerignore
├── .env.example
├── Dockerfile
├── main.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

This is an overview, so check the repository for current file names. The Kubernetes Secret manifest is a template and must never hold real credentials.

## 10. Run the Project

**Prerequisites:** Git, Python 3.12, the `uv` package manager, provider API credentials, and optionally Docker Desktop.

**Run locally:**

```bash
git clone https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project.git
cd End-to-End-LLMOPs-Project
uv sync --locked
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

Before starting, create a `.env` file from `.env.example`. Use only the variables your configuration needs:

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=Customer_Doubt_Solver_RAG_Project
LLM_PROVIDER=google
```

Open `http://localhost:8080/docs`, and run the tests with `uv run pytest tests/ -v`.

**Run with Docker:**

```bash
docker build -t llmops-rag-app .
docker run -d --name llmops-rag-container -p 8080:8080 --env-file .env llmops-rag-app
```

Useful commands: `docker ps`, `docker logs llmops-rag-container`, `docker stop llmops-rag-container`. The app image and `Dockerfile.jenkins` serve different purposes: one packages the app, the other packages Jenkins. Never put API keys in the Dockerfile or image layers.

## 11. Secrets and Security

| Where | How secrets are handled |
|---|---|
| Local | A `.env` file, ignored by Git |
| GitHub Actions | GitHub OIDC with a restricted IAM role instead of long lived AWS keys |
| Windows Jenkins | IAM Roles Anywhere certificate, with the profile and certificate readable by the SYSTEM account |
| Kubernetes | Kubernetes Secrets. Values are only base64 encoded, not encrypted, so restrict access with RBAC |
| ECS | AWS Secrets Manager |

**Rules:**

1. Never commit `.env`, API keys, passwords, private keys or certificate private material.
2. Keep `.env.example` to variable names and placeholders only.
3. Use least privilege IAM and Kubernetes permissions.
4. Protect the Jenkins private key with Windows permissions, and keep the Root CA private key away from Jenkins.
5. Do not print credentials in logs, and do not bake secrets into images.
6. Restrict the EKS API to trusted networks.
7. Rotate any credential that may have been exposed.

## 12. Cost and Cleanup

Cloud resources cost money while they exist, even with no traffic: the EKS control plane, EC2 nodes and EBS volumes, NAT Gateways, load balancers, public IPv4 addresses, ECR storage, Fargate tasks, CloudWatch logs, Secrets Manager secrets and data transfer.

**Before deleting anything:**

1. Confirm the AWS account and region.
2. Check that nothing else depends on the resources.
3. Delete in dependency order, then verify they are gone.
4. Review Billing and Cost Explorer, including other regions.

Deleting an ECS service, EKS cluster or ECR repository cannot be undone, so keep your source code and deployment configuration first.

## 13. Current Status and Known Issues

| Area | Status |
|---|---|
| RAG app, evaluation, LangSmith, tests | Working. 166 tests passed |
| Windows Jenkins CI and ECR pipelines | Documented |
| Windows Jenkins to EKS | Demonstrated in build #12. Cluster and ECR repository then deleted |
| Docker based Jenkins for ECS | Own folder and documentation |
| ECS Fargate with GitHub Actions | Documented and recorded as deployed earlier. Resources may no longer exist |

**Known issue:** The earlier ECS record shows Groq returning `401 Invalid API Key` during chat. The EKS health check does **not** verify LLM answers. Before treating any deployment as fully working, check the configured secret, the task definition or Kubernetes Secret, and make a real LLM request.

## 14. Future Improvements

1. Fix and re verify the Groq authentication issue in the ECS deployment.
2. Add user authentication and HTTPS with a domain and TLS certificate.
3. Add persistent document storage so the FAISS index survives restarts.
4. Expand evaluation datasets and regression tests, and add load testing.
5. Add rollback strategies, central alerts and better cost monitoring.
6. Recreate cloud resources only when needed for another demonstration.

## 15. What This Project Demonstrates

| Area | Skills shown |
|---|---|
| RAG engineering | Multi document ingestion, chunking, embeddings, FAISS, MMR, reranking, embedding experiments |
| Evaluation | Golden datasets, DeepEval metrics for retrieval, answers and safety, regression tests |
| LLMOps | LangSmith tracing, latency and cost monitoring, TTFT and percentile latency |
| DevOps | Docker, GitHub Actions, four Jenkins pipelines, Jenkins in Docker |
| AWS | ECR, ECS Fargate, EKS and Kubernetes, GitHub OIDC, IAM Roles Anywhere |
| Operations | Secret handling, deployment verification, troubleshooting and safe cleanup |

**Short interview explanation:**

> I built an end to end LLMOps project around a multi document RAG app. Documents are parsed, chunked, embedded and stored in FAISS, and a retriever supplies context to an LLM through LangChain. I improved retrieval with MMR, reranking and embedding experiments, and measured quality and safety with DeepEval, Pytest and LangSmith.
>
> I containerized the app with Docker and built CI/CD with GitHub Actions and four Jenkins pipelines. A Windows Jenkins to EKS deployment succeeded in build #12: 166 tests passed, the rollout completed and the health endpoint returned ok. Jenkins used IAM Roles Anywhere for temporary AWS credentials. I then deleted the cluster and ECR repository to avoid charges.

## 16. Documentation

| Documentation | What it covers |
|---|---|
| [`jenkins/README.md`](jenkins/README.md) | Overview and comparison of all Jenkins pipelines |
| [`jenkins/windows-ci/`](jenkins/windows-ci/) | Native Windows Jenkins CI |
| [`jenkins/windows-cicd-ecr/`](jenkins/windows-cicd-ecr/) | Windows Jenkins image build and ECR publishing |
| [`jenkins/windows-cicd-eks/JENKINS_WINDOWS_EKS_CICD_GUIDE.md`](jenkins/windows-cicd-eks/JENKINS_WINDOWS_EKS_CICD_GUIDE.md) | Full Jenkins to EKS implementation, verification, troubleshooting and cleanup |
| [`jenkins/docker-cicd-ecs/`](jenkins/docker-cicd-ecs/) | Docker based Jenkins for ECS Fargate |
| [`infra/`](infra/) | AWS infrastructure configuration |
| [`k8s/`](k8s/) | Kubernetes manifests used by the EKS deployment |

**Repository:** https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project

*This README describes implemented work and recorded demonstrations. Cloud resources can change after cleanup, so check the repository files, your AWS account, region and billing before running a deployment.*