"""Invoke MergeLens's offline advisory workflow."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from mergelens.agents.advisory import VerificationRequest, run_advisory
from mergelens.bench.collection import CollectionError
from mergelens.runner import SandboxError


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--stored-data", type=Path, required=True)
    parser.add_argument("--analysis-fixture", action="append", default=[])
    parser.add_argument("--verify-checkout", type=Path)
    parser.add_argument("--verify-image")
    parser.add_argument("--verify-test", action="append", default=[])
    args = parser.parse_args()
    verification = None
    if args.verify_checkout or args.verify_image or args.verify_test:
        if not (args.verify_checkout and args.verify_image and args.verify_test):
            parser.error("Verification requires --verify-checkout, --verify-image and at least one --verify-test")
    try:
        if args.verify_checkout:
            verification = VerificationRequest(args.verify_checkout, args.verify_image, tuple(args.verify_test))
        report = run_advisory(args.repo, args.base, args.head, stored_data=args.stored_data,
                              analysis_fixtures=tuple(args.analysis_fixture), verification=verification)
    except ModuleNotFoundError as error:
        if error.name != "langgraph":
            raise
        parser.error("Install the locked advisory dependencies using docs/advisory.md")
    except (CollectionError, SandboxError, ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(asdict(report), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
