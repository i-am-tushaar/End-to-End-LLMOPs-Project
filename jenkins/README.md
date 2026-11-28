# Jenkins CI/CD

This folder holds every Jenkins pipeline for the End to End LLMOps project. There are four setups. Each one lives in its own subfolder with its own Jenkinsfile and guide, so you can pick the one that fits your needs and ignore the rest.

## Quick Chooser

| I want to... | Use this folder |
|---|---|
| Only run tests on every push, on a Windows PC | `windows-ci/` |
| Run tests, build the Docker image and publish it to Amazon ECR, on a Windows PC | `windows-cicd-ecr/` |
| Run tests, then deploy to Kubernetes on AWS EKS, using Jenkins on Windows | `windows-cicd-eks/` |
| Run Jenkins in Docker and deploy to AWS ECS Fargate | `docker-cicd-ecs/` |

## Folder Layout

```text
jenkins/
├── README.md
├── windows-ci/
│   ├── Jenkinsfile
│   └── JENKINS_WINDOWS_CI.md
├── windows-cicd-ecr/
│   ├── Jenkinsfile
│   └── (ECR pipeline guide)
├── windows-cicd-eks/
│   ├── Jenkinsfile
│   └── README.md
└── docker-cicd-ecs/
    ├── Dockerfile.jenkins
    ├── docker-compose.jenkins.yml
    ├── plugins.txt
    ├── Jenkinsfile
    └── JENKINS_DOCKER_CI_PIPELINE.md
```

## How the Names Work

Each folder name follows the pattern `where Jenkins runs` + `what the pipeline does` + `AWS target`.

| Part | Meaning |
|---|---|
| `windows` or `docker` | Where Jenkins itself runs: installed on Windows, or inside a Docker container |
| `ci` | Continuous integration only: checkout, install, test, report. No AWS involved |
| `cicd` | Continuous integration and delivery: it also builds an image and sends it to AWS |
| `ecr` | The pipeline stops after publishing the image to Amazon ECR. It does not run the app |
| `eks` or `ecs` | The pipeline deploys the app to Amazon EKS (Kubernetes) or Amazon ECS (Fargate) |

## Suggested Order for the Windows Pipelines

The three Windows pipelines build on each other. Each step adds one capability, so a failure is easy to locate.

```text
windows-ci  →  windows-cicd-ecr  →  windows-cicd-eks
tests only     tests + image in ECR    tests + image in ECR + running on EKS
```

---

## 1. `windows-ci/`: Tests Only on Native Windows

**What it is:** A test pipeline running on Jenkins installed directly on Windows (`http://localhost:8080`). It checks out the code, sets up a Python environment, installs dependencies, runs `pytest` and publishes test and coverage reports. It does not touch AWS.

**Why it exists:** It is the simplest setup. It gives fast feedback on every push without needing Docker, AWS accounts or cloud costs, and it proves your tests pass before anything is deployed.

**Use it when:**

1. You work on Windows and want automatic tests after each commit.
2. You are learning Jenkins and want a first pipeline with nothing to pay for.
3. You want a quality check that runs before any deployment setup.

**How to use it:**

1. Install Java, Git and Python on the Windows machine, then install Jenkins from https://www.jenkins.io/download/.
2. Open `http://localhost:8080`, finish the setup wizard and install the suggested plugins.
3. Create a Pipeline job with "Pipeline script from SCM", point it at your GitHub repo, branch `main`, and set the Script Path to `jenkins/windows-ci/Jenkinsfile`.
4. Click **Build Now** and read **Console Output**.

**Watch out for:** The Jenkins Windows service may run under a different account than yours, so that account must be able to reach Git, Python and `pip`. Windows agents need `bat` commands, not `sh`.

**Full guide:** [windows-ci/JENKINS_WINDOWS_CI.md](windows-ci/JENKINS_WINDOWS_CI.md)

---

## 2. `windows-cicd-ecr/`: Test, Build and Push the Image to Amazon ECR

**What it is:** An 11 stage pipeline on native Windows Jenkins. It runs `pytest`, builds the Docker image, signs in to AWS, pushes the image to Amazon ECR and then checks that the image arrived in the repository.

**Why it exists:** It publishes a tested image to a private registry, which is the step every AWS deployment needs first. It is also the safest place to prove that Jenkins, Docker and AWS work together under the Windows SYSTEM account, before you add the cost and complexity of a cluster.

**Use it when:**

1. You want every tested commit stored as an image in ECR.
2. You are preparing for a later ECS or EKS deployment.
3. You want to confirm Docker and AWS login work in Jenkins before building a deployment pipeline.

**How to use it:**

1. Complete the `windows-ci/` setup so the test stage works.
2. Install Docker Desktop (Linux engine), UV and AWS CLI, and make sure the Jenkins service account can run them.
3. Set up the AWS profile `jenkins-eks` (IAM Roles Anywhere) and the Amazon ECR Docker credential helper for the SYSTEM account, as described in the `windows-cicd-eks/` guide.
4. Create the ECR repository `end-to-end-llmops` in `eu-north-1`.
5. Create a Pipeline job (the recorded job name is `LLMOps-Windows-ECR-CICD`) with Script Path `jenkins/windows-cicd-ecr/Jenkinsfile`.
6. Start Docker Desktop, click **Build Now** and confirm the console ends with `Finished: SUCCESS`.

**Watch out for:** This pipeline **only publishes the image**. It does not run the app anywhere, because ECR stores the image and ECS or EKS runs it. The `UV_EXE` path in the Jenkinsfile is specific to one machine, so update it if UV moves. The `latest` tag can be overwritten, so also push a unique tag such as the Git commit ID if you need traceable releases. The AWS profile is named `jenkins-eks`, but this pipeline uses it for ECR.

**Full guide:** the ECR pipeline guide inside [windows-cicd-ecr/](windows-cicd-ecr/)

---

## 3. `windows-cicd-eks/`: Test, Build and Deploy to AWS EKS

**What it is:** A full CI/CD pipeline on native Windows Jenkins. After the tests pass, it builds a Docker image, pushes it to Amazon ECR and deploys it to an Amazon EKS (Kubernetes) cluster, then checks that the rollout succeeded.

**Why it exists:** It shows the complete path from a code push to a running Kubernetes deployment. AWS access uses IAM Roles Anywhere, so Jenkins signs in with a certificate and receives temporary credentials. No permanent AWS access keys are stored anywhere.

**Use it when:**

1. You want to deploy the app on Kubernetes, not just publish an image.
2. You want to practice a real DevOps workflow: ECR, EKS, kubectl, IAM and secure credentials.
3. Your Jenkins runs on a Windows machine outside AWS.

**How to use it:**

1. Complete `windows-ci/` and `windows-cicd-ecr/` first, so testing and the image push already work.
2. Follow the guide for the remaining setup: the EKS cluster from `infra/eks/cluster.yaml`, an EKS access entry for the Jenkins IAM role, the manifests in `k8s/` and the Kubernetes secret for your API keys.
3. Create a Pipeline job with Script Path `jenkins/windows-cicd-eks/Jenkinsfile` and run it.
4. When you finish the demo, delete the cluster to stop AWS charges.

**Watch out for:** Creating an EKS cluster costs money while it exists. Test everything as the Jenkins SYSTEM account, not only as your own user. Never put API keys in Git. The guide's progress checklist shows what is done and what is still pending.

**Full guide:** [windows-cicd-eks/README.md](windows-cicd-eks/README.md)

---

## 4. `docker-cicd-ecs/`: Jenkins in Docker, Deploy to AWS ECS Fargate

**What it is:** A setup where Jenkins itself runs inside a Docker container, started with Docker Compose at `http://localhost:8083`. The pipeline tests the code, builds the application image, pushes it to Amazon ECR and deploys it to AWS ECS using Fargate, which runs containers without managing servers.

**Why it exists:** Running Jenkins in Docker makes the setup repeatable. Java, plugins and tools are baked into one image, so anyone can start the same Jenkins on any machine with two commands. ECS Fargate is also a lighter and cheaper way to run containers than Kubernetes.

**Use it when:**

1. You want a portable Jenkins that behaves the same on every machine.
2. You want the simplest path to a running AWS deployment, without managing Kubernetes.
3. You want to rebuild or reset Jenkins quickly without a manual install.

**How to use it:**

1. Install Docker Desktop (or Docker Engine) with Docker Compose.
2. From the project root, build and start Jenkins:

```powershell
docker compose -f jenkins/docker-cicd-ecs/docker-compose.jenkins.yml build
docker compose -f jenkins/docker-cicd-ecs/docker-compose.jenkins.yml up -d
```

3. Open `http://localhost:8083` and get the first admin password:

```powershell
docker exec jenkins-local cat /var/jenkins_home/secrets/initialAdminPassword
```

4. Finish the setup wizard, then create a Pipeline job with Script Path `jenkins/docker-cicd-ecs/Jenkinsfile`.
5. Add your AWS and API credentials through **Jenkins Credentials**, never in the repo.

**Watch out for:** Mounting the Docker socket gives Jenkins broad control of the host, so use it only on a trusted machine and never expose Jenkins to the public internet. Do not run `down -v` unless you want to delete all Jenkins data. Missing tools go into `Dockerfile.jenkins`, followed by a rebuild.

**Full guide:** [docker-cicd-ecs/JENKINS_DOCKER_CI_PIPELINE.md](docker-cicd-ecs/JENKINS_DOCKER_CI_PIPELINE.md)

---

## Side by Side

| | `windows-ci` | `windows-cicd-ecr` | `windows-cicd-eks` | `docker-cicd-ecs` |
|---|---|---|---|---|
| Jenkins runs on | Windows | Windows | Windows | Docker container |
| Jenkins URL | `localhost:8080` | `localhost:8080` | `localhost:8080` | `localhost:8083` |
| Runs tests | Yes | Yes | Yes | Yes |
| Builds app image | No | Yes | Yes | Yes |
| Pushes image to ECR | No | Yes | Yes | Yes |
| Runs the app on AWS | No | No | EKS (Kubernetes) | ECS Fargate |
| AWS cost | None | Very low (image storage) | Higher (EKS cluster and node) | Lower (pay per task) |
| Setup effort | Low | Medium | High | Medium |
| Best for | Learning and quick test feedback | Publishing tested images | Kubernetes practice | Simple, repeatable container deployment |

## Related Folders Outside `jenkins/`

| Folder | Purpose |
|---|---|
| `infra/eks/` | EKS cluster configuration for `eksctl` |
| `infra/ecs/` | ECS Fargate deployment files (CloudFormation, task definition and guide). That deployment is run by GitHub Actions |
| `k8s/` | Kubernetes manifests used by the EKS pipeline |
| `docs/` | General project wide documentation |
| `.github/workflows/` | GitHub Actions CI and CD, separate from Jenkins |

## Rules for All Pipelines

1. Each pipeline is independent. Changing one must not break the others.
2. Never commit private keys, certificates, API keys, passwords or `.env` files. Use Jenkins Credentials or a secrets service.
3. Give Jenkins only the AWS permissions it needs (least privilege).
4. Use Git commit based image tags, not only `latest`.
5. Delete temporary AWS resources after testing and review the billing dashboard.
6. If both Jenkins and GitHub Actions are enabled, avoid running duplicate pipelines.