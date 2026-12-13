"""Bind an exact reviewed payload and its additive migration to a verdict row."""

from hashlib import sha256
import json

import yaml

from .conditions import GraphError


_SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
SEPARATOR = b"--- # Criterion package v2 review and migration\n"


def digest(data):
    return sha256(data).hexdigest()


def read_review(path):
    original, marker, metadata = path.read_bytes().partition(SEPARATOR)
    if not marker:
        raise GraphError("an independent review receipt is required")
    try:
        payload, additions = (yaml.load(data, Loader=_SAFE_LOADER) for data in (original, metadata))
        if payload["schema_version"] != 1 or set(additions) != {
            "schema_version", "review", "fixed_context", "reporting_steps", "categories", "criteria", "difference",
            "validity_receipts",
        }:
            raise GraphError("the v2 migration must be additive")
        review = additions["review"]
        if review["verdict"] != "ok" or digest(original) != review["sha256"]:
            raise GraphError("the independent verdict must be ok and match the exact reviewed bytes")
        if review["evidence_file"] != review["run_id"] + ".json" or not review["run_id"].isalnum():
            raise GraphError("invalid independent evidence reference")
        evidence = json.loads((path.parent / "reviews" / review["evidence_file"]).read_bytes())
        row = evidence["rows"][path.stem]
        expected = {
            "verdict": "ok", "line": review["evidence_row"], "date": review["date"],
            "reviewed_sha256": review["sha256"], "migration_sha256": digest(metadata),
        }
        if evidence["run_id"] != review["run_id"] or any(row.get(key) != value for key, value in expected.items()):
            raise GraphError("independent evidence row or package bytes differ from the pinned review")
        for criterion, extra in zip(payload["criteria"], additions.pop("criteria"), strict=True):
            if set(extra) != {"purpose", "edition"}:
                raise GraphError("the v2 criterion migration may only add purpose and edition metadata")
            criterion["statement"]["purpose"] = extra["purpose"]
            criterion["edition"] = extra["edition"]
        difference = additions.pop("difference")
        if set(difference) != {"inside_confirms", "disputed_endpoints"}:
            raise GraphError("the v2 difference migration may only add band assertions")
        for index, receipt in additions.pop("validity_receipts").items():
            if type(index) is not int or not 0 <= index < len(payload["validity_conditions"]):
                raise GraphError("validity receipt index is outside the reviewed package")
            condition = payload["validity_conditions"][index]
            if "receipt" in condition:
                raise GraphError("cannot replace a reviewed validity receipt")
            condition["receipt"] = receipt
        payload["difference"].update(difference)
        unverified = row["unverified_excerpts"]
        if not isinstance(unverified, list) or any(not isinstance(ident, str) for ident in unverified):
            raise GraphError("invalid unverified excerpt roster")
        return payload | additions, unverified
    except (KeyError, IndexError, TypeError, AttributeError, OSError, ValueError, yaml.YAMLError) as error:
        if isinstance(error, GraphError):
            raise
        raise GraphError(f"invalid independent review receipt: {error}") from error
