"""Client-count telemetry never exposes registration details."""

from public_mcp import metrics


def test_registered_client_metric(monkeypatch):
    calls = []

    class CloudWatch:
        def put_metric_data(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(metrics, "_cloudwatch", CloudWatch())
    metrics.publish_registered_clients(4000)
    assert calls == [
        {
            "Namespace": "ChurningMCP",
            "MetricData": [{"MetricName": "RegisteredClients", "Value": 4000, "Unit": "Count"}],
        }
    ]
    metrics.publish_tool_errors(2)
    assert calls[-1] == {
        "Namespace": "ChurningMCP",
        "MetricData": [{"MetricName": "ToolErrorSpikes", "Value": 2, "Unit": "Count"}],
    }


def test_digest_failure_metric(monkeypatch):
    calls = []

    class CloudWatch:
        def put_metric_data(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(metrics, "_cloudwatch", CloudWatch())
    metrics.publish_digest_failures(3)
    assert calls == [
        {
            "Namespace": "ChurningMCP",
            "MetricData": [{"MetricName": "DigestFailures", "Value": 3, "Unit": "Count"}],
        }
    ]
