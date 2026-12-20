"""Best-effort CloudWatch metrics: registered-client ceiling, tool error spikes, and digest send failures."""

import logging

import boto3
from botocore.exceptions import BotoCoreError, ClientError

_log = logging.getLogger(__name__)
_cloudwatch = None


def _put_count(metric_name: str, count: int, failure_note: str) -> None:
    global _cloudwatch
    try:
        if _cloudwatch is None:
            _cloudwatch = boto3.client("cloudwatch", region_name="us-east-1")
        _cloudwatch.put_metric_data(
            Namespace="ChurningMCP",
            MetricData=[{"MetricName": metric_name, "Value": count, "Unit": "Count"}],
        )
    except (BotoCoreError, ClientError):
        _log.warning(failure_note)


def publish_registered_clients(count: int) -> None:
    """Best effort: an AWS outage must not prevent connector registration."""
    _put_count("RegisteredClients", count, "Could not publish registered-client count to CloudWatch")


def publish_tool_errors(count: int = 1) -> None:
    """Best effort: CloudWatch outage must not affect tool responses."""
    _put_count("ToolErrorSpikes", count, "Could not publish tool-error spike to CloudWatch")


def publish_digest_failures(count: int) -> None:
    """Best effort: the digest run already exits non-zero; this makes the failure reach the alarm."""
    _put_count("DigestFailures", count, "Could not publish digest failure count to CloudWatch")
