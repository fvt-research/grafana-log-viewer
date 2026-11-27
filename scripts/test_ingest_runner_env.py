import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class IngestRunnerEnvironmentTest(unittest.TestCase):
    def test_environment_and_certificate_mounts(self):
        repository = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docker = root / "docker"
            docker.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            docker.chmod(0o755)
            bundle = root / "ca bundle.pem"
            bundle.touch()
            env = os.environ.copy()
            for name in (
                "AWS_S3_TLS_INSECURE",
                "AWS_CA_BUNDLE",
                "AWS_S3_CA_BUNDLE",
                "REQUESTS_CA_BUNDLE",
                "SSL_CERT_FILE",
                "CURL_CA_BUNDLE",
            ):
                env.pop(name, None)
            env.update(
                HOME=directory,
                PATH=f"{directory}{os.pathsep}{os.defpath}",
                ROOT_DIR=directory,
                STATE_DIR=directory,
                ENV_FILE=str(root / "missing.env"),
                AWS_CA_BUNDLE=str(bundle),
                AWS_S3_TLS_INSECURE="1",
                SSL_CERT_FILE=str(bundle),
            )
            for script in ("run_d65_ingest.sh", "run_b3sr_ingest.sh"):
                with self.subTest(script=script):
                    result = subprocess.run(
                        ["bash", str(repository / "deploy/bin" / script)],
                        env=env,
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    args = result.stdout.splitlines()
                    passed = [
                        args[i + 1] for i, arg in enumerate(args) if arg == "-e"
                    ]
                    mounts = [
                        args[i + 1] for i, arg in enumerate(args) if arg == "-v"
                    ]
                    self.assertIn("AWS_CA_BUNDLE", passed)
                    self.assertIn("AWS_S3_TLS_INSECURE", passed)
                    self.assertIn("SSL_CERT_FILE", passed)
                    self.assertNotIn("AWS_S3_CA_BUNDLE", passed)
                    self.assertIn(f"{bundle}:{bundle}:ro", mounts)
                    self.assertNotIn(f"AWS_CA_BUNDLE={bundle}", passed)


if __name__ == "__main__":
    unittest.main()
