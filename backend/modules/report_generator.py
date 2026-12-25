import json


class ReportGenerator:
    def json_report(self, session):
        return json.dumps(session, ensure_ascii=False, indent=2)

    def markdown_report(self, session):
        lines = [
            "# PhishSentinel Session Report",
            "",
            f"- Session: `{session['session_id']}`",
            f"- Scenario: {session['scenario_title']}",
            f"- Difficulty: {session['difficulty']}",
            f"- Score: {session['score']['final_score']} / 100",
            f"- Band: {session['band'] or 'Incomplete'}",
            "",
            "## Response categories",
            "",
        ]
        for category, count in session["category_counts"].items():
            lines.append(f"- {category}: {count}")
        lines.extend(["", "## Penalty explanation", ""])
        if session["score"]["penalties"]:
            for penalty in session["score"]["penalties"]:
                lines.append(
                    f"- {penalty['event_id']}: {penalty['reason']} (-{penalty['deduction']})"
                )
        else:
            lines.append("- No penalties recorded.")
        lines.extend(["", "## Safer-response guidance", ""])
        for guidance in session["guidance"]:
            lines.append(f"- {guidance}")
        return "\n".join(lines) + "\n"
