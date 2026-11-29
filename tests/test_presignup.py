"""Runs the pre-signup Lambda exactly as inlined in infra/cognito.yaml, against a fake Cognito client."""

import sys
import textwrap
import types
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).resolve().parents[1] / "infra" / "cognito.yaml"
POOL = "us-east-1_TestPool"


def lambda_source() -> str:
    lines = TEMPLATE.read_text().splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "ZipFile: |") + 1
    indent = len(lines[start]) - len(lines[start].lstrip())
    body = []
    for line in lines[start:]:
        if line.strip() and len(line) - len(line.lstrip()) < indent:
            break
        body.append(line)
    return textwrap.dedent("\n".join(body)).strip() + "\n"


class FakeCognito:
    def __init__(self, users):
        self.users, self.links, self.filters = users, [], []

    def list_users(self, UserPoolId, Filter, Limit):  # noqa: N803 - boto3 keyword names
        assert UserPoolId == POOL
        self.filters.append(Filter)
        email = Filter.split('"', 1)[1].rsplit('"', 1)[0]
        return {"Users": [u for u in self.users if attr(u, "email") == email]}

    def admin_link_provider_for_user(self, **kwargs):
        self.links.append(kwargs)


def attr(user, name):
    return next((a["Value"] for a in user["Attributes"] if a["Name"] == name), None)


def user(username, status, email="alice@example.com", verified="true"):
    attributes = [{"Name": "email", "Value": email}, {"Name": "email_verified", "Value": verified}]
    return {"Username": username, "UserStatus": status, "Attributes": attributes}


@pytest.fixture
def run(monkeypatch):
    def run(users, event):
        fake = FakeCognito(users)
        monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=lambda name: fake))
        namespace = {}
        exec(compile(lambda_source(), "index.py", "exec"), namespace)
        return namespace["handler"](event, None), fake

    return run


def event(source, user_name, email="Alice@Example.com", verified="true"):
    return {
        "triggerSource": source,
        "userPoolId": POOL,
        "userName": user_name,
        "request": {"userAttributes": {"email": email, "email_verified": verified}},
        "response": {"autoConfirmUser": False, "autoVerifyEmail": False, "autoVerifyPhone": False},
    }


def test_inline_code_fits_cloudformation_zipfile_limit():
    assert len(lambda_source().encode()) < 4096


def test_google_login_links_to_verified_password_account(run):
    google = event("PreSignUp_ExternalProvider", "google_1234567890")
    result, fake = run([user("native-uuid", "CONFIRMED")], google)
    assert result is google
    assert fake.links == [
        {
            "UserPoolId": POOL,
            "DestinationUser": {"ProviderName": "Cognito", "ProviderAttributeValue": "native-uuid"},
            "SourceUser": {
                "ProviderName": "Google",
                "ProviderAttributeName": "Cognito_Subject",
                "ProviderAttributeValue": "1234567890",
            },
        }
    ]
    assert fake.filters == ['email = "alice@example.com"']


@pytest.mark.parametrize(
    ("users", "verified"),
    [
        ([], "true"),  # no password account: Google user is created on its own
        ([user("native-uuid", "UNCONFIRMED", verified="false")], "true"),  # unproven password account
        ([user("native-uuid", "CONFIRMED", verified="false")], "true"),
        ([user("native-uuid", "CONFIRMED")], "false"),  # unverified Google email
    ],
)
def test_no_link_without_both_emails_verified(run, users, verified):
    _, fake = run(users, event("PreSignUp_ExternalProvider", "google_1", verified=verified))
    assert fake.links == []


def test_unknown_provider_is_not_linked(run):
    _, fake = run([user("native-uuid", "CONFIRMED")], event("PreSignUp_ExternalProvider", "facebook_1"))
    assert fake.links == []


def test_password_signup_blocked_when_google_owns_the_email(run):
    with pytest.raises(Exception, match="Continue with Google"):
        run([user("google_1", "EXTERNAL_PROVIDER")], event("PreSignUp_SignUp", "new-uuid"))


def test_password_signup_allowed_otherwise(run):
    signup = event("PreSignUp_SignUp", "new-uuid")
    result, fake = run([], signup)
    assert result is signup and fake.links == []


def test_email_filter_is_quoted(run):
    _, fake = run([], event("PreSignUp_SignUp", "x", email='a"b\\c@example.com'))
    assert fake.filters == ['email = "a\\"b\\\\c@example.com"']


@pytest.fixture
def closed(monkeypatch):
    monkeypatch.setenv("SIGNUPS_OPEN", "false")


def test_closed_signups_refuse_new_password_accounts(run, closed):
    with pytest.raises(Exception, match="Sign-ups are closed"):
        run([], event("PreSignUp_SignUp", "new-uuid"))


def test_closed_signups_refuse_new_google_accounts(run, closed):
    with pytest.raises(Exception, match="Sign-ups are closed"):
        run([], event("PreSignUp_ExternalProvider", "google_1"))
    with pytest.raises(Exception, match="Sign-ups are closed"):
        run([user("native-uuid", "CONFIRMED")], event("PreSignUp_ExternalProvider", "google_1", verified="false"))


def test_closed_signups_still_link_existing_accounts(run, closed):
    google = event("PreSignUp_ExternalProvider", "google_1")
    result, fake = run([user("native-uuid", "CONFIRMED")], google)
    assert result is google and len(fake.links) == 1


def test_closed_signups_allow_admin_created_users(run, closed):
    admin = event("PreSignUp_AdminCreateUser", "new-uuid")
    assert run([], admin)[0] is admin


def test_signups_open_by_default(run, monkeypatch):
    monkeypatch.delenv("SIGNUPS_OPEN", raising=False)
    signup = event("PreSignUp_SignUp", "new-uuid")
    assert run([], signup)[0] is signup
