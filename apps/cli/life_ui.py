"""Rich Terminal UI Layout and Formatting for RAJ OS Life Intelligence Subsystem."""

from typing import Any, Dict, List, Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from core.life.models import (
    Decision,
    LifeMorningBriefing,
    RetrospectiveReport,
    ScheduledTaskSlot,
    ScoredLifeTask,
    StreakAnalysis,
    WisdomItem,
)

console = Console()


def print_life_morning_briefing(briefing: LifeMorningBriefing) -> None:
    """Render morning executive briefing with cognitive energy, schedule, and habit checklists."""
    console.print(f"\n[bold cyan]☀️  RAJ OS EXECUTIVE MORNING BRIEFING — {briefing.date}[/bold cyan]\n")

    # 1. Cognitive Energy Profile Panel
    energy_text = Text()
    if briefing.greeting:
        energy_text.append(f"{briefing.greeting}\n\n", style="bold white")
    energy_text.append("Cognitive Energy Score: ", style="bold white")
    score_style = "bold green" if briefing.energy_score >= 75 else ("bold yellow" if briefing.energy_score >= 50 else "bold red")
    energy_text.append(f"{round(briefing.energy_score, 1)}%\n", style=score_style)
    if briefing.energy_summary:
        energy_text.append(f"{briefing.energy_summary}\n", style="dim cyan")
    if briefing.strategic_mission:
        energy_text.append(f"\nStrategic Mission: {briefing.strategic_mission}\n", style="bold yellow")
    if briefing.focus_areas:
        energy_text.append("Key Focus Areas: ", style="bold white")
        energy_text.append(f"{', '.join(briefing.focus_areas)}\n", style="cyan")

    console.print(Panel(energy_text, title="🧠 Cognitive Energy & Executive Pacing", border_style="cyan"))

    # 2. Priority Tasks Table
    t_tasks = Table(title="🎯 Priority Life Tasks for Today", border_style="bright_blue")
    t_tasks.add_column("Category", style="bold yellow", width=12)
    t_tasks.add_column("Title", style="bold white")
    t_tasks.add_column("Est. Mins", style="cyan", justify="right", width=10)
    t_tasks.add_column("Goal Link", style="dim green", width=18)

    if briefing.top_tasks:
        for task in briefing.top_tasks:
            goal_tag = task.parent_goal_id or "—"
            dur = task.estimated_minutes or 30
            t_tasks.add_row(
                task.category.value if hasattr(task.category, "value") else str(task.category),
                task.title,
                f"{dur}m",
                goal_tag,
            )
    else:
        t_tasks.add_row("—", "No pending tasks logged for today. Create high-impact tasks to drive daily progress.", "—", "—")
    console.print(t_tasks)

    # 3. Scheduled Calendar Events
    t_events = Table(title="📅 Scheduled Appointments & Focus Blocks", border_style="magenta")
    t_events.add_column("Time", style="bold cyan", width=14)
    t_events.add_column("Title", style="bold white")
    t_events.add_column("Category", style="yellow", width=12)
    t_events.add_column("Duration", style="dim", justify="right", width=10)

    if briefing.calendar_summary:
        for ev in briefing.calendar_summary:
            t_events.add_row(
                f"{ev.start_time[11:16] if len(ev.start_time) >= 16 else ev.start_time}",
                ev.title,
                ev.category.value if hasattr(ev.category, "value") else str(ev.category),
                f"{ev.duration_minutes}m",
            )
    else:
        t_events.add_row("—", "Clear schedule — Zero external meetings. Ideal for uninterrupted deep work.", "—", "—")
    console.print(t_events)

    # 4. Daily Habits Checklist
    t_habits = Table(title="⚡ Daily Habit Routines", border_style="green")
    t_habits.add_column("Time of Day", style="bold cyan", width=14)
    t_habits.add_column("Habit", style="bold white")
    t_habits.add_column("Streak", style="bold green", justify="right", width=10)

    if briefing.habits_due:
        for h in briefing.habits_due:
            tod = h.target_time_of_day.value if hasattr(h.target_time_of_day, "value") else str(h.target_time_of_day)
            t_habits.add_row(
                tod,
                h.title,
                f"🔥 {h.current_streak}d",
            )
    else:
        t_habits.add_row("—", "No active habits configured yet. Define anchor routines to track continuity.", "—")
    console.print(t_habits)

    # 5. Proactive Advice Panel (if present)
    if briefing.proactive_advice:
        adv_text = Text()
        for adv in briefing.proactive_advice:
            adv_text.append(f"• {adv}\n", style="dim yellow")
        console.print(Panel(adv_text, title="💡 Proactive Executive Recommendations", border_style="yellow"))


def print_life_tasks_dashboard(
    scored_tasks: List[ScoredLifeTask],
    scheduled_slots: List[ScheduledTaskSlot],
    energy_profile: Optional[Any] = None,
) -> None:
    """Render prioritized life tasks with multi-dimensional score breakdowns and schedule slotting."""
    console.print("\n[bold cyan]📋 RAJ OS DYNAMIC LIFE TASK PRIORITIZER[/bold cyan]\n")

    if energy_profile:
        console.print(
            f"Current Energy: [bold green]{energy_profile.energy_score}%[/] | "
            f"Circadian Phase: [bold cyan]{energy_profile.circadian_phase.value}[/]\n"
        )

    # Prioritized Tasks Table
    t = Table(title="Ranked Priority Tasks", border_style="cyan")
    t.add_column("Rank", style="bold yellow", justify="right", width=5)
    t.add_column("Title", style="bold white")
    t.add_column("Category", style="yellow", width=12)
    t.add_column("Due Date", style="dim", width=12)
    t.add_column("Urgency", style="cyan", justify="right", width=8)
    t.add_column("Energy Match", style="magenta", justify="right", width=12)
    t.add_column("Total Score", style="bold green", justify="right", width=11)

    if scored_tasks:
        for st in scored_tasks:
            due_str = st.task.due_date[:10] if st.task.due_date else "—"
            t.add_row(
                f"#{st.priority_rank}",
                st.task.title,
                st.task.category.value if hasattr(st.task.category, "value") else str(st.task.category),
                due_str,
                f"{st.urgency_factor}x",
                f"{'+' if st.energy_match_boost >= 0 else ''}{round(st.energy_match_boost, 1)}",
                f"{round(st.composite_score, 1)}",
            )
    else:
        t.add_row("—", "No pending tasks found. Use 'raj life tasks' or create your first mission in RAJ OS.", "—", "—", "—", "—", "—")
    console.print(t)

    # Suggested Schedule Slots Table
    t_sched = Table(title="🕒 Suggested Daily Execution Focus Slots", border_style="bright_blue")
    t_sched.add_column("Focus Window", style="bold cyan", width=16)
    t_sched.add_column("Focus Mode", style="yellow", width=18)
    t_sched.add_column("Allocated Task", style="bold white")
    t_sched.add_column("Duration", style="dim", justify="right", width=10)

    if scheduled_slots:
        for slot in scheduled_slots:
            t_sched.add_row(
                slot.time_window,
                slot.focus_type,
                slot.task.title,
                f"{slot.duration_minutes}m",
            )
    else:
        t_sched.add_row("—", "—", "No scheduled task slots generated. Add high-impact tasks to schedule focus windows.", "—")
    console.print(t_sched)


def print_habits_dashboard(
    streak_reports: List[StreakAnalysis],
    stacking_rules: List[Dict[str, str]],
    alerts: List[str],
) -> None:
    """Render habit formation streaks, stages, cue-routine stacking, and protection alerts."""
    console.print("\n[bold green]⚡ RAJ OS HABIT FORMATION & STREAK INTELLIGENCE[/bold green]\n")

    # Habits & Streaks Table
    t = Table(title="Active Habit Formation Status", border_style="green")
    t.add_column("Habit", style="bold white")
    t.add_column("Status", style="bold", width=16)
    t.add_column("Formation Stage", style="cyan", width=16)
    t.add_column("Streak", style="bold green", justify="right", width=8)
    t.add_column("Best", style="dim", justify="right", width=6)
    t.add_column("Health", style="yellow", justify="right", width=8)
    t.add_column("Next Milestone", style="bold magenta", width=16)

    if streak_reports:
        for sr in streak_reports:
            status_style = "bold green" if sr.status.value == "COMPLETED_TODAY" else ("bold red" if sr.status.value in ("AT_RISK", "BROKEN") else "yellow")
            t.add_row(
                sr.habit_title,
                f"[{status_style}]{sr.status.value}[/]",
                sr.formation_stage.value,
                f"🔥 {sr.current_streak}d",
                f"{sr.longest_streak}d",
                f"{round(sr.health_score)}%",
                f"{sr.next_milestone}d ({sr.days_to_next_milestone}d left)",
            )
    else:
        t.add_row("No habits tracked yet. Start building your consistency system with daily anchor routines.", "—", "—", "—", "—", "—", "—")
    console.print(t)

    # Habit Stacking Rules Panel
    if stacking_rules:
        stack_text = Text()
        for idx, rule in enumerate(stacking_rules, 1):
            stack_text.append(f"{idx}. [Cue] ", style="bold cyan")
            stack_text.append(f"After {rule['cue']} ➔ ", style="white")
            stack_text.append(f"[Routine] {rule['routine']}\n", style="bold yellow")
        console.print(Panel(stack_text, title="🔗 Cue-Routine Habit Stacking Rules", border_style="cyan"))

    # Urgent Streak Alerts
    if alerts:
        alert_text = Text()
        for a in alerts:
            alert_text.append(f"⚠️  {a}\n", style="bold yellow")
        console.print(Panel(alert_text, title="🛡️ Urgent Streak Defense Alerts", border_style="red"))


def print_decisions_dashboard(
    decisions: List[Decision],
    due_reviews: List[Decision],
) -> None:
    """Render strategic decision journal and pending retrospective review triggers."""
    console.print("\n[bold magenta]⚖️  RAJ OS STRATEGIC DECISION JOURNAL[/bold magenta]\n")

    # Due for Review Warning Panel
    if due_reviews:
        due_text = Text()
        for d in due_reviews:
            due_text.append(f"• [{d.id}] '{d.title}' (Decided: {d.chosen_option})\n", style="bold yellow")
        console.print(Panel(due_text, title="🔔 Decisions Due for Outcome Review", border_style="yellow"))

    # Decisions Log Table
    t = Table(title="Strategic & Tactical Decisions Log", border_style="magenta")
    t.add_column("ID", style="dim", width=12)
    t.add_column("Title", style="bold white")
    t.add_column("Chosen Option", style="bold cyan")
    t.add_column("Status", style="yellow", width=12)
    t.add_column("Confidence", style="dim", justify="right", width=11)
    t.add_column("Impact", style="bold", width=10)
    t.add_column("Quality", style="bold green", justify="right", width=10)

    if decisions:
        for dec in decisions:
            impact_style = "red" if dec.impact_level.value in ("HIGH", "CRITICAL") else "white"
            q_str = f"{round(dec.quality_score)}%" if dec.quality_score is not None else "—"
            t.add_row(
                dec.id,
                dec.title,
                dec.chosen_option or "(Evaluating)",
                dec.status.value,
                f"{int(dec.confidence * 100)}%",
                f"[{impact_style}]{dec.impact_level.value}[/]",
                q_str,
            )
    else:
        t.add_row("—", "No decisions logged yet. Capture strategic choices to track outcomes and calibrate judgment.", "—", "—", "—", "—", "—")
    console.print(t)


def print_retrospective_dashboard(
    report: RetrospectiveReport,
    wisdom_items: List[WisdomItem],
) -> None:
    """Render longitudinal weekly/monthly retrospective metrics, patterns, and wisdom."""
    console.print(f"\n[bold cyan]📊 RAJ OS {report.horizon.value} RETROSPECTIVE ({report.start_date} to {report.end_date})[/bold cyan]\n")

    # Metrics Summary Panel
    metrics_text = Text()
    metrics_text.append(f"Decisions Logged: ", style="bold white")
    metrics_text.append(f"{report.decisions_count} (Reviewed: {report.reviewed_decisions_count})\n", style="cyan")
    metrics_text.append(f"Average Decision Quality: ", style="bold white")
    metrics_text.append(f"{report.average_decision_quality}%\n", style="bold green" if report.average_decision_quality >= 70 else "bold yellow")
    metrics_text.append(f"Task Completion Velocity: ", style="bold white")
    metrics_text.append(f"{int(report.task_completion_rate * 100)}% ({report.tasks_completed_count} tasks)\n", style="bold cyan")
    metrics_text.append(f"Habit Consistency Index: ", style="bold white")
    metrics_text.append(f"{int(report.habit_consistency_rate * 100)}%\n", style="bold green")

    console.print(Panel(metrics_text, title="📈 Executive Performance Summary", border_style="cyan"))

    # Dominant Behavioral Patterns
    if report.dominant_patterns:
        t_pat = Table(title="🔍 Identified Behavioral Patterns & Cognitive Biases", border_style="yellow")
        t_pat.add_column("Category", style="bold magenta", width=22)
        t_pat.add_column("Pattern Title", style="bold white")
        t_pat.add_column("Impact", style="bold", width=10)
        t_pat.add_column("Recommended Intervention", style="dim yellow")

        for p in report.dominant_patterns:
            imp_style = "bold green" if p.impact.value == "POSITIVE" else "bold red"
            intervention = p.recommended_interventions[0] if p.recommended_interventions else "—"
            t_pat.add_row(
                p.category.value,
                p.title,
                f"[{imp_style}]{p.impact.value}[/]",
                intervention,
            )
        console.print(t_pat)

    # Key Wisdom Principles & Strategic Adjustments
    if report.key_wisdom_principles:
        w_text = Text()
        for w in report.key_wisdom_principles:
            w_text.append(f"💡 {w}\n", style="bold white")
        console.print(Panel(w_text, title="🧠 Key Retrospective Wisdom", border_style="green"))

    if report.strategic_adjustments:
        adj_text = Text()
        for a in report.strategic_adjustments:
            adj_text.append(f"🎯 {a}\n", style="bold cyan")
        console.print(Panel(adj_text, title="🛠️ Strategic Operational Adjustments", border_style="bright_blue"))

    # Crystallized Wisdom Heuristics Table
    if wisdom_items:
        t_wis = Table(title="💎 Permanent Life Heuristics & Mental Models", border_style="green")
        t_wis.add_column("Principle", style="bold white")
        t_wis.add_column("Source", style="cyan", width=18)
        t_wis.add_column("Domains", style="yellow", width=24)
        t_wis.add_column("Strength", style="bold green", justify="right", width=10)

        for item in wisdom_items:
            t_wis.add_row(
                item.principle,
                item.source_type.value,
                ", ".join(item.applicability_domains),
                f"{int(item.strength_score * 100)}%",
            )
        console.print(t_wis)


def print_life_advice_dashboard(advice: List[Dict[str, Any]]) -> None:
    """Render proactive cognitive, schedule, habit, and behavioral advice."""
    console.print("\n[bold cyan]💡 RAJ OS PROACTIVE LIFE ADVISOR GUIDANCE[/bold cyan]\n")

    if not advice:
        console.print("[green]✓ All systems optimal. No critical warnings or interventions required.[/green]\n")
        return

    t = Table(title="Active Tactical & Strategic Recommendations", border_style="cyan")
    t.add_column("Severity", style="bold", width=10)
    t.add_column("Type", style="bold cyan", width=24)
    t.add_column("Observation & Message", style="white")
    t.add_column("Recommended Action", style="bold yellow")

    for a in advice:
        sev = a.get("severity", "NORMAL")
        sev_style = "bold red" if sev == "HIGH" else ("bold yellow" if sev == "NORMAL" else "dim green")
        t.add_row(
            f"[{sev_style}]{sev}[/]",
            a.get("type", "GENERAL"),
            f"[bold white]{a.get('title', '')}[/]\n{a.get('message', '')}",
            a.get("action", ""),
        )
    console.print(t)
