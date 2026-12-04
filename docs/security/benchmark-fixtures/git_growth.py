"""Measure Git's packing of synthetic record shapes; these blobs are not Ghostable records."""

import base64
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile

VALUES = 1000
DEVICES = 50
EDITS_PER_ROUND = 100
EDIT_ROUNDS = 5


def fixture_text(rng, length):
    return base64.b64encode(rng.randbytes(length)).decode("ascii")


def write_record(directory, stem, body):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{stem}.json").write_text(json.dumps(body, indent=2) + "\n")


def populate(repo, round_number, hybrid, suite_changed):
    rng = random.Random(8430 + round_number)
    root = repo / ".ghostable"
    env = root / "environments" / "benchmark"
    boundary = round_number in (0, EDIT_ROUNDS + 1)
    key_generation = 1 if round_number <= EDIT_ROUNDS else 2
    signature_size = 3373 if hybrid else 64
    fingerprint = f"synthetic-key-generation-{key_generation}"
    if boundary:
        write_record(env, "key", {
            "version": key_generation,
            "fingerprint": fingerprint,
            "encryptedCiphertext": fixture_text(rng, 48),
        })
        for device in range(DEVICES):
            identity = f"device-{device:03}"
            if round_number == 0 or suite_changed:
                write_record(root / "devices", identity, {
                    "identity": identity,
                    "signingKey": fixture_text(rng, 1984 if hybrid else 32),
                    "encryptionKey": fixture_text(rng, 1216 if hybrid else 32),
                    "signature": fixture_text(rng, signature_size),
                })
            write_record(env / "access", identity, {
                "identity": identity,
                "fingerprint": fingerprint,
                "envelope": {
                    "recipient": identity if hybrid else fixture_text(rng, 32),
                    "encapsulation": fixture_text(rng, 1120 if hybrid else 32),
                    "nonce": "" if hybrid else fixture_text(rng, 24),
                    "ciphertext": fixture_text(rng, 48),
                    "signature": fixture_text(rng, signature_size),
                },
                "signature": fixture_text(rng, signature_size),
            })
    selected = range(VALUES) if boundary else range(
        (round_number - 1) * EDITS_PER_ROUND, round_number * EDITS_PER_ROUND
    )
    for index in selected:
        name = f"BENCHMARK_KEY_{index:04}"
        write_record(env / "values", name, {
            "key": name,
            "round": round_number,
            "secret": {
                "name": name,
                "generation": key_generation,
                "fingerprint": fingerprint,
                "ciphertext": fixture_text(rng, 80),
                "nonce": fixture_text(rng, 24),
                "hmac": fixture_text(rng, 32),
                "signature": fixture_text(rng, signature_size),
            },
        })


def git(repo, environment, *args):
    subprocess.run(
        ["git", "-C", str(repo), *args],
        env=environment,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def measure(parent, scenario):
    repo = parent / scenario
    repo.mkdir()
    environment = {
        **{name: value for name, value in os.environ.items() if not name.startswith("GIT_")},
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }
    git(repo, environment, "init", "-q", "-b", "main", "--template=")
    git(repo, environment, "config", "user.name", "Synthetic benchmark")
    git(repo, environment, "config", "user.email", "benchmark@example.invalid")
    git(repo, environment, "config", "maintenance.auto", "false")
    git(repo, environment, "config", "gc.auto", "0")
    for round_number in range(EDIT_ROUNDS + 2):
        hybrid = scenario == "always-hybrid" or (
            scenario == "migrate" and round_number == EDIT_ROUNDS + 1
        )
        suite_changed = scenario == "migrate" and round_number == EDIT_ROUNDS + 1
        populate(repo, round_number, hybrid, suite_changed)
        git(repo, environment, "add", ".ghostable")
        commit_time = f"2026-01-01T00:00:{round_number:02d}Z"
        environment["GIT_AUTHOR_DATE"] = commit_time
        environment["GIT_COMMITTER_DATE"] = commit_time
        git(repo, environment, "commit", "-qm", f"synthetic revision {round_number}")
    git(repo, environment, "repack", "-ad", "--threads=1")
    working_tree = sum(path.stat().st_size for path in (repo / ".ghostable").rglob("*.json"))
    packed = sum(path.stat().st_size for path in (repo / ".git" / "objects" / "pack").glob("*.pack"))
    print(f"{scenario:>14}: working tree {working_tree:,} B, pack payload {packed:,} B")


with tempfile.TemporaryDirectory(prefix="ghostable-pq-git-growth.") as directory:
    for scenario in ("always-legacy", "migrate", "always-hybrid"):
        measure(Path(directory), scenario)
