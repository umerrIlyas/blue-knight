"""RFC 7396 JSON Merge Patch.

Rules:
- A ``null`` value in the patch *deletes* the corresponding key from the target.
- Nested objects are merged recursively.
- Arrays and scalars replace the target value wholesale (arrays are never merged
  element-wise).
"""
from __future__ import annotations

from typing import Any


def merge_patch(target: Any, patch: Any) -> Any:
    if not isinstance(patch, dict):
        # A non-object patch replaces the target entirely.
        return patch

    result: dict[str, Any] = dict(target) if isinstance(target, dict) else {}
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = merge_patch(result.get(key), value)
    return result
