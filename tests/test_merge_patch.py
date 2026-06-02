"""RFC 7396 corner cases (§8.1)."""
from app.core.merge_patch import merge_patch


def test_scalar_add_and_replace():
    assert merge_patch({}, {"min_revenue": 5}) == {"min_revenue": 5}
    assert merge_patch({"min_revenue": 5}, {"min_revenue": 9}) == {"min_revenue": 9}


def test_null_deletes_field():
    assert merge_patch({"industry": "tech", "x": 1}, {"industry": None}) == {"x": 1}
    # Deleting an absent key is a no-op.
    assert merge_patch({"x": 1}, {"industry": None}) == {"x": 1}


def test_arrays_replace_wholesale():
    assert merge_patch({"countries": ["US"]}, {"countries": ["UK", "FR"]}) == {
        "countries": ["UK", "FR"]
    }


def test_nested_objects_merge_recursively():
    target = {"revenue": {"min": 1, "max": 10}, "keep": True}
    patch = {"revenue": {"max": 20}}
    assert merge_patch(target, patch) == {"revenue": {"min": 1, "max": 20}, "keep": True}


def test_patch_does_not_mutate_target():
    target = {"a": 1}
    merge_patch(target, {"a": 2, "b": 3})
    assert target == {"a": 1}
