"""Deployment-system tooling for the DeployAgent.

In production replace the stub bodies with real calls to your CI/CD
platform (e.g. ArgoCD, Spinnaker, GitHub Actions, Kubernetes).
"""

from strands import tool


@tool
def get_recent_deployments(service: str, limit: int = 5) -> str:
    """Retrieve the most recent deployments for a service.

    Args:
        service: Name of the service to query.
        limit: Maximum number of deployments to return.

    Returns:
        Recent deployment records as a formatted string.
    """
    # --- Stub: replace with real ArgoCD / CD system API call ---
    return (
        f"[deployments] service={service} last={limit} | "
        f"[0] v2.4.1 deployed 18m ago by alice@example.com (PR #883 - 'Refactor order processing'), "
        f"[1] v2.4.0 deployed 3d ago by bob@example.com (PR #871 - 'Add payment retry logic'), "
        f"[2] v2.3.9 deployed 7d ago by carol@example.com (PR #860 - 'Dependency upgrades')"
    )


@tool
def check_deploy_status(service: str, version: str) -> str:
    """Check the rollout status and health of a specific deployment.

    Args:
        service: Name of the service.
        version: Version/tag to inspect.

    Returns:
        Deployment status and pod health as a formatted string.
    """
    # --- Stub: replace with real kubectl / ArgoCD status check ---
    return (
        f"[deploy-status] service={service} version={version} | "
        f"status=Progressing pods_ready=6/10 "
        f"crashloop_pods=2 restart_count=14 "
        f"last_error='OOMKilled'"
    )
