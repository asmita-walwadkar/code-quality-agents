from typing import List, Tuple

from app.schemas import DeploymentStep


def _docker_steps(service_name: str, port: int) -> List[DeploymentStep]:
    return [
        DeploymentStep(order=1, title="Build image", description="Build container image with immutable tag.", command=f"docker build -t {service_name}:latest ."),
        DeploymentStep(order=2, title="Run container", description="Start container with configured port mapping.", command=f"docker run -d -p {port}:{port} --name {service_name} {service_name}:latest"),
        DeploymentStep(order=3, title="Health check", description="Validate root endpoint and service readiness.", command=f"curl http://localhost:{port}/"),
    ]


def _kubernetes_steps(service_name: str, port: int, replicas: int) -> List[DeploymentStep]:
    return [
        DeploymentStep(order=1, title="Create deployment manifest", description="Define deployment with resource limits and probes.", command=f"kubectl create deployment {service_name} --image={service_name}:latest --dry-run=client -o yaml > deployment.yaml"),
        DeploymentStep(order=2, title="Set replicas and port", description="Configure desired replicas and container port.", command=f"kubectl scale deployment/{service_name} --replicas={replicas}"),
        DeploymentStep(order=3, title="Expose service", description="Expose deployment for internal/external traffic.", command=f"kubectl expose deployment {service_name} --type=ClusterIP --port={port}"),
        DeploymentStep(order=4, title="Verify rollout", description="Check rollout status before traffic shift.", command=f"kubectl rollout status deployment/{service_name}"),
    ]


def _vm_steps(service_name: str, port: int) -> List[DeploymentStep]:
    return [
        DeploymentStep(order=1, title="Install dependencies", description="Install Python dependencies in target VM.", command="pip install -r requirements.txt"),
        DeploymentStep(order=2, title="Start process", description="Run service with process manager.", command=f"uvicorn main:app --host 0.0.0.0 --port {port}"),
        DeploymentStep(order=3, title="Configure reverse proxy", description="Route external traffic through Nginx/Apache.", command="sudo systemctl reload nginx"),
    ]


def build_deployment_plan(
    environment: str,
    platform: str,
    service_name: str,
    port: int,
    replicas: int,
    include_ci: bool,
) -> Tuple[List[str], List[DeploymentStep], List[str], List[str], str]:
    platform_key = platform.lower()

    if platform_key == "docker":
        artifacts = ["Dockerfile", ".dockerignore", "env file (.env)"]
        steps = _docker_steps(service_name, port)
    elif platform_key == "kubernetes":
        artifacts = ["deployment.yaml", "service.yaml", "configmap/secret manifests"]
        steps = _kubernetes_steps(service_name, port, replicas)
    else:
        artifacts = ["systemd service file", "nginx config", "env file (.env)"]
        steps = _vm_steps(service_name, port)

    if include_ci:
        artifacts.append("CI pipeline config (build-test-deploy)")

    security_checks = [
        "Use environment secrets manager; avoid hard-coded credentials.",
        "Run image/dependency vulnerability scan before deploy.",
        "Enable HTTPS and restrict network ingress rules.",
        "Add health/readiness probes and alerting for failures.",
    ]

    rollback_plan = [
        "Keep previous artifact/image tag for instant rollback.",
        "Use blue-green or rolling rollback on failed health checks.",
        "Document data migration backward-compatibility before release.",
    ]

    summary = (
        f"Deployment plan prepared for {environment} using {platform_key}. "
        f"Includes {len(steps)} execution steps and {len(security_checks)} security checks."
    )

    return artifacts, steps, security_checks, rollback_plan, summary
