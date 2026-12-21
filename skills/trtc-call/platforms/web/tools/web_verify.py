"""Static evidence only. Build and actual media checks are separate."""
from web_probe import main
from web_audit import audit


def verify(root):
    result = audit(root)
    if "hits" not in result:
        return result
    issues = result["issues"]
    if result["hits"]["local_identity"] and not result["hits"]["local_notice"]:
        issues.append("missing_local_test_notice")
    if result["kit"] not in result["installed"]:
        issues.append("missing_dependency")
    for key in ("mount", "init", "exit", "dial", "recipients"):
        if not result["hits"][key]:
            issues.append("missing_" + key)
    result.update(status="review" if issues else "static_ok",
                  build="not_run" if "build" in result["scripts"] else "missing_script",
                  media="unverified")
    return result


if __name__ == "__main__":
    main(verify)
