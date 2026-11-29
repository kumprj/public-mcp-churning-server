"""CloudWatch metric for the persistent OAuth client-registration ceiling."""

import logging

import boto3
from botocore.exceptions import BotoCoreError, ClientError

_log = logging.getLogger(__name__)
_cloudwatch = None


def publish_registered_clients(count: int) -> None:
    """Best effort: an AWS outage must not prevent connector registration."""
    global _cloudwatch
    try:
        if _cloudwatch is None:
            _cloudwatch = boto3.client("cloudwatch", region_name="us-east-1")
        _cloudwatch.put_metric_data(
            Namespace="ChurningMCP",
            MetricData=[{"MetricName": "RegisteredClients", "Value": count, "Unit": "Count"}],
        )
    except (BotoCoreError, ClientError):
        _log.warning("Could not publish registered-client count to CloudWatch")
