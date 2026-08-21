# RDIP production infrastructure (ECS/Fargate)

Sprint 1 item 2's production half: n8n self-hosted on ECS/Fargate, backed
by RDS PostgreSQL, fronted by an Application Load Balancer for webhook
ingress. These task definitions are templates — replace every
`ACCOUNT_ID` / `REGION` / `REPLACE_WITH_*` placeholder before applying.

## Topology

```
Internet
   |
   v
Application Load Balancer (ALB)
   |-- HTTPS :443 -> target group "rdip-backend" -> ECS service "rdip-backend" (Fargate, port 8000)
   |-- HTTPS :443, path /webhook/* -> target group "rdip-n8n" -> ECS service "rdip-n8n" (Fargate, port 5678)
   |
   v
RDS PostgreSQL (two logical databases: rswitch, n8n)
```

One ALB, two listener rules routing by host header or path prefix, so
webhook ingress (`/webhook/...`) reaches n8n while everything else reaches
the Django API. Both services sit in private subnets; only the ALB is
internet-facing.

## Prerequisites (create once, outside these task definitions)

1. VPC with public subnets (ALB) and private subnets (ECS tasks, RDS).
2. RDS PostgreSQL instance reachable from the ECS security group, with
   `rswitch` and `n8n` databases created (see `deploy/docker/postgres-init.sql`
   for the equivalent local setup) and `CREATE EXTENSION pg_trgm;` run on
   `rswitch`.
3. ECR repository `rdip-backend` (pushed to by the CI/CD pipeline —
   see `.github/workflows/ci.yml`).
4. Secrets in AWS Secrets Manager for every `secrets[].valueFrom` entry
   referenced in the task definitions.
5. IAM roles: `rdip-ecs-execution-role` (pull from ECR, read secrets, write
   logs) and per-service task roles.
6. CloudWatch log groups `/ecs/rdip-backend` and `/ecs/rdip-n8n`.
7. ALB with an HTTPS listener (ACM certificate) and two target groups:
   `rdip-backend` (port 8000, health check `/healthz/`) and `rdip-n8n`
   (port 5678, health check `/healthz`).

## Applying

```
aws ecs register-task-definition --cli-input-json file://deploy/ecs/backend-task-definition.json
aws ecs register-task-definition --cli-input-json file://deploy/ecs/n8n-task-definition.json

aws ecs create-service \
  --cluster rdip-prod \
  --service-name rdip-backend \
  --task-definition rdip-backend \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[SUBNET_IDS],securityGroups=[SG_ID],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=ALB_TARGET_GROUP_BACKEND_ARN,containerName=backend,containerPort=8000"

aws ecs create-service \
  --cluster rdip-prod \
  --service-name rdip-n8n \
  --task-definition rdip-n8n \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[SUBNET_IDS],securityGroups=[SG_ID],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=ALB_TARGET_GROUP_N8N_ARN,containerName=n8n,containerPort=5678"
```

n8n's execution/credential store lives in the shared RDS Postgres instance
(`DB_TYPE=postgresdb`), not the container filesystem, so execution history
survives task restarts/redeploys — matching the sprint acceptance
criterion.

CI/CD only automates `deploy-dev` (see `.github/workflows/ci.yml`);
promoting to this production service is a manual `aws ecs update-service
--force-new-deployment` once the image is verified in staging, per SRS
17.6.2 ("production deployments require a manual approval step").
