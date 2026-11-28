# End-to-End LLMOps Project

An end-to-end **Retrieval-Augmented Generation (RAG) application** with document ingestion, retrieval optimization, LLM evaluation, observability, automated testing, Docker packaging, and multiple CI/CD deployment workflows using GitHub Actions and Jenkins.

The project demonstrates the complete lifecycle of an LLM application: from processing documents and generating grounded answers to evaluating quality, monitoring runtime behavior, packaging the application, and deploying it to cloud infrastructure.

> **Deployment status note:** The Windows Jenkins-to-AWS-EKS deployment was successfully demonstrated and tested. The EKS cluster and its ECR repository were then deleted to avoid ongoing infrastructure and image-storage charges. The repository contains the deployment configuration and documentation, but those AWS resources must be recreated before repeating that deployment. Other AWS workflows described below are historical implementations; check the relevant AWS account and region before assuming that their resources are currently running.

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/RAG-LangChain-1C3C3C)](https://www.langchain.com/)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED)](https://www.docker.com/)
[![AWS](https://img.shields.io/badge/Cloud-AWS-orange)](https://aws.amazon.com/)
[![Jenkins](https://img.shields.io/badge/CI%2FCD-Jenkins-D24939)](https://www.jenkins.io/)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF)](https://github.com/features/actions)

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Why This Project](#2-why-this-project)
- [3. End-to-End Architecture](#3-end-to-end-architecture)
- [4. Main Application Workflow](#4-main-application-workflow)
- [5. Retrieval Optimization](#5-retrieval-optimization)
- [6. Evaluation and Testing](#6-evaluation-and-testing)
- [7. Observability and Monitoring](#7-observability-and-monitoring)
- [8. Technology Stack](#8-technology-stack)
- [9. CI/CD Overview](#9-cicd-overview)
- [10. Jenkins Pipelines](#10-jenkins-pipelines)
- [11. GitHub Actions CI/CD](#11-github-actions-cicd)
- [12. Docker and Containerization](#12-docker-and-containerization)
- [13. AWS Deployment Workflows](#13-aws-deployment-workflows)
- [14. AWS EKS Deployment: Successful Demonstration](#14-aws-eks-deployment-successful-demonstration)
- [15. Project Structure](#15-project-structure)
- [16. Run Locally](#16-run-locally)
- [17. Run with Docker](#17-run-with-docker)
- [18. Configuration and Secrets](#18-configuration-and-secrets)
- [19. Security Practices](#19-security-practices)
- [20. AWS Cost Management and Cleanup](#20-aws-cost-management-and-cleanup)
- [21. Current Status](#21-current-status)
- [22. Troubleshooting Notes](#22-troubleshooting-notes)
- [23. Future Improvements](#23-future-improvements)
- [24. What This Project Demonstrates](#24-what-this-project-demonstrates)
- [25. Interview Explanation](#25-interview-explanation)
- [26. Detailed Documentation](#26-detailed-documentation)

---

## 1. Project Overview

This project is a multi-document RAG application. Users can upload documents, have their content extracted and indexed, and ask questions based on the uploaded material.

A traditional LLM may answer from its general training knowledge. A RAG application first retrieves relevant information from a selected knowledge source and then supplies that information to the LLM as context. This helps the application produce answers grounded in the user's documents.

The project goes beyond building a RAG chain. It brings together the engineering practices needed to develop, test, evaluate, observe, package, and deploy an LLM-powered application.

### What is included?

- Multi-document ingestion and processing.
- Text extraction, cleaning, chunking, and embedding generation.
- Vector search using FAISS.
- Retrieval improvements such as MMR and cross-encoder reranking.
- LLM-based answer generation using LangChain and provider integrations.
- RAG and application evaluation using DeepEval.
- Automated tests using Pytest.
- Tracing and monitoring using LangSmith.
- FastAPI application and API documentation.
- Docker image creation and container execution.
- GitHub Actions CI/CD.
- Four Jenkins workflow approaches: Windows CI, Windows-to-ECR CI/CD, Windows-to-EKS CI/CD, and Docker-based Jenkins-to-ECS CI/CD.
- AWS deployment configurations for ECR, ECS/Fargate, and EKS.
- AWS authentication and permissions, including GitHub OIDC and IAM Roles Anywhere in their respective workflows.
- Secret handling, deployment verification, troubleshooting, and cloud-resource cleanup.

## 2. Why This Project

A working RAG prototype is only one part of an operational LLM application.

A complete application also needs answers to questions such as:

- Are the retrieved chunks relevant to the user's question?
- Is the generated answer supported by the retrieved context?
- Does the application answer correctly and stay within its intended scope?
- Does it expose private information or generate harmful content?
- How long does a request take, and how much does it cost?
- Can tests run automatically when code changes?
- Can the application be packaged consistently?
- Can a new version be deployed reliably?
- Are credentials stored safely?
- Can cloud infrastructure be removed when it is no longer needed?

This project brings these concerns into one practical LLMOps workflow.

## 3. End-to-End Architecture

### 3.1 Application and RAG architecture

```mermaid
flowchart TD
    U[User] --> API[FastAPI Application]
    API --> UP[Document Upload]
    UP --> EXT[Document Parsing and Text Extraction]
    EXT --> CH[Text Cleaning and Chunking]
    CH --> EMB[Embedding Model]
    EMB --> VS[(FAISS Vector Store)]

    U --> Q[User Question]
    Q --> RET[Retriever]
    VS --> RET
    RET --> CTX[Relevant Document Chunks]
    CTX --> PROMPT[Prompt Construction]
    Q --> PROMPT
    PROMPT --> LLM[LLM Provider]
    LLM --> ANS[Grounded Answer]
    ANS --> U

    API -. traces .-> LS[LangSmith]
    EVAL[DeepEval] -. evaluates .-> API
    TEST[Pytest] -. tests .-> API
```

### 3.2 Engineering and delivery architecture

```mermaid
flowchart TD
    DEV[Developer] --> GIT[Git and GitHub]
    GIT --> GA[GitHub Actions]
    GIT --> JW[Native Windows Jenkins]
    GIT --> JD[Docker-based Jenkins]

    GA --> TEST1[Install and Run Tests]
    JW --> TEST2[Install and Run Tests]
    JD --> TEST3[Install and Run Tests]

    TEST1 --> BUILD1[Build Docker Image]
    TEST2 --> BUILD2[Build Docker Image]
    TEST3 --> BUILD3[Build Docker Image]

    BUILD1 --> ECR1[Amazon ECR]
    BUILD2 --> ECR2[Amazon ECR]
    BUILD3 --> ECR3[Amazon ECR]

    ECR1 --> ECS[Amazon ECS]
    ECR2 --> EKS[Amazon EKS]
    ECR3 --> FARGATE[AWS Fargate]

    ECS --> APP[Running Application]
    EKS --> APP
    FARGATE --> APP
```

The diagram shows the deployment options implemented or documented in the repository. They are alternative workflows, not a requirement to run every deployment target at the same time.

### 3.3 Main engineering lifecycle

1. A developer changes application code.
2. The code is committed and pushed to GitHub.
3. A selected CI workflow checks out the code and installs dependencies.
4. Automated tests validate the application.
5. A deployment workflow builds a Docker image.
6. The image is tagged and pushed to a container registry such as Amazon ECR.
7. The selected deployment platform runs the image.
8. Health checks and deployment status are verified.
9. Logs, traces, evaluation results, and operational metrics help identify issues.

## 4. Main Application Workflow

### 4.1 Document ingestion

1. A user uploads one or more supported documents through the application.
2. The ingestion component identifies the document type and extracts its text.
3. The extracted text is cleaned and prepared for processing.
4. The text is split into smaller chunks.
5. An embedding model converts each chunk into a vector representation.
6. The vectors and associated document information are stored in a FAISS index.

### 4.2 Question answering

1. The user submits a question.
2. The application converts the question into an embedding.
3. The retriever searches the vector index for relevant chunks.
4. Retrieval configuration determines how candidate chunks are selected.
5. The selected context is combined with the question and prompt instructions.
6. The configured LLM generates a response.
7. The application returns the answer to the user.

### 4.3 Why chunking and retrieval matter

A document may contain many pages, while only a few sections are relevant to a particular question. Chunking makes the document searchable in smaller pieces. Retrieval selects the pieces that are most useful for the question, so the LLM does not need to receive the entire document every time.

## 5. Retrieval Optimization

Retrieval quality directly affects answer quality. If the retriever returns irrelevant or incomplete context, the LLM may produce an incomplete or unsupported answer.

The project includes experiments with:

- **Semantic search:** Finds chunks based on embedding similarity.
- **MMR (Maximal Marginal Relevance):** Balances relevance with diversity to reduce highly repetitive results.
- **Candidate retrieval:** Retrieves a larger set of candidates before selecting the final context.
- **Cross-encoder reranking:** Re-scores query-document pairs to improve the ordering of retrieved chunks.
- **Embedding model comparison:** Tests different embedding models to understand their effect on retrieval metrics.

### Recorded retrieval experiment

A retrieval optimization experiment using `BAAI/bge-base-en-v1.5` recorded:

| Metric | Recorded score |
|---|---:|
| Contextual Recall | 0.98 |
| Contextual Precision | 0.85 |

These values are experiment results, not a guarantee that the same scores will be achieved on every dataset.

## 6. Evaluation and Testing

Evaluation is used to measure whether the RAG system retrieves useful context and generates suitable answers. Testing is used to check whether application components behave as expected.

### 6.1 DeepEval metrics used

| Metric | What it evaluates |
|---|---|
| Contextual Recall | Whether the retrieved context contains the information needed for the expected answer |
| Contextual Precision | How relevant the retrieved context is |
| Contextual Relevancy | How relevant the retrieved context is to the question |
| Faithfulness | Whether the answer is supported by the supplied context |
| Answer Relevancy | Whether the answer addresses the user's question |
| GEval | Custom evaluation criteria defined for the application |
| PII Leakage | Whether sensitive personal information is exposed |
| Toxicity | Whether generated content contains toxic or harmful language |
| Scope Adherence | Whether the response stays within the intended application scope |
| Correctness | Whether the application response is correct |
| Completeness | Whether the response covers the required information |
| Style | Whether the response follows the expected style |

### 6.2 Recorded evaluation results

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
| Safety evaluation | Scope Adherence | 0.96 |
| Safety evaluation | PII Leakage score | 0.96 |
| Safety evaluation | Toxicity evaluation | 100% passed |

Metric scores depend on the evaluation dataset, judge model, metric implementation, and scoring interpretation. They should be treated as recorded project results rather than universal performance guarantees.

### 6.3 Evaluation datasets and organization

The evaluation work includes separate golden datasets for areas such as:

- Retriever quality.
- Faithfulness.
- Correctness.
- PII leakage.
- Scope adherence.
- Toxicity.

The evaluation module includes adapters and components to run evaluation against the application. It also includes latency evaluation to measure time to first token (TTFT) and latency percentiles such as P95 and P99.

### 6.4 Automated tests

A recorded test run completed with:

```text
166 passed
0 failed
```

The Jenkins EKS deployment build #12 also reported:

```text
166 passed in 2.73s
```

Run the test suite from the project environment:

```bash
uv run pytest tests/ -v
```

The exact test count can change as tests are added or modified.

## 7. Observability and Monitoring

LangSmith is used to trace and inspect RAG execution. Traces help investigate which steps ran, how retrieval behaved, and where time or cost was spent.

Recorded LangSmith dashboard:

```text
Customer_Doubt_Solver_RAG_Project
```

The dashboard was configured to inspect:

- P95 latency.
- Average cost.

Experimental alert thresholds were configured for:

| Signal | Recorded threshold |
|---|---:|
| Average cost | Greater than or equal to $7 |
| Latency | Greater than or equal to 7 seconds |

These were project testing thresholds. Review and tune them for the actual traffic pattern and operating budget before production use.

## 8. Technology Stack

| Area | Technologies used or configured |
|---|---|
| Programming language | Python |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| RAG framework | LangChain |
| LLM providers | Groq and Google Gemini integrations |
| Recorded model examples | `openai/gpt-oss-20b`, `gemini-2.0-flash` |
| Embeddings | Hugging Face and Google Generative AI embeddings |
| Recorded embedding examples | `sentence-transformers/all-MiniLM-L6-v2`, `BAAI/bge-base-en-v1.5` |
| Vector store | FAISS |
| Retrieval | Semantic search, MMR, candidate retrieval, cross-encoder reranking |
| Evaluation | DeepEval |
| Testing | Pytest |
| Observability | LangSmith |
| API | FastAPI and Uvicorn |
| Containerization | Docker |
| Local orchestration | Docker Compose |
| CI/CD | GitHub Actions and Jenkins |
| Source control | Git and GitHub |
| Container registry | Amazon ECR |
| AWS orchestration | Amazon ECS and Amazon EKS |
| Container compute | AWS Fargate and EKS worker nodes |
| Infrastructure as Code | AWS CloudFormation and eksctl cluster configuration |
| AWS identity | IAM roles, GitHub OIDC, IAM Roles Anywhere |
| Secrets | Environment variables, Kubernetes Secrets, AWS Secrets Manager configuration |
| Logging | Amazon CloudWatch configuration |

The project contains provider integrations and configuration examples. The active provider and model depend on the selected environment configuration and available credentials.

## 9. CI/CD Overview

CI/CD automates the process of checking code changes and delivering application versions.

- **Continuous Integration (CI):** Checks out the source, installs dependencies, and runs automated tests.
- **Continuous Delivery/Deployment (CD):** Builds an application image, publishes it to a registry, and deploys it to the selected platform.

This repository contains multiple CI/CD options for learning and comparing different approaches.

### Pipeline selection

| Pipeline | Jenkins runs where? | Main purpose | Deployment target |
|---|---|---|---|
| Windows CI | Directly on Windows | Run automated tests | No cloud deployment |
| Windows ECR CI/CD | Directly on Windows | Test, build image, push to registry | Amazon ECR |
| Windows EKS CI/CD | Directly on Windows | Test, build, push, deploy and verify | Amazon EKS |
| Docker Jenkins ECS CI/CD | Inside Docker | Run Jenkins in a container and deploy the application | Amazon ECS with Fargate |
| GitHub Actions | GitHub-hosted runner | Automated CI and configured deployment workflow | AWS deployment workflow |

These pipelines demonstrate different approaches. You do not need to run all of them for every code change.

## 10. Jenkins Pipelines

Jenkins is used to automate project workflows. The repository has four Jenkins approaches under `jenkins/`.

### 10.1 Windows CI: `jenkins/windows-ci/`

**Purpose:** Run automated tests using Jenkins installed directly on Windows.

Typical flow:

1. Jenkins checks out the GitHub repository.
2. It verifies the required tools.
3. It prepares the Python environment and installs dependencies.
4. It runs the Pytest suite.
5. It reports the build result.

This workflow focuses on CI. It does not need to build or deploy the application to AWS.

### 10.2 Windows ECR CI/CD: `jenkins/windows-cicd-ecr/`

**Purpose:** Use native Windows Jenkins to test the project, build a Docker image, authenticate to Amazon ECR, and push the image to the repository.

Typical flow:

1. Checkout source from GitHub.
2. Verify the required Windows tools.
3. Install dependencies and run tests.
4. Authenticate to AWS using the configured AWS identity.
5. Build and validate the Docker image.
6. Authenticate Docker to Amazon ECR.
7. Tag and push the image to ECR.
8. Clean up temporary authentication material.

This pipeline demonstrates publishing an image to a registry. Pushing an image to ECR does not by itself deploy or run the application.

### 10.3 Windows EKS CI/CD: `jenkins/windows-cicd-eks/`

**Purpose:** Use Jenkins installed natively on Windows to test, build, publish, deploy, and verify the application on Amazon EKS.

The pipeline includes these stages:

| Stage | What it does |
|---|---|
| Checkout | Gets the source code from GitHub |
| Verify Tools | Checks required tools and environment |
| Run Tests | Runs the automated Python test suite |
| AWS Authentication | Verifies AWS identity |
| Docker Build | Builds the application image |
| Image Validation | Checks the built image |
| ECR Authentication | Prepares Docker authentication for ECR |
| Push Image to ECR | Publishes the build-tagged image |
| Configure EKS | Updates kubeconfig for the target cluster |
| Verify Kubernetes Connection | Checks access to the cluster |
| Deploy to EKS | Applies Kubernetes resources and updates the image |
| Verify Deployment | Checks rollout and Pod status |

#### AWS authentication from Windows Jenkins

The Jenkins service runs under the Windows `LocalSystem` account. That account has a separate Windows profile from the interactive user.

The implementation used **IAM Roles Anywhere** with a client certificate and the AWS signing helper to obtain temporary AWS credentials. The configured AWS CLI profile was `jenkins-eks`, and the assumed IAM role was `JenkinsEKSDeploymentRole`.

This avoids putting long-lived AWS access keys in the Jenkinsfile. The Jenkins service account must have access to the AWS profile, signing helper, certificate files, and required configuration.

#### Windows Docker-to-ECR authentication

The standard Docker login path encountered a Windows credential-helper error under the Jenkins service account. The successful pipeline used a temporary Docker configuration containing ECR authentication, invoked Docker with that configuration, and removed the temporary files after the job.

#### Kubernetes resources

The deployment used these Kubernetes resources:

| Resource | Name | Purpose |
|---|---|---|
| Namespace | `llmops` | Isolates application resources |
| ConfigMap | `llmops-config` | Non-sensitive configuration |
| Secret | `llmops-secrets` | Runtime API credentials |
| Deployment | `llmops-app` | Manages application Pods |
| Service | `llmops-service` | Exposes the application inside the cluster |

The application container listened on port `8080`. The Kubernetes Service used port `80` and forwarded traffic to target port `8080`. It was a `ClusterIP` Service, so it was internal to the cluster.

The final Jenkins pipeline did not apply the skeleton `k8s/secret.yaml` manifest. The actual Kubernetes Secret was created separately so placeholder values could not overwrite real credentials.

#### Successful EKS demonstration

The final recorded Jenkins job was:

```text
Job:   LLMOps-Windows-EKS-CICD
Build: #12
Result: SUCCESS
```

Recorded results:

- All pipeline stages completed successfully.
- Automated tests: `166 passed in 2.73s`.
- Deployment rollout succeeded.
- Application Pod reached `Running`, readiness `1/1`, with zero restarts.
- The application health endpoint returned `{"status":"ok"}`.

The application was tested through a temporary local port-forward:

```cmd
kubectl port-forward service/llmops-service 8082:80 -n llmops
```

In another terminal:

```cmd
curl http://localhost:8082/health
```

Recorded response:

```json
{"status":"ok"}
```

#### EKS cleanup status

After the demonstration, the EKS cluster and ECR repository were deleted to avoid ongoing charges. The cluster deletion command completed successfully, and subsequent checks returned an empty EKS cluster list and an empty ECR repository list in `eu-north-1`.

The deployment configuration and Jenkins documentation remain in GitHub. Recreate the ECR repository, EKS cluster, access permissions, and Kubernetes Secret before running this deployment again.

### 10.4 Docker-based Jenkins ECS CI/CD: `jenkins/docker-cicd-ecs/`

**Purpose:** Run Jenkins itself inside a Docker container and use it to automate application delivery to Amazon ECS with Fargate.

This approach separates the Jenkins runtime from the Windows host installation and makes the Jenkins environment reproducible through Docker configuration.

The folder contains the Docker-based Jenkins setup, including the Jenkins Dockerfile, Docker Compose configuration, plugin list, pipeline, and documentation.

Typical workflow:

1. Build the Jenkins image.
2. Start Jenkins using Docker Compose.
3. Complete Jenkins initial setup.
4. Create a Pipeline job pointing to the repository Jenkinsfile.
5. Check out the application code and run tests.
6. Build the application image.
7. Authenticate to ECR and push the image.
8. Update the ECS task definition and deploy the ECS service.
9. Verify service deployment and application health.

The Docker socket gives a Jenkins container substantial control over the Docker host. Use this design only on a trusted machine and protect access to Jenkins and its credentials.

### Jenkins documentation

See [`jenkins/README.md`](jenkins/README.md) for the pipeline chooser and links to the detailed guides.

## 11. GitHub Actions CI/CD

GitHub Actions is another automation option in this project. It runs workflows based on configured repository events, such as pushes and pull requests.

### CI workflow

The CI workflow is configured to:

1. Check out the repository.
2. Set up the required Python version.
3. Set up `uv`.
4. Install project dependencies.
5. Run automated tests with Pytest.

The workflow configuration is under `.github/workflows/`.

### AWS deployment workflow

The project also contains a GitHub Actions deployment approach for AWS ECS/Fargate. Its documented workflow includes:

1. Authenticate to AWS using GitHub OIDC.
2. Build the Docker image.
3. Authenticate to Amazon ECR.
4. Tag and push the image.
5. Register an updated ECS task definition.
6. Deploy the task definition to the ECS service.
7. Wait for the service deployment to stabilize.

GitHub OIDC allows GitHub Actions to assume an AWS IAM role without storing long-lived AWS access keys as repository secrets. The IAM role trust policy must restrict which repository and branch or environment can assume the role.

Keep the GitHub Actions workflows and Jenkins pipelines independent unless you intentionally connect them. Running duplicate workflows on the same event can create unnecessary builds and cloud deployments.

## 12. Docker and Containerization

Docker packages the application and its runtime dependencies into an image. The same image can be run locally or deployed to a supported container platform.

Build the application image from the repository root:

```bash
docker build -t llmops-rag-app .
```

Run it locally:

```bash
docker run -d \
  --name llmops-rag-container \
  -p 8080:8080 \
  --env-file .env \
  llmops-rag-app
```

Open:

```text
http://localhost:8080/docs
```

The `.env` file is for local runtime configuration. It should not be copied into the image or committed to Git. Use `.dockerignore` to exclude local secrets, virtual environments, caches, and other unnecessary files from the Docker build context.

### Docker Compose

Docker Compose is used for multi-container or repeatable local service configuration. In this project it is also used to run the Docker-based Jenkins setup in `jenkins/docker-cicd-ecs/`.

The application Dockerfile and the Jenkins Dockerfile have different purposes:

- The application Dockerfile packages the LLMOps application.
- `Dockerfile.jenkins` packages the Jenkins runtime and its required tooling.

## 13. AWS Deployment Workflows

The repository explores more than one AWS container deployment target.

### 13.1 Amazon ECR

Amazon Elastic Container Registry (ECR) stores Docker/OCI images. A CI/CD pipeline builds an image, authenticates to ECR, tags the image, and pushes it to a repository.

ECR is a registry. It stores images but does not run the application.

### 13.2 Amazon ECS with AWS Fargate

Amazon ECS manages container workloads. AWS Fargate supplies serverless container compute, so you do not manage the underlying EC2 worker nodes.

The documented ECS workflow uses:

- ECR for container images.
- ECS task definitions to describe how containers run.
- ECS services to maintain the desired number of tasks.
- Fargate to run tasks.
- IAM roles for task and deployment permissions.
- Secrets Manager configuration for runtime credentials.
- CloudWatch configuration for logs.
- CloudFormation for infrastructure provisioning.

The original README recorded an ECS deployment configuration in `eu-north-1`, including an ECR repository, ECS cluster, service, task family, Fargate sizing, and CloudWatch log group. Treat those values as historical configuration, not proof that those resources still exist.

### 13.3 Amazon EKS

Amazon Elastic Kubernetes Service (EKS) is managed Kubernetes. AWS manages the Kubernetes control plane, while worker capacity runs application Pods. This project used an EKS cluster and a managed nodegroup created with `eksctl`.

Kubernetes objects used in the application deployment:

- **Namespace:** Groups related Kubernetes resources.
- **ConfigMap:** Stores non-sensitive configuration.
- **Secret:** Supplies sensitive runtime values to the application.
- **Deployment:** Maintains the desired number of application Pods and manages rollouts.
- **Pod:** Runs the application container.
- **Service:** Provides a stable network endpoint for Pods.

The successful demonstration used a `ClusterIP` Service and local port-forwarding for the health check.

### 13.4 ECS vs EKS

| Topic | ECS with Fargate | EKS |
|---|---|---|
| Orchestration | AWS ECS | Kubernetes |
| Main deployment unit | ECS task | Kubernetes Pod managed by a Deployment |
| Compute in this project | Fargate | EC2 managed nodegroup |
| Configuration | Task definition and ECS service | Kubernetes YAML manifests |
| Networking | VPC and task networking | Kubernetes networking and Services |
| Operational model | AWS-native container orchestration | Kubernetes API and ecosystem |
| Best suited to demonstrate | Managed container deployment | Kubernetes concepts and orchestration |

These are different deployment options. A project does not need both to run the same application.

## 14. AWS EKS Deployment: Successful Demonstration

This section records the completed Windows Jenkins-to-EKS demonstration.

### 14.1 Configuration used

| Setting | Value |
|---|---|
| AWS Region | `eu-north-1` |
| Jenkins job | `LLMOps-Windows-EKS-CICD` |
| AWS CLI profile | `jenkins-eks` |
| IAM role | `JenkinsEKSDeploymentRole` |
| ECR repository | `end-to-end-llmops` |
| EKS cluster | `llmops-eks-cluster` |
| Managed nodegroup | `llmops-worker-nodes` |
| Kubernetes namespace | `llmops` |
| Deployment | `llmops-app` |
| Service | `llmops-service` |
| Container port | `8080` |
| Service port | `80` |

### 14.2 Successful build details

```text
Jenkins job:       LLMOps-Windows-EKS-CICD
Build:             #12
Result:            SUCCESS
Git commit:        9a1523733427b624d200f49208c17ef70804f230
Commit message:    Fix ECR authentication for Windows Jenkins
Tests:             166 passed in 2.73s
Image tag:         build-12
```

The deployed Pod was recorded as:

```text
llmops-app-6f5cff8cd7-52kxw
```

It reached `Running`, `READY 1/1`, and `RESTARTS 0`. The Kubernetes rollout completed successfully.

### 14.3 Application health verification

The Service was internal (`ClusterIP`), so a local port-forward was used:

```cmd
kubectl port-forward service/llmops-service 8082:80 -n llmops
```

Then:

```cmd
curl http://localhost:8082/health
```

Response:

```json
{"status":"ok"}
```

This verified that the deployed application's health endpoint responded successfully at the time of the test.

### 14.4 Cleanup performed

After the test, the EKS cluster was deleted:

```cmd
eksctl delete cluster --name llmops-eks-cluster --region eu-north-1 --wait
```

The command reported:

```text
[✔] all cluster resources were deleted
```

The cluster list was then checked:

```cmd
aws eks list-clusters --region eu-north-1 --no-cli-pager
```

The result was an empty cluster list.

The ECR repository was also deleted after resolving the required authorization through an authorized AWS context. A subsequent repository listing returned an empty list:

```cmd
aws ecr describe-repositories --region eu-north-1 --no-cli-pager
```

Additional regional checks at the time found no matching EC2 instances, EBS volumes, NAT Gateways, load balancers, Elastic IP addresses, or owned EBS snapshots in `eu-north-1`. The CloudWatch console showed zero log groups in that region.

**Important:** These checks covered specific resource types in one AWS region. They do not certify that the entire AWS account has zero charges. Check every region and AWS Billing/Cost Explorer for other resources and any charges already incurred.

## 15. Project Structure

The following is a high-level view of the main project areas. Some subfolders contain additional modules and files.

```text
End-to-End-LLMOPs-Project/
│
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
│
├── config/
│   ├── exception/
│   ├── logger/
│   ├── model/
│   ├── prompts/
│   ├── src/
│   └── utils/
│
├── data/
├── evaluation/
│   ├── adapters/
│   ├── component/
│   ├── judges/
│   └── datasets/
│
├── infra/
│   ├── eks/
│   │   └── cluster.yaml
│   ├── ecs/
│   └── cloudformation.yml
│
├── jenkins/
│   ├── README.md
│   ├── windows-ci/
│   ├── windows-cicd-ecr/
│   ├── windows-cicd-eks/
│   │   ├── Jenkinsfile
│   │   └── JENKINS_WINDOWS_EKS_CICD_GUIDE.md
│   └── docker-cicd-ecs/
│       ├── Dockerfile.jenkins
│       ├── docker-compose.jenkins.yml
│       ├── plugins.txt
│       └── Jenkinsfile
│
├── k8s/
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secret.yaml
│   ├── deployment.yaml
│   └── service.yaml
│
├── multi_doc_chat/
├── notebook/
├── static/
├── templates/
├── tests/
│   ├── api/
│   ├── integration/
│   ├── regression/
│   └── unit/
│
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── main.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

This is a conceptual overview. Check the actual repository for the current filenames and subfolder contents. The Kubernetes Secret manifest is a template/reference and must not contain real credentials.

## 16. Run Locally

### Prerequisites

- Git.
- Python version supported by the project (the project has used Python 3.12 in its CI configuration).
- `uv` package manager.
- Provider API credentials for the configured LLM and embedding integrations.
- Optional: Docker Desktop for container execution.

### Step 1: Clone the repository

```bash
git clone https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project.git
cd End-to-End-LLMOPs-Project
```

### Step 2: Create local environment configuration

Create a `.env` file using `.env.example` as a reference.

Example variable names:

```env
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=Customer_Doubt_Solver_RAG_Project
LLM_PROVIDER=google
```

Use only the variables required by your selected configuration. Do not copy real credentials into this README or commit `.env`.

### Step 3: Install dependencies

If the repository lock file is current:

```bash
uv sync --locked
```

Otherwise, follow the dependency instructions in the current `pyproject.toml` and `uv.lock` state.

### Step 4: Run the application

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

Open the FastAPI documentation:

```text
http://localhost:8080/docs
```

### Step 5: Run tests

```bash
uv run pytest tests/ -v
```

## 17. Run with Docker

### Build the application image

```bash
docker build -t llmops-rag-app .
```

### Run the container

```bash
docker run -d ^
  --name llmops-rag-container ^
  -p 8080:8080 ^
  --env-file .env ^
  llmops-rag-app
```

The `^` line continuation is for Windows CMD. In PowerShell or Linux/macOS shells, use the appropriate line-continuation syntax or place the command on one line.

Open:

```text
http://localhost:8080/docs
```

Useful commands:

```bash
docker ps
docker logs llmops-rag-container
docker stop llmops-rag-container
docker rm llmops-rag-container
```

Do not put API keys into the Dockerfile or image layers.

## 18. Configuration and Secrets

The application and deployment workflows need credentials for external LLM, embedding, tracing, and AWS services.

Examples of configuration values used in the project include:

- `GROQ_API_KEY`
- `GOOGLE_API_KEY`
- `LANGCHAIN_API_KEY`
- `LLM_PROVIDER`

The exact required values depend on the selected model and configuration.

### Local development

Use a local `.env` file and keep it ignored by Git.

### GitHub Actions

Use GitHub repository or environment secrets only when a workflow requires a secret. For AWS authentication, prefer GitHub OIDC and a restricted IAM role instead of long-lived AWS access keys.

### Native Windows Jenkins

The Jenkins service runs as `LocalSystem` in the demonstrated setup. Its Windows profile and file permissions differ from those of the logged-in desktop user. Configure the required AWS profile, signing helper and certificate access for the Jenkins service account.

### Kubernetes

Kubernetes Secrets were used to supply runtime API credentials to the EKS application. Kubernetes Secret values are base64-encoded by default; base64 is not encryption. Restrict access through Kubernetes RBAC and protect the cluster and its secret storage.

### ECS

The ECS workflow documents AWS Secrets Manager for runtime secrets. Do not place credentials directly in a Docker image, task-definition source file, ConfigMap, Jenkinsfile, or public documentation.

## 19. Security Practices

- Never commit `.env`, API keys, passwords, private keys, or client certificate private material.
- Keep `.env.example` limited to variable names and placeholder values.
- Use IAM roles and least-privilege policies.
- Use GitHub OIDC for GitHub Actions AWS access.
- Use IAM Roles Anywhere for the demonstrated external Windows Jenkins AWS authentication.
- Protect the Jenkins client private key with Windows ACLs.
- Keep the Root CA private key separate from Jenkins.
- Do not print credentials or tokens in CI/CD logs.
- Use runtime secret injection rather than baking secrets into container images.
- Do not apply placeholder Kubernetes Secret manifests over real Secret values.
- Restrict EKS API access to trusted networks and grant only the Kubernetes permissions required by Jenkins.
- Review Docker socket access carefully when running Jenkins inside Docker.
- Rotate credentials if they are exposed or suspected to be compromised.

## 20. AWS Cost Management and Cleanup

AWS resources can continue to incur charges while provisioned, even if the application is not receiving traffic.

Potential cost sources include:

- EKS control plane.
- EC2 worker instances and attached EBS storage.
- NAT Gateways.
- Load balancers.
- Public IPv4 addresses.
- ECR image storage.
- ECS/Fargate tasks.
- CloudWatch logs and metrics.
- Secrets Manager secrets.
- Data transfer and other regional services.

### EKS demonstration cleanup

The EKS demonstration cluster and its ECR repository were deleted after successful testing.

The cluster deletion command used was:

```cmd
eksctl delete cluster --name llmops-eks-cluster --region eu-north-1 --wait
```

The ECR repository was also deleted. This means the `build-12` image and other images in that repository are no longer available from that repository.

### Before deleting AWS resources

1. Confirm the AWS account and region.
2. Identify the resources used by the deployment.
3. Check whether another application or workflow depends on them.
4. Delete resources in the correct dependency order.
5. Verify that the resources are gone.
6. Review AWS Billing and Cost Explorer after cleanup.

Deleting an ECS service, EKS cluster, or ECR repository is destructive. Keep local source code and required deployment configuration before removing cloud resources.

**A clean `eu-north-1` check does not prove the entire AWS account has zero charges.** Review other AWS regions, account-level services, and billing for usage that has already occurred.

## 21. Current Status

### Application and RAG

- Multi-document RAG application and supporting modules are part of the project.
- Retrieval experiments include MMR, reranking, and embedding model comparisons.
- DeepEval evaluation datasets and evaluation components have been developed.
- LangSmith tracing and dashboard configuration have been used.
- Automated Pytest runs have recorded 166 passing tests.

### CI/CD

- GitHub Actions CI configuration is included.
- GitHub Actions AWS deployment workflow is documented for the ECS/Fargate path.
- Native Windows Jenkins CI is documented.
- Native Windows Jenkins ECR CI/CD is documented.
- Native Windows Jenkins EKS CI/CD was successfully demonstrated in Jenkins build #12.
- Docker-based Jenkins ECS CI/CD has its own folder and documentation.

### EKS demonstration

- Jenkins build #12: `SUCCESS`.
- Tests: 166 passed.
- EKS Deployment rollout: successful.
- Application Pod: `Running`, readiness `1/1`, zero restarts.
- `/health`: returned `{"status":"ok"}`.
- EKS cluster: deleted after testing.
- ECR repository used by the EKS demonstration: deleted after testing.

### ECS deployment note

The earlier project documentation recorded an ECS/Fargate deployment and also recorded a Groq `401 Invalid API Key` runtime issue. The EKS health check does not resolve or verify that separate ECS inference issue. Before considering the ECS application fully operational, verify the current ECS resources, configured secret, task definition, and a real LLM request.

### AWS resources

The EKS/ECR cleanup checks were performed in `eu-north-1` for specific resource types. They do not establish the current status of every AWS service or every region. Check the AWS console and Billing/Cost Explorer before assuming no charges remain.

## 22. Troubleshooting Notes

### Jenkins behaves differently from a normal Windows terminal

**Reason:** The Jenkins Windows service may run as `LocalSystem`, which has a different profile, PATH, AWS configuration, and file permissions.

**Check:** Ensure the Jenkins service account can access the required executables, AWS configuration, certificate files, Docker configuration, and kubeconfig.

### AWS authentication succeeds but an AWS command returns AccessDenied

**Reason:** Authentication identifies the AWS principal; IAM authorization determines which operations it may perform.

**Check:** Review the assumed role and its policies. For EKS, also check EKS access entries and Kubernetes authorization.

### Docker ECR login fails under Windows Jenkins

**Observed issue:** The Windows credential helper returned an error under the Jenkins service account.

**Implemented approach:** The successful EKS pipeline generated a temporary Docker authentication configuration for ECR, used it for the image push, and removed the temporary authentication files afterward.

### Jenkins can access AWS but cannot deploy to Kubernetes

**Reason:** AWS IAM access and Kubernetes permissions are separate layers.

**Check:** Confirm the IAM role is mapped through EKS access configuration and has the required Kubernetes permissions in the target namespace.

### Pod is running but the application is not responding

**Check:**

1. Pod status and restart count.
2. Container logs.
3. Deployment readiness and rollout status.
4. Service selector and target port.
5. Application health endpoint.
6. Network path used to access the Service.

### LLM returns an authentication error

**Check:** Confirm the selected provider, the relevant API key, the runtime secret reference, and whether the application was restarted or redeployed after updating the secret. Never paste the key into an issue or log.

## 23. Future Improvements

- Resolve and re-verify the historical Groq authentication issue in the ECS deployment.
- Add user authentication and authorization.
- Add HTTPS with a domain and TLS certificate.
- Improve persistent document storage and lifecycle management.
- Expand evaluation datasets and regression coverage.
- Add load testing and performance benchmarks.
- Add deployment rollback and release strategies.
- Improve cost monitoring and resource sizing.
- Add centralized alerts for application errors, latency, and cost.
- Recreate cloud resources only when needed for another deployment demonstration.
- Review and automate safe AWS cleanup procedures.

## 24. What This Project Demonstrates

This project provides hands-on work across the LLM application lifecycle:

### LLM and RAG engineering

- Building a multi-document RAG pipeline.
- Parsing and chunking documents.
- Generating embeddings and indexing vectors.
- Implementing semantic retrieval and MMR.
- Experimenting with reranking and embedding models.
- Connecting LLM providers through application configuration.

### Evaluation and quality

- Creating golden datasets.
- Evaluating retrieval and generated answers.
- Measuring faithfulness, relevancy, correctness, completeness, and style.
- Evaluating PII leakage, scope adherence, and toxicity.
- Running regression tests with Pytest and DeepEval.

### LLMOps and observability

- Tracing application execution with LangSmith.
- Inspecting latency and cost.
- Measuring TTFT and latency percentiles.
- Configuring monitoring dashboards and experimental thresholds.

### DevOps and cloud engineering

- Building and running Docker containers.
- Creating CI workflows with GitHub Actions.
- Creating Jenkins pipelines on native Windows.
- Running Jenkins inside Docker with Docker Compose.
- Publishing images to Amazon ECR.
- Deploying to ECS/Fargate and EKS/Kubernetes.
- Using GitHub OIDC and IAM Roles Anywhere for AWS authentication.
- Managing runtime secrets and Kubernetes resources.
- Verifying application health and cleaning up cloud resources.

## 25. Interview Explanation

> I built an end-to-end LLMOps project around a multi-document Retrieval-Augmented Generation application. Users can upload documents, which are parsed, split into chunks, converted into embeddings, and stored in a FAISS vector index. When a user asks a question, the retriever finds relevant chunks and supplies them as context to an LLM through LangChain.
>
> I worked on retrieval optimization using MMR, embedding model experiments, and cross-encoder reranking. I added DeepEval to measure retrieval quality, faithfulness, answer relevancy, correctness, completeness, and safety-related behavior. I used Pytest for automated tests and LangSmith for tracing, latency, and cost monitoring.
>
> For deployment and automation, I containerized the application with Docker and built CI/CD workflows using GitHub Actions and Jenkins. The Jenkins work includes native Windows CI, Windows-to-ECR image publishing, Windows-to-EKS deployment, and a Docker-based Jenkins approach for ECS/Fargate. I also worked with AWS IAM, GitHub OIDC, IAM Roles Anywhere, ECR, ECS, EKS, Kubernetes manifests, secrets, deployment verification, and infrastructure cleanup.
>
> One complete Windows Jenkins-to-EKS demonstration succeeded in build #12: all 166 tests passed, the Kubernetes rollout completed, and the deployed application's health endpoint returned `{"status":"ok"}`. I then deleted the demonstration EKS cluster and ECR repository to avoid ongoing charges.

## 26. Detailed Documentation

The following guides provide deeper, workflow-specific instructions.

| Documentation | What it covers |
|---|---|
| [`jenkins/README.md`](jenkins/README.md) | Overview and comparison of all Jenkins pipelines |
| [`jenkins/windows-ci/`](jenkins/windows-ci/) | Native Windows Jenkins CI workflow |
| [`jenkins/windows-cicd-ecr/`](jenkins/windows-cicd-ecr/) | Native Windows Jenkins image build and ECR publishing |
| [`jenkins/windows-cicd-eks/JENKINS_WINDOWS_EKS_CICD_GUIDE.md`](jenkins/windows-cicd-eks/JENKINS_WINDOWS_EKS_CICD_GUIDE.md) | Complete Windows Jenkins-to-EKS implementation, verification, troubleshooting, and cleanup |
| [`jenkins/docker-cicd-ecs/`](jenkins/docker-cicd-ecs/) | Docker-based Jenkins workflow for ECS/Fargate |
| [`infra/`](infra/) | AWS infrastructure configuration and deployment resources |
| [`k8s/`](k8s/) | Kubernetes manifests used by the EKS deployment |
| [GitHub repository](https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project) | Source code, workflows, and project history |

---

**Project repository:** https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project

**Note:** This README describes the project's implemented work and recorded demonstrations. Cloud resource availability can change after cleanup. Always check the current repository files, AWS account, region, and billing information before running a deployment.
