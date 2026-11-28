# Jenkins Windows CI/CD Pipeline: AWS EKS Deployment Guide

**Project:** End-to-End LLMOps  
**Repository:** https://github.com/i-am-tushaar/End-to-End-LLMOPs-Project  
**Jenkins job:** `LLMOps-Windows-EKS-CICD`  
**Branch used:** `feature/jenkins-windows-cicd-eks`  
**AWS Region:** `eu-north-1` (Europe, Stockholm)  
**Status:** Deployment tested successfully; EKS and ECR resources were subsequently deleted.

---

## 1. Purpose

This guide documents the complete Jenkins CI/CD workflow used to deploy the LLMOps application from GitHub to Amazon EKS. It covers the Windows Jenkins setup, AWS authentication, Docker image creation, ECR publishing, Kubernetes deployment, application testing, troubleshooting and AWS cleanup.

The final pipeline run was Jenkins build **#12**. It completed successfully, all 166 automated tests passed, and the deployed application's `/health` endpoint returned `{"status":"ok"}`. After testing, the EKS cluster and ECR repository were deleted to avoid ongoing infrastructure and image-storage charges.

> **Current state:** The EKS cluster and ECR repository described in this guide no longer exist. Recreate them before running a new deployment.

## 2. Architecture

```text
Developer pushes code
        |
        v
GitHub repository
        |
        v
Jenkins on Windows
        |
        +--> Checkout source
        +--> Verify tools
        +--> Run tests
        +--> Authenticate to AWS (IAM Roles Anywhere)
        +--> Build and validate Docker image
        +--> Push image to Amazon ECR
        +--> Configure kubectl for EKS
        +--> Apply Kubernetes manifests
        |
        v
Amazon EKS
        |
        v
Kubernetes Deployment --> Application Pod --> ClusterIP Service
        |
        v
LLMOps application (/health)
```

| Component | Responsibility |
|---|---|
| GitHub | Stores application code, Dockerfile, Kubernetes manifests and Jenkinsfile |
| Jenkins | Orchestrates the CI/CD pipeline |
| Windows LocalSystem | Runs the Jenkins Windows service |
| Docker | Builds the application container image |
| IAM Roles Anywhere | Provides temporary AWS credentials using a certificate |
| IAM role | Controls permitted AWS API operations |
| Amazon ECR | Stores Docker images |
| Amazon EKS | Managed Kubernetes control plane |
| EC2 worker node | Runs Kubernetes Pods |
| Kubernetes | Manages Pods, Deployments and Services |
| `kubectl` | Communicates with the Kubernetes cluster |
| `eksctl` | Creates and deletes EKS clusters and related infrastructure |

## 3. Configuration used

| Setting | Value |
|---|---|
| AWS Region | `eu-north-1` |
| Jenkins installation | Native Windows service, not Docker |
| Jenkins service account | `LocalSystem` |
| Jenkins URL used | `http://localhost:8083` |
| Jenkins job | `LLMOps-Windows-EKS-CICD` |
| AWS CLI profile | `jenkins-eks` |
| IAM role | `JenkinsEKSDeploymentRole` |
| Roles Anywhere trust anchor | `llmops-windows-jenkins-root-ca` |
| Roles Anywhere profile | `jenkins-eks-profile` |
| ECR repository | `end-to-end-llmops` |
| EKS cluster | `llmops-eks-cluster` |
| EKS nodegroup | `llmops-worker-nodes` |
| Kubernetes namespace | `llmops` |
| Deployment | `llmops-app` |
| Service | `llmops-service` |
| Container | `llmops-container` |
| Container port | `8080` |
| Service port | `80` |
| Health path | `/health` |

Account identifiers, private keys, certificates and API keys are intentionally not reproduced here. Never commit credentials or private certificate material to Git.

## 4. Repository files

| File/folder | Purpose |
|---|---|
| `Dockerfile` | Defines the application image |
| `.dockerignore` | Excludes unnecessary files and local secrets from the build context |
| `jenkins/windows-cicd-eks/Jenkinsfile` | Jenkins EKS deployment pipeline |
| `infra/eks/cluster.yaml` | EKS cluster configuration for `eksctl` |
| `k8s/namespace.yaml` | Kubernetes namespace |
| `k8s/configmap.yaml` | Non-sensitive application configuration |
| `k8s/secret.yaml` | Secret manifest template; do not apply placeholders over real secrets |
| `k8s/deployment.yaml` | Application Deployment and Pod configuration |
| `k8s/service.yaml` | Internal Kubernetes Service |

Check the paths if the repository structure changes.

## 5. Jenkins on Windows

Jenkins was installed natively on Windows and runs as a Windows service under the `LocalSystem` account. Jenkins was not required to run inside Docker.

LocalSystem has its own profile directory:

```text
C:\Windows\System32\config\systemprofile\
```

AWS CLI configuration, signing helper, certificates, Docker configuration and kubeconfig needed by Jenkins must be accessible to this account. A command that works in a normal user CMD may fail inside Jenkins because the service account has a different profile, PATH and file permissions.

Required tools include Jenkins, Git, Python, Docker Desktop (Linux containers), AWS CLI, `kubectl`, `eksctl` and the AWS Roles Anywhere signing helper (`aws_signing_helper.exe`).

## 6. AWS authentication with IAM Roles Anywhere

Jenkins needs AWS credentials to push images to ECR and connect to EKS. IAM Roles Anywhere was used instead of storing long-lived AWS access keys in the Jenkinsfile.

```text
Jenkins client certificate
        |
        v
AWS Roles Anywhere signing helper
        |
        v
Trust Anchor
        |
        v
Roles Anywhere Profile
        |
        v
JenkinsEKSDeploymentRole
        |
        v
Temporary AWS credentials
```

Configured resources:

| Resource | Name |
|---|---|
| Trust Anchor | `llmops-windows-jenkins-root-ca` |
| Roles Anywhere Profile | `jenkins-eks-profile` |
| IAM role | `JenkinsEKSDeploymentRole` |
| AWS CLI profile | `jenkins-eks` |
| Signing helper | `aws_signing_helper.exe` |

The Root CA private key must remain protected and must not be given to Jenkins. Jenkins uses its own client certificate and private key. Protect certificate files with Windows ACLs.

The AWS CLI profile uses `credential_process` to invoke the signing helper. The profile was made available to the Jenkins LocalSystem account.

Verify AWS identity:

```cmd
set AWS_PROFILE=jenkins-eks
aws sts get-caller-identity --no-cli-pager
```

The successful command returned an assumed-role session for `JenkinsEKSDeploymentRole`.

**Authentication and authorization are different.** `get-caller-identity` confirms the AWS identity. IAM policies determine which AWS API calls it can make. EKS access entries and Kubernetes permissions determine what it can do inside Kubernetes. Permission to describe an EKS cluster does not automatically grant permission to deploy Kubernetes resources.

## 7. Docker build and ECR publishing

The application image used Python 3.12 slim with FastAPI and Uvicorn. The application listened on port `8080`.

Build from the repository root:

```cmd
docker build -t end-to-end-llmops:local .
docker images
```

Do not include `.env` files, API keys, private keys or Git metadata in the image. Use `.dockerignore` to exclude local files and unnecessary content. Supply secrets at runtime.

### Windows ECR authentication issue

The standard `docker login` attempt under the Jenkins LocalSystem account failed with:

```text
The stub received bad data.
```

The final working pipeline avoided the interactive Windows credential helper. It:

1. Created a temporary Docker configuration directory in the Jenkins workspace.
2. Requested an ECR authorization password using AWS CLI.
3. Used PowerShell to create the Docker authentication value from `AWS:<password>`.
4. Wrote a temporary `config.json` for the ECR registry.
5. Ran Docker with that temporary configuration to push the image.
6. Removed the temporary Docker configuration and password file in the pipeline post-cleanup action.

Never commit or retain the temporary authentication files.

The ECR repository was named `end-to-end-llmops`. The image tag format used by the successful pipeline was `build-<BUILD_NUMBER>`. The final successful image tag was `build-12`.

```text
<AWS_ACCOUNT_ID>.dkr.ecr.eu-north-1.amazonaws.com/end-to-end-llmops:build-12
```

Build-number tags identify which Jenkins build produced an image. Git commit SHA tags are another option for traceability.

## 8. EKS and Kubernetes setup

The EKS cluster was named `llmops-eks-cluster`, in `eu-north-1`, and was configured through `infra/eks/cluster.yaml`. The managed nodegroup was `llmops-worker-nodes`. The demonstration used one `t3.large` worker with a 30 GB gp3 root volume. A NAT Gateway was not used to reduce costs; a NAT-free design must still provide the network access required by worker nodes.

Create the cluster:

```cmd
eksctl create cluster --config-file=infra/eks/cluster.yaml
```

Configure kubeconfig:

```cmd
aws eks update-kubeconfig --region eu-north-1 --name llmops-eks-cluster --profile jenkins-eks
kubectl get nodes
kubectl get namespaces
```

The Jenkins LocalSystem account also needs access to the AWS profile and kubeconfig.

### Kubernetes resources

| Manifest | Purpose |
|---|---|
| `namespace.yaml` | Creates namespace `llmops` |
| `configmap.yaml` | Non-sensitive configuration |
| `secret.yaml` | Secret template; actual values must be managed securely |
| `deployment.yaml` | Defines application Pod, image, ports, environment and health probes |
| `service.yaml` | Exposes the application inside the cluster |

The Deployment was `llmops-app`; its container was `llmops-container` on port `8080`. The Service was `llmops-service`, type `ClusterIP`, port `80`, target port `8080`. ClusterIP is internal to Kubernetes and does not create a public endpoint or a cloud load balancer.

### Secrets

Runtime keys included `GOOGLE_API_KEY`, `GROQ_API_KEY` and `LANGCHAIN_API_KEY`. Do not put these in ConfigMaps, Docker images, Jenkinsfiles or GitHub. Kubernetes Secrets are base64 encoded by default, which is not encryption.

The actual Kubernetes Secret was created separately. The final Jenkins pipeline deliberately did **not** apply the skeleton `k8s/secret.yaml`, so placeholder values could not overwrite the real Secret.

The command pattern used to create the Secret was:

```cmd
kubectl create secret generic llmops-secrets --namespace=llmops --from-literal=GROQ_API_KEY="%GROQ_API_KEY%" --from-literal=GOOGLE_API_KEY="%GOOGLE_API_KEY%" --from-literal=LANGCHAIN_API_KEY="%LANGCHAIN_API_KEY%"
```

Set the environment variables securely before running the command. Never put actual values in documentation or shared logs.

## 9. Jenkins job and pipeline

The Jenkins job was `LLMOps-Windows-EKS-CICD`, using branch `feature/jenkins-windows-cicd-eks`. Configure the job as **Pipeline script from SCM**, provide the Git repository URL and branch, and set the Script Path to the Jenkinsfile in the repository.

This EKS deployment pipeline is separate from the existing Windows CI and GitHub Actions workflows. Keep those workflows intact.

### Pipeline stages

| Stage | Purpose |
|---|---|
| Checkout | Checks out source code from GitHub |
| Verify Tools | Checks required tools and environment |
| Run Tests | Runs automated Python tests |
| AWS Authentication | Verifies access using `jenkins-eks` |
| Docker Build | Builds the application image |
| Image Validation | Validates the built image |
| ECR Authentication | Creates temporary Docker authentication |
| Push Image to ECR | Pushes the tagged image to ECR |
| Configure EKS | Updates kubeconfig |
| Verify Kubernetes Connection | Checks Kubernetes access |
| Deploy to EKS | Applies Kubernetes resources and updates the Deployment image |
| Verify Deployment | Checks rollout and Pods |

The final pipeline applied the namespace, ConfigMap, Deployment and Service, then updated the Deployment image. It did not apply the skeleton Secret manifest. The post section removed temporary ECR authentication files.

## 10. Successful deployment: Jenkins build #12

| Item | Result |
|---|---|
| Jenkins job | `LLMOps-Windows-EKS-CICD` |
| Build | `#12` |
| Result | `SUCCESS` |
| Git commit | `9a1523733427b624d200f49208c17ef70804f230` |
| Commit message | `Fix ECR authentication for Windows Jenkins` |
| Automated tests | `166 passed in 2.73s` |
| ECR image tag | `build-12` |
| Namespace | `llmops` |
| Deployment | `llmops-app` |
| Service | `llmops-service` |

The Jenkins console output confirmed that all pipeline stages completed successfully.

The application Pod was:

```text
llmops-app-6f5cff8cd7-52kxw
```

It reported `READY 1/1`, `STATUS Running`, and `RESTARTS 0`.

The Service was `llmops-service`, type `ClusterIP`, port `80/TCP`. The rollout completed with:

```text
deployment "llmops-app" successfully rolled out
```

The deployed image digest was:

```text
sha256:076e8667112baa2c9b83c90450aa6547cc9af6aa367358b6037332085dd10b56
```

## 11. Application health test

Because the Service was ClusterIP, a local port-forward was used.

In one CMD window:

```cmd
kubectl port-forward service/llmops-service 8082:80 -n llmops
```

Keep it running. In a second CMD window:

```cmd
curl http://localhost:8082/health
```

The actual response after build #12 was:

```json
{"status":"ok"}
```

This confirmed that the deployed application's health endpoint responded successfully. Stop port-forwarding with `Ctrl + C` after testing.

## 12. AWS cleanup after the demonstration

The cluster and image repository were created for the demonstration. After verifying the application, they were deleted to avoid ongoing infrastructure and ECR storage charges.

> **Destructive operations:** Confirm the AWS account, region and resource names before deleting resources. The original cluster and repository have already been deleted.

### 12.1 Verify the AWS identity

```cmd
set AWS_PROFILE=jenkins-eks
aws sts get-caller-identity --no-cli-pager
```

The command returned an assumed-role session for `JenkinsEKSDeploymentRole` in the intended account.

### 12.2 Delete the EKS cluster

```cmd
eksctl delete cluster --name llmops-eks-cluster --region eu-north-1 --wait
```

The command completed with:

```text
[✔] all cluster resources were deleted
```

This removed the EKS control plane, managed nodegroup and `eksctl`-managed cluster infrastructure.

Verify:

```cmd
aws eks list-clusters --region eu-north-1 --no-cli-pager
```

The verified result was:

```json
{
    "clusters": []
}
```

### 12.3 Delete the ECR repository

The repository and images were no longer required. An initial CLI deletion failed because the assumed Jenkins role lacked `ecr:DeleteRepository`. The repository was subsequently deleted using an authorized console/account context.

Verify:

```cmd
aws ecr describe-repositories --region eu-north-1 --no-cli-pager
```

The verified result was:

```json
{
    "repositories": []
}
```

This removed the repository, tagged images and untagged image artifacts.

### 12.4 Check for remaining regional resources

These checks were performed in `eu-north-1`.

**Running or stopped EC2 instances:**

```cmd
aws ec2 describe-instances --region eu-north-1 --filters Name=instance-state-name,Values=running,stopped --query "Reservations[].Instances[].{ID:InstanceId,Type:InstanceType,State:State.Name}" --output table
```

No matching instances were returned.

**EBS volumes:**

```cmd
aws ec2 describe-volumes --region eu-north-1 --output table
```

Empty result.

**NAT Gateways:**

```cmd
aws ec2 describe-nat-gateways --region eu-north-1 --output table
```

Empty result.

**Load balancers:**

```cmd
aws elbv2 describe-load-balancers --region eu-north-1 --output table
```

Empty result.

**Elastic IP addresses:**

```cmd
aws ec2 describe-addresses --region eu-north-1 --output table
```

Empty result.

**EBS snapshots owned by the account:**

```cmd
aws ec2 describe-snapshots --owner-ids self --region eu-north-1 --output table
```

Empty result.

### 12.5 CloudWatch log groups

The AWS CLI attempt to list log groups failed because the assumed Jenkins role did not have `logs:DescribeLogGroups`.

The CloudWatch Console was checked instead: **CloudWatch → Logs → Log management → Log groups**, with region set to Europe (Stockholm).

The console showed:

```text
Log groups (0)
There are no log groups.
```

No CloudWatch log groups were present in the selected region at the time of the check.

### 12.6 Cleanup verification summary

| Resource | Observed result in `eu-north-1` |
|---|---|
| EKS cluster | Deleted; cluster list empty |
| EKS managed nodegroup | Deleted with the cluster |
| ECR repository | Deleted; repository list empty |
| Running/stopped EC2 instances | No matching instances |
| EBS volumes | None returned |
| NAT Gateways | None returned |
| Load balancers | None returned |
| Elastic IP addresses | None returned |
| EBS snapshots owned by account | None returned |
| CloudWatch log groups | Console showed zero log groups |

**Scope limitation:** These checks cover `eu-north-1` and the listed resource types only. They do not prove that the entire AWS account has zero billable resources. Review all other AWS regions and account-level services in AWS Billing and Cost Explorer. Charges already incurred, data transfer, taxes or other usage may still appear on a bill after resources are deleted.

## 13. IAM resources retained

The cleanup focused on deployed infrastructure and ECR image storage. The IAM Roles Anywhere configuration was intentionally retained for possible future use:

- IAM role `JenkinsEKSDeploymentRole`
- IAM Roles Anywhere trust anchor
- IAM Roles Anywhere profile
- Local signing helper and certificate configuration

IAM configuration is not running compute infrastructure, but unused IAM roles, policies, trust anchors and profiles should still be reviewed. Remove them if the workflow is permanently retired and they are no longer needed.

The Jenkins role lacked permission to delete the ECR repository and list CloudWatch log groups. This demonstrates that successful AWS authentication does not grant unrestricted authorization.

## 14. Troubleshooting

### Jenkins works in a user CMD but fails in a Jenkins job

**Cause:** Jenkins runs as LocalSystem and has a separate Windows profile.

**Check:** AWS config, signing helper path, certificate permissions, Docker configuration, executable PATH, environment variables and kubeconfig access.

### Docker login fails under LocalSystem

**Observed error:**

```text
The stub received bad data.
```

**Resolution:** The final pipeline created a temporary Docker authentication configuration for ECR and ran Docker with that configuration. Temporary files were removed after the job.

### AWS CLI returns AccessDenied

**Cause:** The assumed role is authenticated but does not have the required identity-based permission.

Examples encountered during cleanup:

```text
ecr:DeleteRepository
logs:DescribeLogGroups
```

**Resolution:** Use an authorized administrator identity or update the role policy with only the permissions required. Do not assume that `get-caller-identity` proves every AWS operation is allowed.

### Jenkins can describe EKS but cannot deploy

**Cause:** AWS IAM authentication and Kubernetes authorization are separate.

**Check:** EKS access entry, associated EKS access policy or Kubernetes RBAC permissions, namespace access and kubeconfig used by the Jenkins service account.

### Rollout succeeds but application does not respond

**Check:** Pod readiness, restart count, container logs, Deployment and Service selectors, Service port/target port, and the health endpoint through port-forwarding.

## 15. Security checklist

- [ ] Never commit API keys, passwords, private keys or certificate material.
- [ ] Keep the Root CA private key away from Jenkins.
- [ ] Protect the Jenkins client private key using Windows ACLs.
- [ ] Use IAM Roles Anywhere temporary credentials instead of long-lived AWS access keys.
- [ ] Apply least-privilege IAM permissions.
- [ ] Grant Jenkins only the Kubernetes permissions needed for deployment.
- [ ] Keep API keys out of Docker images and ConfigMaps.
- [ ] Do not apply placeholder Secret manifests over real secrets.
- [ ] Remove temporary ECR authentication files after the pipeline.
- [ ] Restrict the EKS API endpoint to trusted network ranges.
- [ ] Use ClusterIP unless external access is required.
- [ ] Delete temporary cloud infrastructure after demonstrations.
- [ ] Review AWS Billing and Cost Explorer after cleanup.

## 16. Final outcome

The Jenkins-to-EKS deployment demonstration was completed successfully. Jenkins build **#12** passed all pipeline stages and all **166 automated tests**. Jenkins built the Docker image, pushed it to ECR, deployed it to EKS and verified the Kubernetes rollout.

The application Pod reached `Running` with readiness `1/1`, and the health endpoint returned:

```json
{"status":"ok"}
```

After testing, the EKS cluster and ECR repository were deleted. The regional checks listed in this guide found no EC2 instances, EBS volumes, NAT Gateways, load balancers, Elastic IP addresses or owned EBS snapshots in `eu-north-1`. The CloudWatch console showed zero log groups in that region.

This documents the deployment and cleanup lifecycle of the demonstration. It does not certify that the entire AWS account has zero charges; other regions, services and already-incurred usage must be checked separately.
