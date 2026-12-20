import hashlib
import pathlib

import copy_s3
import pytest


def etag(data):
    return f'"{hashlib.md5(data, usedforsecurity=False).hexdigest()}"'


class FakeS3:
    def __init__(self, files):
        self.files = files  # key -> bytes
        self.downloads = []

    def get_paginator(self, _):
        files = self.files

        class Pages:
            def paginate(self, **_kw):
                yield {"Contents": [{"Key": k, "Size": len(v), "ETag": etag(v)} for k, v in files.items()]}
                yield {}

        return Pages()

    def download_file(self, _bucket, key, dest):
        self.downloads.append(key)
        pathlib.Path(dest).write_bytes(self.files[key])


class FakeSpark:
    """Records the rows that would be appended to the log table."""

    def __init__(self):
        self.rows = []

    def sql(self, statement):
        assert "ingest_run_log" in statement

    def createDataFrame(self, rows, schema):  # noqa: N802
        spark = self

        class Writer:
            def mode(self, _):
                return self

            def saveAsTable(self, _):  # noqa: N802
                spark.rows.extend(rows)

        class Frame:
            write = Writer()

        return Frame()


@pytest.fixture
def env(tmp_path):
    return FakeS3({"pulse/a.csv": b"one", "pulse/b.csv": b"twotwo"}), FakeSpark(), tmp_path


def go(env):
    s3, spark, volume = env
    return copy_s3.run(spark, s3, "bkt", "pulse/", volume)


def test_first_run_copies_everything_and_logs_it(env):
    counts = go(env)
    assert (env[2] / "pulse/b.csv").read_bytes() == b"twotwo"
    assert counts == {"copied": 2, "skipped": 0, "changed": 0, "bytes": 9}
    row = env[1].rows[0]
    assert row[3] == "success"
    assert row[4:8] == (2, 0, 0, 9)


def test_second_run_copies_nothing(env):
    go(env)
    env[0].downloads.clear()
    counts = go(env)
    assert env[0].downloads == []
    assert counts["copied"] == 0
    assert counts["skipped"] == 2
    assert len(env[1].rows) == 2


def test_new_file_is_the_only_one_copied(env):
    go(env)
    env[0].files["pulse/c.csv"] = b"three"
    env[0].downloads.clear()
    assert go(env)["copied"] == 1
    assert env[0].downloads == ["pulse/c.csv"]


def test_changed_file_is_logged_and_not_overwritten(env):
    go(env)
    env[0].files["pulse/a.csv"] = b"ONE"
    counts = go(env)
    assert counts["changed"] == 1
    assert (env[2] / "pulse/a.csv").read_bytes() == b"one"


def test_multipart_etag_falls_back_to_size(tmp_path):
    local = tmp_path / "f.csv"
    local.write_bytes(b"abc")
    assert copy_s3.same_content({"ETag": '"x-2"', "Size": 3}, local)
    assert not copy_s3.same_content({"ETag": '"x-2"', "Size": 4}, local)


def test_a_failed_run_is_logged_and_raised(env):
    def boom(*_a, **_k):
        raise RuntimeError("s3 down")

    env[0].download_file = boom
    with pytest.raises(RuntimeError):
        go(env)
    assert env[1].rows[0][3] == "failed"
    assert "s3 down" in env[1].rows[0][8]


def test_folder_markers_are_ignored(env):
    env[0].files["pulse/"] = b""
    assert go(env)["copied"] == 2
