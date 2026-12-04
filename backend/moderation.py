
def report_content(content_id, content_type, reason, reports):
    report = {
        "report_id": len(reports) + 1,
        "content_id": content_id,
        "content_type": content_type,
        "reason": reason,
        "status": "pending"
    }

    reports.append(report)
    return report


def check_report_count(content_id, reports):
    count = 0

    for report in reports:
        if report["content_id"] == content_id:
            count += 1

    return count >= 3


def manage_report(report_id, action, reports):
    for report in reports:
        if report["report_id"] == report_id:

            if action == "approve":
                report["status"] = "approved"

            elif action == "reject":
                report["status"] = "rejected"

            else:
                return "Invalid action"

            return report

    return "Report not found"


if __name__ == "__main__":

    reports = []

    print("SUBMITTING REPORTS:")

    report_content(101, "doubt", "Incorrect information", reports)
    report_content(101, "doubt", "Spam content", reports)
    report_content(101, "doubt", "Inappropriate content", reports)

    print(reports)

    print("\nCHECKING REPORT COUNT:")

    if check_report_count(101, reports):
        print("Content should be hidden")
    else:
        print("Content is visible")

    print("\nADMIN REVIEW:")

    print(manage_report(1, "approve", reports))
