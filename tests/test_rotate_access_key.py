import json
import subprocess

import pytest
import rotate_access_key as rotate


@pytest.fixture
def aws(monkeypatch):
    state = {"keys": [{"AccessKeyId": "OLD1"}], "calls": [], "secrets": {}}

    def run(cmd, **kwargs):
        state["calls"].append(cmd)
        if cmd[:3] == ["databricks", "secrets", "put-secret"]:
            state["secrets"][cmd[4]] = kwargs["input"]
            out = ""
        elif "list-access-keys" in cmd:
            out = json.dumps({"AccessKeyMetadata": state["keys"]})
        elif "create-access-key" in cmd:
            out = json.dumps({"AccessKey": {"AccessKeyId": "NEW", "SecretAccessKey": "s3cret"}})
        else:
            out = ""
        return subprocess.CompletedProcess(cmd, 0, stdout=out)

    monkeypatch.setattr(rotate.subprocess, "run", lambda cmd, **kw: run(list(cmd), **kw))
    return state


def test_writes_the_new_key_before_deleting_the_old_ones(aws):
    rotate.main()
    assert aws["secrets"] == {"key_id": "NEW", "secret": "s3cret"}
    ops = [c[2] for c in aws["calls"]]
    assert ops == ["list-access-keys", "create-access-key", "put-secret", "put-secret", "delete-access-key"]
    assert aws["calls"][-1][-1] == "OLD1"


def test_the_secret_never_appears_on_a_command_line(aws):
    rotate.main()
    assert not any("s3cret" in arg for call in aws["calls"] for arg in call)


def test_refuses_when_the_user_already_has_the_maximum_keys(aws):
    aws["keys"] = [{"AccessKeyId": f"K{i}"} for i in range(rotate.MAX_KEYS)]
    with pytest.raises(SystemExit, match="delete one first"):
        rotate.main()
    assert not any("create-access-key" in c for c in aws["calls"])
