"""Terminal UI Layout, Styling and Formatting for RAJ OS Command Center."""

from typing import Any, Dict, List, Optional
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

console = Console()


def print_banner(version: str = "0.1.0", env_summary: str = "") -> None:
    banner_text = Text()
    banner_text.append("⚡ R A J   O S ⚡\n", style="bold cyan")
    banner_text.append("Personal AI Operating System — Autonomous Intelligence Core\n", style="bold white")
    banner_text.append(f"Version: {version} | Mode: Local-First Sovereign\n", style="dim cyan")
    if env_summary:
        banner_text.append(f"{env_summary}\n", style="dim green")
    banner_text.append("Type commands naturally or use /status, /backup, /clear, /exit\n", style="dim yellow")

    panel = Panel(
        banner_text,
        border_style="bright_blue",
        padding=(1, 2),
    )
    console.print(panel)


def print_route_badge(provider: str, model: str, domain: str, reason: str) -> None:
    badge = Text()
    badge.append("🧠 Router: ", style="bold magenta")
    badge.append(f"[{provider.upper()}] ", style="bold green")
    badge.append(f"{model} ", style="bold cyan")
    badge.append(f"({domain})", style="yellow")
    console.print(badge)


def print_assistant_status(status_info: Dict[str, Any]) -> None:
    """Render clean, high-level assistant status dashboard."""
    console.print("\n[bold cyan]RAJ ASSISTANT[/bold cyan]")
    console.print("[dim cyan]" + "─" * 38 + "[/dim cyan]")

    services = status_info.get("services", {})
    for name, detail in services.items():
        is_ok = detail.get("ok", False)
        status_text = detail.get("status", "Available" if is_ok else "Unavailable")
        icon = "[bold green]✓[/bold green]" if is_ok else "[bold red]✗[/bold red]"
        style = "green" if is_ok else "yellow"
        console.print(f"{name:<14} {icon} [{style}]{status_text}[/{style}]")

    console.print("[dim cyan]" + "─" * 38 + "[/dim cyan]")
    ready = status_info.get("ready", True)
    overall_badge = "[bold green]READY[/bold green]" if ready else "[bold yellow]DEGRADED[/bold yellow]"
    console.print(f"Status: {overall_badge}\n")


def print_health_table(health_dict: Dict[str, Any]) -> None:
    table = Table(title="RAJ OS System Health", border_style="cyan")
    table.add_column("Component", style="bold white")
    table.add_column("Status", style="bold")
    table.add_column("Latency", style="dim")
    table.add_column("Details", style="dim")

    overall = health_dict.get("overall_status", "unknown")
    status_style = "green" if overall == "healthy" else "yellow" if overall == "degraded" else "red"
    console.print(f"\nOverall Status: [{status_style}]{overall.upper()}[/] | Uptime: {health_dict.get('uptime_seconds', 0)}s\n")

    components = health_dict.get("components", {})
    for name, comp in components.items():
        st = comp.get("status", "unknown")
        c_style = "green" if st == "healthy" else "yellow" if st == "degraded" else "red"
        lat = f"{comp.get('latency_ms', 0)} ms"
        msg = comp.get("message", "")
        table.add_row(name, f"[{c_style}]{st.upper()}[/]", lat, msg)

    console.print(table)



def print_memory_dashboard(
    permanent_memories: list,
    goals: list,
    temporary_memories: list,
    skills: list,
) -> None:
    console.print("\n[bold cyan]🧠 RAJ OS COGNITIVE MEMORY DASHBOARD[/bold cyan]\n")

    # 1. Permanent Memories Table
    t_perm = Table(title="1. Permanent Long-Term Memories", border_style="green")
    t_perm.add_column("Category", style="bold yellow")
    t_perm.add_column("Content", style="white")
    t_perm.add_column("Importance", style="bold cyan")
    t_perm.add_column("Created", style="dim")

    for m in permanent_memories:
        cat = m.get("category", "knowledge").upper() if isinstance(m, dict) else m.category.value.upper()
        content = m.get("content", "") if isinstance(m, dict) else m.content
        imp = f"{round(m.get('importance', 0.5) if isinstance(m, dict) else m.importance, 2)}"
        created = (m.get("created_at", "") if isinstance(m, dict) else m.created_at)[:10]
        t_perm.add_row(cat, content, imp, created)

    if not permanent_memories:
        t_perm.add_row("NONE", "No permanent memories stored yet.", "-", "-")
    console.print(t_perm)

    # 2. Active Strategic Goals
    t_goals = Table(title="\n2. Active Goals & Strategic Priorities", border_style="blue")
    t_goals.add_column("Priority", style="bold magenta")
    t_goals.add_column("Goal Title", style="bold white")
    t_goals.add_column("Description", style="dim")

    for g in goals:
        t_goals.add_row(str(g.get("priority", 1)), g.get("title", ""), g.get("description", ""))
    if not goals:
        t_goals.add_row("-", "No active goals registered.", "-")
    console.print(t_goals)

    # 3. Temporary Context
    t_temp = Table(title="\n3. Temporary Ephemeral Memories", border_style="yellow")
    t_temp.add_column("Content", style="white")
    t_temp.add_column("Importance", style="dim")
    t_temp.add_column("Expires", style="yellow")

    for m in temporary_memories:
        content = m.get("content", "") if isinstance(m, dict) else m.content
        imp = f"{round(m.get('importance', 0.4) if isinstance(m, dict) else m.importance, 2)}"
        exp = (m.get("expires_at", "24h") if isinstance(m, dict) else (m.expires_at or "24h"))[:16]
        t_temp.add_row(content, imp, exp)
    if not temporary_memories:
        t_temp.add_row("No temporary memories currently active.", "-", "-")
    console.print(t_temp)

    # 4. Procedural Skills
    t_skills = Table(title="\n4. Procedural Skill Library", border_style="magenta")
    t_skills.add_column("Skill Name", style="bold cyan")
    t_skills.add_column("Trigger Pattern", style="yellow")
    t_skills.add_column("Version", style="dim")
    t_skills.add_column("Description", style="white")

    for s in skills:
        t_skills.add_row(s.get("name", ""), s.get("trigger_pattern", ""), f"v{s.get('version', 1)}", s.get("description", ""))
    if not skills:
        t_skills.add_row("No procedural skills compiled.", "-", "-", "-")
    console.print(t_skills)
    console.print()


def print_memory_search_results(query: str, memories: list) -> None:
    """Render structured memory search results."""
    console.print(f"\n[bold cyan]🔍 RAJ OS MEMORY SEARCH[/bold cyan] ❯ [dim]Query: '{query}'[/dim]\n")
    if not memories:
        console.print("[yellow]No relevant memories found for this query.[/yellow]\n")
        return

    console.print(f"[bold green]Relevant Memories ({len(memories)}):[/bold green]\n")
    for i, m in enumerate(memories, 1):
        cat = m.category.upper() if hasattr(m, "category") else m.get("category", "KNOWLEDGE").upper()
        content = m.content if hasattr(m, "content") else m.get("content", "")
        importance = m.importance if hasattr(m, "importance") else m.get("importance", 0.5)
        conf = getattr(m, "confidence_score", 0.0)
        kws = getattr(m, "matched_keywords", [])
        kw_str = f" [dim](Matched: {', '.join(kws)})[/dim]" if kws else ""

        console.print(f"[bold cyan]{i}. {cat}:[/bold cyan]")
        console.print(f"   [white]{content}[/white]")
        console.print(f"   [dim]Importance: [bold white]{importance}[/bold white] | Confidence: [bold white]{conf}[/bold white]{kw_str}[/dim]\n")


def print_memory_stats_dashboard(stats: dict) -> None:
    """Render memory storage and category distribution statistics."""
    console.print("\n[bold cyan]📊 RAJ OS MEMORY HEALTH & STATISTICS[/bold cyan]\n")

    t_stats = Table(title="Semantic Memory Breakdown", border_style="cyan")
    t_stats.add_column("Metric", style="bold yellow")
    t_stats.add_column("Value", style="bold white")

    t_stats.add_row("Total Memories", str(stats.get("total_memories", 0)))
    t_stats.add_row("Permanent", f"[green]{stats.get('permanent_count', 0)}[/green]")
    t_stats.add_row("Temporary", f"[yellow]{stats.get('temporary_count', 0)}[/yellow]")
    t_stats.add_row("Goals", f"[blue]{stats.get('goals_count', 0)}[/blue]")
    t_stats.add_row("Preferences", f"[magenta]{stats.get('preferences_count', 0)}[/magenta]")
    t_stats.add_row("Identity", f"[cyan]{stats.get('identity_count', 0)}[/cyan]")
    t_stats.add_row("Knowledge", str(stats.get("knowledge_count", 0)))
    t_stats.add_row("Last Updated", f"[dim]{stats.get('last_updated', 'Never')}[/dim]")

    console.print(t_stats)
    console.print()


def print_models_dashboard(performance_data: dict) -> None:
    console.print("\n[bold cyan]⚡ RAJ OS MODEL PERFORMANCE & ADAPTIVE ROUTING DASHBOARD[/bold cyan]\n")

    t_perf = Table(title="Historical Model Performance by Domain", border_style="cyan")
    t_perf.add_column("Domain", style="bold yellow")
    t_perf.add_column("Model Name", style="bold white")
    t_perf.add_column("Success Rate", style="bold green")
    t_perf.add_column("Avg Latency", style="cyan")
    t_perf.add_column("Avg Cost", style="magenta")
    t_perf.add_column("Satisfaction", style="bold yellow")
    t_perf.add_column("Samples", style="dim")

    has_data = False
    for domain, models in performance_data.items():
        for model_name, stats in models.items():
            has_data = True
            succ = f"{stats.success_rate:.0%}"
            lat = f"{stats.average_latency_ms:.0f} ms"
            cost = f"${stats.average_cost_usd:.6f}" if stats.average_cost_usd > 0 else "Free (Local)"
            sat = f"{stats.user_satisfaction:.0%}"
            t_perf.add_row(domain.upper(), model_name, succ, lat, cost, sat, str(stats.sample_count))

    if not has_data:
        t_perf.add_row("CODING", "claude-3-7-sonnet", "98% (Prior)", "1500 ms", "$0.003", "100%", "Prior")
        t_perf.add_row("CODING", "qwen2.5-coder:7b", "88% (Prior)", "450 ms", "Free", "100%", "Prior")
        t_perf.add_row("RESEARCH", "gemini-2.0-flash", "98% (Prior)", "350 ms", "$0.0001", "100%", "Prior")
        t_perf.add_row("PRIVATE", "qwen2.5:7b", "98% (Prior)", "400 ms", "Free", "100%", "Prior")

    console.print(t_perf)

    t_recs = Table(title="\nDynamic Routing Recommendations", border_style="green")
    t_recs.add_column("Task Domain", style="bold yellow")
    t_recs.add_column("Recommended Model", style="bold green")
    t_recs.add_column("Provider", style="cyan")
    t_recs.add_column("Primary Optimization Rationale", style="white")

    t_recs.add_row("CODING", "claude-3-7-sonnet-latest", "Cloud", "Highest precision reasoning and architectural execution")
    t_recs.add_row("RESEARCH", "gemini-2.0-flash", "Cloud", "Ultra-fast multimodal search and synthesis (350ms)")
    t_recs.add_row("SYSTEM_AUTO", "claude-3-7-sonnet-latest", "Cloud", "High tool-calling fidelity for OS execution")
    t_recs.add_row("PRIVATE_DATA", "qwen2.5:7b-instruct", "Ollama", "100% Local privacy, zero cloud egress")
    console.print(t_recs)
    console.print()


def print_plan_dag(goal: str, steps: list, capabilities: list, overall_risk: str) -> None:
    console.print(f"\n[bold cyan]🎯 GOAL PLAN: {goal}[/bold cyan]")
    console.print(f"[dim]Required Capabilities:[/] [yellow]{', '.join(capabilities)}[/] | [dim]Overall Risk:[/] [bold magenta]{overall_risk}[/]\n")

    t_plan = Table(title="Execution Plan Steps", border_style="blue")
    t_plan.add_column("#", style="bold yellow", width=4)
    t_plan.add_column("Step Title", style="bold white")
    t_plan.add_column("Target Tool", style="cyan")
    t_plan.add_column("Risk Level", style="magenta")
    t_plan.add_column("Description", style="dim")

    for s in steps:
        if isinstance(s, dict):
            num = str(s.get("step_number", 1))
            title = s.get("title", "")
            tool = s.get("target_tool", "") or "-"
            risk = s.get("risk_level", "RING_1")
            desc = s.get("description", "")
        else:
            num = str(s.step_number)
            title = s.title
            tool = s.target_tool or "-"
            risk = s.risk_level
            desc = s.description
        t_plan.add_row(num, title, tool, risk, desc)

    console.print(t_plan)
    console.print("[dim yellow]Note: Plan generated in observation mode. No execution performed.[/]\n")


def print_action_proposals(proposals: list) -> None:
    console.print("\n[bold cyan]📋 ACTION PROPOSAL QUEUE[/bold cyan]\n")

    t_act = Table(title="Structured Action Proposals (Pre-Execution Safety Protocol)", border_style="green")
    t_act.add_column("Action ID", style="bold yellow")
    t_act.add_column("Intent", style="bold white")
    t_act.add_column("Target Tool", style="cyan")
    t_act.add_column("Risk Ring", style="magenta")
    t_act.add_column("Status", style="bold green")
    t_act.add_column("Reversible", style="dim")
    t_act.add_column("Confirmation", style="yellow")

    for p in proposals:
        if isinstance(p, dict):
            act_id = p.get("id", "")
            intent = p.get("intent", "")
            tool = p.get("tool", "")
            risk = p.get("risk_level", "RING_2")
            status = p.get("status", "proposed")
            status_val = status.value if hasattr(status, "value") else str(status)
            rev = "✓ Yes" if p.get("reversible", True) else "✗ No"
            req_conf = "REQUIRED" if p.get("requires_user_confirmation", False) else "Auto"
        else:
            act_id = p.id
            intent = p.intent
            tool = p.tool
            risk = p.risk_level
            status_val = p.status.value if hasattr(p.status, "value") else str(p.status)
            rev = "✓ Yes" if p.reversible else "✗ No"
            req_conf = "REQUIRED" if p.requires_user_confirmation else "Auto"

        t_act.add_row(act_id, intent, tool, risk, status_val.upper(), rev, req_conf)

    if not proposals:
        t_act.add_row("NONE", "No action proposals pending.", "-", "-", "-", "-", "-")

    console.print(t_act)
    console.print()


def print_permission_rings() -> None:
    console.print("\n[bold cyan]🛡️ RAJ OS 5-TIER PERMISSION RING SECURITY ARCHITECTURE[/bold cyan]\n")

    t_sec = Table(title="Permission Ring Policy Matrix", border_style="magenta")
    t_sec.add_column("Security Ring", style="bold magenta")
    t_sec.add_column("Operation Scope", style="bold white")
    t_sec.add_column("Default Policy", style="bold green")
    t_sec.add_column("Example Operations", style="dim")

    t_sec.add_row("RING_0", "Internal Reasoning & Working Memory", "AUTO APPROVE", "State reasoning, prompt assembly, memory recall")
    t_sec.add_row("RING_1", "Read-Only Host Inspection", "AUTO APPROVE", "filesystem.read, status probe, git.status")
    t_sec.add_row("RING_2", "Local Workspace Modification", "LOG + APPROVE", "filesystem.write, mkdir, local git commit")
    t_sec.add_row("RING_3", "External Network & Cloud APIs", "CONFIRM / LOG", "network.fetch, cloud API calls, web search")
    t_sec.add_row("RING_4", "Critical System & Destructive Shell", "EXPLICIT BLOCK / PROMPT", "sudo commands, rm -rf /, kernel modifications")

    console.print(t_sec)
    console.print()


def print_providers_dashboard(providers_health: Dict[str, Any]) -> None:
    console.print("\n[bold cyan]⚡ RAJ OS INTELLIGENCE PROVIDER HEALTH DASHBOARD[/bold cyan]\n")

    t_prov = Table(title="LLM Provider Readiness & Health Matrix", border_style="cyan")
    t_prov.add_column("Provider", style="bold white", width=12)
    t_prov.add_column("Status", style="bold", width=14)
    t_prov.add_column("Hardware / GPU", style="bold yellow", width=16)
    t_prov.add_column("Latency", style="dim", width=10)
    t_prov.add_column("Available Models", style="cyan")
    t_prov.add_column("Diagnostic / Reason", style="dim")

    for name, status_obj in providers_health.items():
        is_avail = getattr(status_obj, "available", False)
        status_label = "AVAILABLE ✅" if is_avail else f"{getattr(status_obj, 'status', 'OFFLINE')} ❌"
        style = "green" if is_avail else "red" if getattr(status_obj, "status", "") == "OFFLINE" else "yellow"
        gpu_label = getattr(status_obj, "gpu_acceleration", None) or ("Cloud / Host" if name in ("anthropic", "gemini", "openai") else "CPU")
        lat = f"{getattr(status_obj, 'latency_ms', 0):.1f} ms" if getattr(status_obj, "latency_ms", None) else "-"
        models_list = ", ".join(getattr(status_obj, "models", [])[:4]) or "-"
        reason = getattr(status_obj, "reason", "")

        t_prov.add_row(name.upper(), f"[{style}]{status_label}[/]", gpu_label, lat, models_list, reason)

    console.print(t_prov)
    console.print()


def print_context_telemetry_badge(persona_loaded: bool, memories_count: int, goals_count: int) -> None:
    txt = Text()
    txt.append("🧠 Context: ", style="bold magenta")
    txt.append(f"Persona: {'✓' if persona_loaded else '✗'} | ", style="green" if persona_loaded else "yellow")
    txt.append(f"Memories: {memories_count} | ", style="cyan")
    txt.append(f"Goals: {goals_count}", style="yellow")
    console.print(txt)


def print_execution_telemetry_badge(latency_ms: float, cost_usd: float) -> None:
    txt = Text()
    txt.append("📊 Telemetry: ", style="bold magenta")
    txt.append(f"Latency: {latency_ms:.0f}ms | ", style="cyan")
    txt.append(f"Cost: {'Free (Local/Mock)' if cost_usd <= 0.00001 else f'${cost_usd:.6f}'}", style="green")
    console.print(txt)


def print_decision_recommendation(rec: Any) -> None:
    console.print("\n[bold cyan]🎯 RAJ OS PERSONAL DECISION INTELLIGENCE[/bold cyan]\n")

    # Score Panel
    score_txt = (
        f"[bold white]Personal Fit Score:[/] [bold green]{rec.score.personal_fit_score:.0%}[/] | "
        f"[dim]Goal Alignment: {rec.score.goal_alignment:.0%} | Constraint Fit: {rec.score.constraint_fit:.0%} | "
        f"Tech Quality: {rec.score.technical_quality:.0%} | Complexity: {rec.score.complexity:.0%}[/]"
    )
    console.print(Panel(score_txt, border_style="cyan", title="Multi-Dimensional Fit Evaluation"))

    # Decision Block
    console.print(f"\n[bold green]Decision:[/] [bold white]{rec.decision}[/]\n")
    console.print(f"[bold cyan]Reasoning:[/] {rec.reasoning}\n")

    # Tradeoffs Table
    t_trade = Table(title="Tradeoffs & Evaluation", border_style="yellow")
    t_trade.add_column("Advantages (Pros)", style="green")
    t_trade.add_column("Disadvantages (Cons)", style="red")

    advs = rec.tradeoffs.get("advantages", [])
    disadvs = rec.tradeoffs.get("disadvantages", [])
    max_len = max(len(advs), len(disadvs), 1)

    for i in range(max_len):
        a = f"• {advs[i]}" if i < len(advs) else ""
        d = f"• {disadvs[i]}" if i < len(disadvs) else ""
        t_trade.add_row(a, d)

    console.print(t_trade)
    console.print(f"\n[bold magenta]Next Action:[/] [white]{rec.next_action}[/]")

    if rec.procedural_memory_entry:
        console.print(f"[dim green]✓ Stored Principle in Procedural Memory:[/] [dim]{rec.procedural_memory_entry}[/]\n")


def print_workspace_profile(profile: Any, arch: Optional[Any] = None) -> None:
    console.print("\n[bold cyan]📦 RAJ OS WORKSPACE INTELLIGENCE[/bold cyan]\n")

    t_prof = Table(title=f"Project Profile: {profile.name}", border_style="cyan")
    t_prof.add_column("Attribute", style="bold white", width=18)
    t_prof.add_column("Detected Configuration", style="green")

    t_prof.add_row("Primary Language", profile.primary_language)
    t_prof.add_row("All Languages", ", ".join(profile.languages) or "-")
    t_prof.add_row("Frameworks", ", ".join(profile.frameworks) or "Standard Libraries")
    t_prof.add_row("Databases", ", ".join(profile.databases) or "None detected")
    t_prof.add_row("Package Managers", ", ".join(profile.package_managers) or "None")
    t_prof.add_row("Files & Dirs", f"{profile.total_files} files ({profile.total_directories} directories)")
    t_prof.add_row("Entry Points", ", ".join(profile.entry_points[:4]) or "None")
    t_prof.add_row("Root Directory", profile.root_path)

    console.print(t_prof)

    if arch and arch.layers:
        console.print("\n[bold yellow]Architectural Layers & Flow:[/bold yellow]")
        for i, layer in enumerate(arch.layers):
            console.print(f"  [cyan]{layer}[/cyan]")
            if i < len(arch.layers) - 1:
                console.print("    [dim]↓[/dim]")
        console.print()


def print_git_status(git_info: Any) -> None:
    console.print("\n[bold cyan]🐙 RAJ OS GIT INTELLIGENCE[/bold cyan]\n")

    if not git_info.is_git_repo:
        console.print("[dim yellow]Not inside a Git repository.[/]\n")
        return

    t_git = Table(title=f"Repository Branch: {git_info.branch}", border_style="cyan")
    t_git.add_column("Field", style="bold white", width=18)
    t_git.add_column("Details", style="green")

    t_git.add_row("Current Branch", f"[bold green]{git_info.branch}[/]")
    status_str = "[bold yellow]Uncommitted changes[/]" if git_info.has_uncommitted_changes else "[bold green]Clean working tree[/]"
    t_git.add_row("Tree Status", status_str)
    t_git.add_row("Modified Files", f"{len(git_info.modified_files)} files" if git_info.modified_files else "None")
    t_git.add_row("Untracked Files", f"{len(git_info.untracked_files)} files" if git_info.untracked_files else "None")
    t_git.add_row("Staged Files", f"{len(git_info.staged_files)} files" if git_info.staged_files else "None")

    if git_info.latest_commit_hash:
        commit_details = f"{git_info.latest_commit_hash[:7]} — {git_info.latest_commit_message} ([dim]{git_info.latest_commit_author}[/dim])"
        t_git.add_row("Latest Commit", commit_details)

    console.print(t_git)

    if git_info.modified_files:
        console.print("\n[dim]Modified Files:[/dim]")
        for f in git_info.modified_files[:10]:
            console.print(f"  [yellow]M[/yellow] {f}")
    if git_info.untracked_files:
        console.print("\n[dim]Untracked Files:[/dim]")
        for f in git_info.untracked_files[:10]:
            console.print(f"  [dim red]?[/dim red] {f}")
    console.print()


def print_workspace_health(health: Any) -> None:
    console.print("\n[bold cyan]🩺 RAJ OS WORKSPACE HEALTH & READINESS[/bold cyan]\n")

    score_pct = int(health.readiness_score * 100)
    score_style = "green" if score_pct >= 80 else "yellow" if score_pct >= 50 else "red"
    console.print(Panel(
        f"[bold white]Readiness Score:[/] [{score_style}]{score_pct}%[/] | "
        f"Git: {'✓' if health.has_git else '✗'} | "
        f"Virtualenv: {'✓' if health.has_venv else '✗'} | "
        f"Tests: {'✓' if health.has_tests else '✗'} | "
        f"Config: {'✓' if health.has_type_config else '✗'}",
        border_style="cyan",
        title=f"Project: {health.project_name}",
    ))

    if health.warnings:
        console.print("\n[bold yellow]Warnings & Action Items:[/bold yellow]")
        for w in health.warnings:
            console.print(f"  [yellow]• {w}[/yellow]")
    else:
        console.print("\n[bold green]✓ All environment and project health checks passing perfectly.[/bold green]")
    console.print()


def print_skills_dashboard(skills: List[Any]) -> None:
    console.print("\n[bold cyan]⚡ RAJ OS LEARNED SKILLS & WORKFLOW REGISTRY[/bold cyan]\n")

    t_skills = Table(title="Procedural Skills Library", border_style="cyan")
    t_skills.add_column("Skill Name", style="bold white", width=28)
    t_skills.add_column("Triggers", style="cyan", width=26)
    t_skills.add_column("Steps", style="yellow", width=8)
    t_skills.add_column("Usage", style="green", width=12)
    t_skills.add_column("Success", style="bold green", width=10)

    for s in skills:
        trigs = ", ".join(s.trigger_patterns[:2])
        t_skills.add_row(
            s.name,
            trigs,
            str(len(s.workflow_steps)),
            f"{s.usage_count} times",
            f"{int(s.success_rate * 100)}%",
        )

    console.print(t_skills)
    console.print()


def print_identity_dashboard(profile: Any) -> None:
    console.print("\n[bold cyan]⚡ RAJ OS IDENTITY & SOVEREIGN PROFILE[/bold cyan]\n")

    t_id = Table(title=f"User & System Identity: {profile.user_name}", border_style="cyan")
    t_id.add_column("Dimension", style="bold white", width=18)
    t_id.add_column("Details", style="green")

    t_id.add_row("User", f"[bold green]{profile.user_name}[/bold green]")
    t_id.add_row("Role", profile.role)
    t_id.add_row("Mission", profile.mission)
    t_id.add_row("Current System", ", ".join(profile.current_projects))

    goals_txt = "\n".join([f"{i+1}. {g}" for i, g in enumerate(profile.active_goals)])
    t_id.add_row("Active Goals", goals_txt or "-")

    skills_txt = ", ".join(profile.skills) if profile.skills else "Python, FastAPI, SQLite"
    t_id.add_row("Skills & Stack", skills_txt)

    principles_txt = "\n".join([f"• {p}" for p in profile.principles[:3]])
    t_id.add_row("Core Principles", principles_txt)

    console.print(t_id)
    console.print()


def print_reflection_result(res: Any) -> None:
    console.print("\n[bold cyan]🪞 RAJ OS SELF REFLECTION & IDENTITY REASONING[/bold cyan]\n")
    console.print(Panel(
        f"[bold white]{res.direct_answer}[/bold white]",
        title=f"Reflection [{res.reflection_type.value.upper()}] (Confidence: {res.confidence:.0%})",
        border_style="cyan",
    ))
    if res.insights:
        console.print("\n[bold yellow]Key Insights:[/bold yellow]")
        for ins in res.insights:
            console.print(f"  [yellow]• {ins}[/yellow]")
    console.print()


def print_goals_tree(root_nodes: List[Any]) -> None:
    console.print("\n[bold cyan]🎯 RAJ OS MULTI-HORIZON STRATEGIC GOALS & ROADMAP[/bold cyan]\n")

    if not root_nodes:
        console.print("[dim yellow]No strategic goals registered yet. Use 'raj goal add' to define one.[/]\n")
        return

    tree = Tree("[bold white]RAJ OS Strategic Horizon Hierarchy[/bold white]")

    horizon_colors = {
        "life": "magenta",
        "yearly": "cyan",
        "quarterly": "green",
        "monthly": "yellow",
        "weekly": "blue",
        "daily": "white",
    }

    def _render_node(node: Any, parent_tree: Any) -> None:
        g = node.goal
        h_color = horizon_colors.get(g.horizon.value, "white")
        prog_bar = "█" * int(g.progress * 10) + "░" * (10 - int(g.progress * 10))
        prog_txt = f"[{prog_bar}] {int(g.progress * 100)}%"

        status_style = "bold green" if g.status.value == "completed" else ("yellow" if g.status.value == "in_progress" else "cyan")

        label = (
            f"[{h_color}][{g.horizon.value.upper()}][/] [bold white]{g.title}[/] "
            f"([dim]Prio: {g.priority}/10[/]) | [{status_style}]{g.status.value.upper()}[/] | [cyan]{prog_txt}[/]"
        )
        if g.blockers:
            label += f" | [bold red]⚠️ Blockers: {', '.join(g.blockers)}[/]"

        branch = parent_tree.add(label)
        for child in node.children:
            _render_node(child, branch)

    for root in root_nodes:
        _render_node(root, tree)

    console.print(tree)
    console.print()


def print_alignment_evaluation(eval_res: Any) -> None:
    console.print("\n[bold cyan]🎯 STRATEGIC GOAL ALIGNMENT EVALUATION[/bold cyan]\n")

    pct = int(eval_res.alignment_score * 100)
    score_color = "bold green" if pct >= 75 else ("bold yellow" if pct >= 40 else "bold red")
    rec_badge = "⚡ HIGH PRIORITY" if eval_res.priority_recommendation == "high" else (
        "🟡 MEDIUM / CONDITIONAL" if eval_res.priority_recommendation == "medium" else "🛑 DEPRIORITIZE / OFF-ROADMAP"
    )

    content = (
        f"[bold white]Task / Inquiry:[/] [cyan]{eval_res.task}[/cyan]\n"
        f"[bold white]Alignment Score:[/] [{score_color}]{pct}%[/]  [dim]({rec_badge})[/]\n"
    )
    if eval_res.primary_aligned_goal:
        h_str = f"[{eval_res.horizon_matched.value.upper()}] " if eval_res.horizon_matched else ""
        content += f"[bold white]Primary Aligned Goal:[/] [green]{h_str}{eval_res.primary_aligned_goal}[/green]\n"

    content += f"\n[bold yellow]Strategic Reason:[/] {eval_res.reason}\n"
    if eval_res.suggestion:
        content += f"[bold cyan]Tactical Suggestion:[/] {eval_res.suggestion}\n"

    console.print(Panel(
        content,
        title=f"Goal Alignment: {pct}%",
        border_style="cyan" if pct >= 50 else "yellow",
        padding=(1, 2),
    ))
    console.print()


def print_knowledge_dashboard(concepts: List[Any]) -> None:
    console.print("\n[bold cyan]🧠 RAJ OS PERSONAL KNOWLEDGE GRAPH & CONCEPT REPOSITORY[/bold cyan]\n")

    if not concepts:
        console.print("[dim yellow]No concepts indexed yet. Use 'raj learn <topic>' to acquire knowledge.[/]\n")
        return

    table = Table(title="Personal Knowledge Graph Concepts", border_style="cyan")
    table.add_column("Concept Name", style="bold white", width=24)
    table.add_column("Category", style="cyan", width=20)
    table.add_column("Mastery", style="green", width=18)
    table.add_column("Interval", style="yellow", width=10)
    table.add_column("Summary", style="dim white")

    for c in concepts:
        prog_bar = "█" * int(c.mastery_level * 10) + "░" * (10 - int(c.mastery_level * 10))
        prog_txt = f"[{prog_bar}] {int(c.mastery_level * 100)}%"
        table.add_row(
            c.name,
            c.category.value.upper(),
            prog_txt,
            f"{c.review_interval_days}d",
            c.summary[:50] + ("..." if len(c.summary) > 50 else ""),
        )

    console.print(table)
    console.print()


def print_review_schedule(items: List[Any]) -> None:
    console.print("\n[bold cyan]⚡ TODAY'S KNOWLEDGE REVISION & SPACED REPETITION[/bold cyan]\n")

    if not items:
        console.print("[bold green]✓ All caught up! No concepts due for revision today.[/]\n")
        return

    table = Table(title="Concepts Due For Active Recall", border_style="yellow")
    table.add_column("#", style="dim", width=4)
    table.add_column("Topic / Concept", style="bold white", width=28)
    table.add_column("Category", style="cyan", width=22)
    table.add_column("Current Mastery", style="green", width=18)
    table.add_column("Interval", style="yellow", width=12)

    for i, it in enumerate(items):
        prog_bar = "█" * int(it.mastery_level * 10) + "░" * (10 - int(it.mastery_level * 10))
        prog_txt = f"[{prog_bar}] {int(it.mastery_level * 100)}%"
        table.add_row(
            str(i + 1),
            it.name,
            it.category.value.upper(),
            prog_txt,
            f"Every {it.review_interval_days}d",
        )

    console.print(table)
    console.print()


def print_learning_result(result: Any) -> None:
    console.print("\n[bold cyan]🧠 KNOWLEDGE & SKILL SYNTHESIZED[/bold cyan]\n")

    content = (
        f"[bold white]Topic:[/] [green]{result.topic}[/green]\n"
        f"[bold white]Category:[/] [cyan]{result.category.value.upper()}[/cyan]\n"
        f"[bold white]Concepts Indexed:[/] {', '.join(result.concepts)}\n"
    )
    if result.skills_mastered:
        content += f"[bold white]Skills Acquired:[/] [yellow]{', '.join(result.skills_mastered)}[/yellow]\n"
    if result.related_to:
        content += f"[bold white]Graph Connections:[/] [dim]{', '.join(result.related_to)}[/dim]\n"

    console.print(Panel(
        content,
        title="Knowledge Ingestion & Long-Term Memory Synced",
        border_style="green",
        padding=(1, 2),
    ))
    console.print()


def print_daily_plan(plan: Any) -> None:
    console.print(f"\n[bold cyan]📋 RAJ OS EXECUTIVE DAILY OPERATIONAL PLAN — {plan.date_str}[/bold cyan]\n")

    # Top 3 Priorities
    p_table = Table(title="🔥 Today's Top Priorities", border_style="green")
    p_table.add_column("Rank", style="bold yellow", width=6)
    p_table.add_column("Priority Mission / Task", style="bold white", width=34)
    p_table.add_column("Score", style="cyan", width=8)
    p_table.add_column("Time Block", style="magenta", width=16)
    p_table.add_column("Strategic Rationale", style="dim white")

    for it in plan.top_priorities:
        p_table.add_row(
            it.rank.value if hasattr(it.rank, 'value') else str(it.rank),
            it.title,
            f"{int(it.priority_score * 100)}%",
            it.time_block or "Unscheduled",
            it.reason,
        )
    console.print(p_table)
    console.print()

    # Deep work schedule
    if plan.deep_work_blocks:
        s_panel = "\n".join(f"[bold white]{b}[/bold white]" for b in plan.deep_work_blocks)
        console.print(Panel(s_panel, title="⚡ Recommended Deep Work Time Blocks", border_style="cyan", padding=(1, 2)))
        console.print()

    # Avoid list / Guardrails
    if plan.avoided_tasks:
        a_content = "\n".join(f"[bold red]✗ Avoid:[/] [dim]{a}[/dim]" for a in plan.avoided_tasks)
        console.print(Panel(a_content, title="🛑 Low-Alignment Distractions To Avoid", border_style="red", padding=(1, 2)))
        console.print()


def print_executive_briefing(briefing: Any) -> None:
    console.print(f"\n[bold cyan]🌅 MORNING EXECUTIVE BRIEFING — {briefing.date_str}[/bold cyan]\n")

    content = f"[bold white]{briefing.greeting}[/bold white]\n\n"
    content += f"[italic cyan]{briefing.mission_statement}[/italic cyan]\n\n"
    content += f"[bold yellow]Current Strategic Consistency Streak:[/] [bold green]{briefing.consistency_streak} Days[/bold green] 🔥\n\n"
    content += "[bold white]Today's Mission Priorities:[/bold white]\n"

    for it in briefing.top_priorities:
        rank_val = it.rank.value if hasattr(it.rank, 'value') else str(it.rank)
        content += f"  [bold green]🔥 {rank_val}:[/] [bold white]{it.title}[/] [dim]({it.time_block})[/]\n"
        if it.reason:
            content += f"     [dim yellow]Reason:[/] {it.reason}\n"

    if briefing.avoid_list:
        content += "\n[bold red]Distractions To Avoid Today:[/bold red]\n"
        for a in briefing.avoid_list:
            content += f"  [dim red]• {a}[/dim red]\n"

    console.print(Panel(
        content,
        title="RAJ OS Executive Daily Intelligence",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_daily_reflection(reflection: Any) -> None:
    console.print(f"\n[bold cyan]🌙 EVENING REFLECTION & PROGRESS AUDIT — {reflection.date_str}[/bold cyan]\n")

    c_score = int(reflection.consistency_score * 100)
    score_color = "bold green" if c_score >= 80 else ("bold yellow" if c_score >= 50 else "bold red")

    content = f"[bold white]Daily Consistency Score:[/] [{score_color}]{c_score}%[/]\n\n"

    content += "[bold green]✓ Completed Deliverables:[/bold green]\n"
    if reflection.completed_tasks:
        for t in reflection.completed_tasks:
            content += f"  [green]• {t}[/green]\n"
    else:
        content += "  [dim]None recorded[/dim]\n"

    if reflection.failed_or_deferred_tasks:
        content += "\n[bold yellow]⚠ Deferred / Incomplete Tasks:[/bold yellow]\n"
        for t in reflection.failed_or_deferred_tasks:
            content += f"  [yellow]• {t}[/yellow]\n"

    if reflection.lessons_learned:
        content += "\n[bold cyan]🧠 Lessons & Insights Learned:[/bold cyan]\n"
        for l in reflection.lessons_learned:
            content += f"  [cyan]• {l}[/cyan]\n"

    if reflection.blockers:
        content += "\n[bold red]🛑 Encountered Blockers:[/bold red]\n"
        for b in reflection.blockers:
            content += f"  [red]• {b}[/red]\n"

    console.print(Panel(
        content,
        title=f"Evening Retrospective ({c_score}% Consistent)",
        border_style="green" if c_score >= 80 else "yellow",
        padding=(1, 2),
    ))
    console.print()


def print_agents_dashboard(profiles: List[Any]) -> None:
    console.print("\n[bold cyan]🤖 RAJ OS SPECIALIZED SUBAGENT REGISTRY[/bold cyan]\n")

    table = Table(title="Internal Ephemeral Worker Subagents", border_style="cyan")
    table.add_column("Agent Name", style="bold white", width=28)
    table.add_column("Type", style="cyan", width=18)
    table.add_column("Permission Ring", style="yellow", width=18)
    table.add_column("Status", style="green", width=14)
    table.add_column("Purpose", style="dim white")

    for p in profiles:
        table.add_row(
            p.name,
            p.agent_type.value.upper() if hasattr(p.agent_type, 'value') else str(p.agent_type),
            p.permission_ring.value.upper() if hasattr(p.permission_ring, 'value') else str(p.permission_ring),
            p.status.value.upper() if hasattr(p.status, 'value') else str(p.status),
            p.purpose,
        )

    console.print(table)
    console.print()


def print_research_summary(result: Any) -> None:
    console.print(f"\n[bold cyan]🔎 TECHNICAL RESEARCH SYNTHESIS — {result.topic}[/bold cyan]\n")

    content = f"[bold white]{result.summary}[/bold white]\n\n"
    content += "[bold yellow]Key Technical Insights:[/bold yellow]\n"
    for ins in result.key_insights:
        content += f"  [green]•[/green] {ins}\n"

    content += "\n[bold cyan]Information Sources:[/bold cyan]\n"
    for s in result.sources:
        content += f"  [dim]• {s}[/dim]\n"

    console.print(Panel(
        content,
        title=f"Research Agent Output: {result.topic}",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_learning_path(result: Any) -> None:
    console.print(f"\n[bold cyan]📚 PERSONAL LEARNING ROADMAP — {result.goal}[/bold cyan]\n")

    content = f"[bold white]Current Assessment:[/] [cyan]{result.current_level}[/cyan]\n"
    content += f"[bold white]Estimated Duration:[/] [green]{result.estimated_weeks} Weeks[/green]\n\n"
    content += "[bold yellow]Recommended Curriculum Progression:[/bold yellow]\n"

    for step in result.recommended_path:
        content += f"  [bold white]{step['stage']}:[/] [dim white]{step['focus']}[/dim white]\n"

    content += "\n[bold green]Actionable Milestones:[/bold green]\n"
    for m in result.key_milestones:
        content += f"  [bold green]✓[/bold green] {m}\n"

    console.print(Panel(
        content,
        title=f"Learning Coach Roadmap: {result.goal}",
        border_style="yellow",
        padding=(1, 2),
    ))
    console.print()


def print_audit_report(report: Any) -> None:
    console.print("\n[bold cyan]🩺 RAJ OS COMPLETE SYSTEM INTEGRITY AUDIT[/bold cyan]\n")

    pct = int(report.overall_score * 100)
    score_color = "bold green" if pct >= 85 else ("bold yellow" if pct >= 60 else "bold red")

    content = f"[bold white]System Integrity Score:[/] [{score_color}]{pct}%[/]\n\n"
    content += f"[bold white]Database Integrity:[/] [green]{report.database_status}[/green]\n"
    content += f"[bold white]Memory Entries Indexed:[/] [cyan]{report.memory_count} records[/cyan]\n"
    content += f"[bold white]Security Boundaries:[/] [green]{report.security_status}[/green]\n"
    content += f"[bold white]Workspace Status:[/] [green]{report.workspace_status}[/green]\n\n"

    content += "[bold yellow]Model Providers:[/bold yellow]\n"
    for p, ok in report.provider_status.items():
        status_icon = "[bold green]✓ Active[/bold green]" if ok else "[bold red]✗ Offline[/bold red]"
        content += f"  • {p}: {status_icon}\n"

    if report.issues:
        content += "\n[bold red]Detected Warnings / Issues:[/bold red]\n"
        for iss in report.issues:
            content += f"  [red]⚠ {iss}[/red]\n"
    else:
        content += "\n[bold green]✓ All core subsystems operating optimally.[/bold green]\n"

    console.print(Panel(
        content,
        title=f"RAJ OS Health Report (Score: {pct}%)",
        border_style="green" if pct >= 85 else "yellow",
        padding=(1, 2),
    ))
    console.print()


def print_autonomy_dashboard(summary: Dict[str, Any]) -> None:
    console.print("\n[bold cyan]⚡ RAJ OS AUTONOMOUS BACKGROUND INTELLIGENCE STATUS[/bold cyan]\n")

    status_str = summary.get("scheduler_status", "ACTIVE")
    status_color = "bold green" if status_str == "ACTIVE" else "bold yellow"

    content = f"[bold white]Scheduler Mode:[/] [{status_color}]{status_str}[/{status_color}]\n"
    content += f"[bold white]System State:[/] [bold green]{summary.get('system_state', 'Healthy')}[/bold green]\n"
    content += f"[bold white]Last Event Triggered:[/] [bold cyan]{summary.get('last_event', 'None')}[/bold cyan]\n\n"

    content += "[bold yellow]Registered Autonomous Background Jobs:[/bold yellow]\n"
    for j in summary.get("registered_jobs", []):
        content += f"  [green]✓[/green] [bold white]{j['name']}[/bold white] [dim]({j['schedule']})[/dim] — [green]{j['status']}[/green]\n"

    console.print(Panel(
        content,
        title="RAJ OS Ambient Autonomy Nervous System",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_events_dashboard(events: List[Any]) -> None:
    console.print("\n[bold cyan]📡 RAJ OS RECENT AUTONOMY EVENT STREAM[/bold cyan]\n")

    if not events:
        console.print("[dim yellow]No recent autonomy events logged.[/dim yellow]\n")
        return

    table = Table(title="Autonomous Event Bus Stream", border_style="cyan")
    table.add_column("Event Type", style="bold white", width=30)
    table.add_column("Source", style="cyan", width=18)
    table.add_column("Priority", style="yellow", width=12)
    table.add_column("Payload Summary", style="dim white")

    for e in events:
        evt_type = e.event_type.value if hasattr(e.event_type, "value") else str(e.get("event_type", ""))
        source = e.source if hasattr(e, "source") else str(e.get("source", ""))
        priority = e.priority.value if hasattr(e.priority, "value") else str(e.get("priority", ""))
        payload = e.payload if hasattr(e, "payload") else e.get("payload", {})
        payload_str = str(payload)[:60]

        table.add_row(evt_type, source, priority, payload_str)

    console.print(table)
    console.print()


def print_document_index_result(result: Dict[str, Any]) -> None:
    status = result.get("status", "unknown").upper()
    status_style = "green" if status == "INDEXED" else "yellow" if status == "SKIPPED" else "red"

    if result.get("status") == "completed":
        # Batch directory result
        content = (
            f"[bold white]Target Directory:[/] [cyan]{result.get('directory', '')}[/]\n"
            f"[bold white]Status:[/] [{status_style}]{status}[/{status_style}]\n"
            f"[bold white]Files Ingested:[/] [bold green]{result.get('indexed_count', 0)}[/bold green]\n"
            f"[bold white]Files Skipped (Unchanged):[/] [bold yellow]{result.get('skipped_count', 0)}[/bold yellow]\n"
        )
        if result.get("errors"):
            content += f"[bold red]Errors:[/] {len(result['errors'])} files failed\n"
        console.print(Panel(
            content,
            title="📄 Document Ingestion Batch Complete",
            border_style="cyan",
            padding=(1, 2),
        ))
        console.print()
        return

    content = (
        f"[bold white]File:[/] [bold cyan]{result.get('file_name', 'Unknown')}[/bold cyan]\n"
        f"[bold white]Status:[/] [{status_style}]{status}[/{status_style}]\n"
        f"[bold white]Chunks Created:[/] [bold green]{result.get('total_chunks', 0)}[/bold green]\n"
        f"[bold white]Sensitivity Level:[/] [bold yellow]{result.get('sensitivity', 'SAFE')}[/bold yellow]\n"
        f"[bold white]Assigned Ring:[/] [bold magenta]Ring {result.get('permission_ring', 1)}[/bold magenta]\n"
    )
    if result.get("reason"):
        content += f"[dim]Note: {result.get('reason')}[/dim]\n"

    console.print(Panel(
        content,
        title="📄 Document Indexing Report",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_document_search_results(query: str, results: List[Any]) -> None:
    console.print(f"\n[bold cyan]🔍 DOCUMENT BRAIN SEARCH RESULTS FOR:[/] [bold white]\"{query}\"[/]\n")

    if not results:
        console.print("[dim yellow]No indexed document chunks matched your query.[/dim yellow]\n")
        return

    table = Table(title="Matching Document Chunks (Hybrid BM25 + Knowledge Graph)", border_style="cyan")
    table.add_column("Document", style="bold white", width=22)
    table.add_column("Section / Header", style="cyan", width=24)
    table.add_column("Relevance", style="bold green", width=12)
    table.add_column("Content Snippet", style="dim white")

    for r in results:
        fname = r.file_name if hasattr(r, "file_name") else str(r.get("file_name", ""))
        hpath = (r.header_path if hasattr(r, "header_path") else str(r.get("header_path", ""))) or "General"
        score = f"{int((r.relevance_score if hasattr(r, 'relevance_score') else r.get('relevance_score', 0.0)) * 100)}%"
        content = r.content if hasattr(r, "content") else str(r.get("content", ""))
        snippet = " ".join(content.split())[:90] + ("..." if len(content) > 90 else "")

        table.add_row(fname, hpath[:24], score, snippet)

    console.print(table)
    console.print()


def print_document_ask_result(result: Any) -> None:
    query = result.query if hasattr(result, "query") else str(result.get("query", ""))
    docs = result.documents_consulted if hasattr(result, "documents_consulted") else result.get("documents_consulted", [])
    confidence = int((result.relevance_score if hasattr(result, "relevance_score") else result.get("relevance_score", 0.9)) * 100)
    direct_answer = result.direct_answer if hasattr(result, "direct_answer") else result.get("direct_answer", "")
    findings = result.key_findings if hasattr(result, "key_findings") else result.get("key_findings", [])

    content = f"[bold white]Query:[/] [cyan]{query}[/cyan]\n"
    content += f"[bold white]Consulted Documents:[/] [bold green]{', '.join(docs) if docs else 'None'}[/bold green]\n"
    content += f"[bold white]Confidence Score:[/] [bold magenta]{confidence}%[/bold magenta]\n\n"
    content += f"[bold white]Direct Answer:[/]\n{direct_answer}\n\n"

    if findings:
        content += "[bold yellow]Key Extracted Findings:[/bold yellow]\n"
        for f in findings:
            content += f"  • [white]{f}[/white]\n"

    console.print(Panel(
        content,
        title="📑 Document Intelligence Analyst Synthesis (Ring 1)",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_document_dashboard(summary: Dict[str, Any]) -> None:
    console.print("\n[bold cyan]📚 RAJ OS PERSONAL DOCUMENT INTELLIGENCE BRAIN[/bold cyan]\n")

    # Metrics Panel
    metrics_text = (
        f"[bold white]Total Indexed Documents:[/] [bold green]{summary.get('total_documents', 0)}[/bold green]  │  "
        f"[bold white]Total Chunks:[/] [bold cyan]{summary.get('total_chunks', 0)}[/bold cyan]  │  "
        f"[bold white]Knowledge Concepts:[/] [bold yellow]{summary.get('total_concepts', 0)}[/bold yellow]  │  "
        f"[bold white]Sensitive Docs:[/] [bold red]{summary.get('sensitive_documents', 0)}[/bold red]"
    )
    console.print(Panel(metrics_text, border_style="cyan", padding=(0, 2)))
    console.print()

    docs = summary.get("recent_documents", [])
    if not docs:
        console.print("[dim yellow]No documents indexed yet. Use 'raj doc index <path>' to index files.[/dim yellow]\n")
        return

    table = Table(title="Indexed Document Catalog", border_style="cyan")
    table.add_column("File Name", style="bold white", width=26)
    table.add_column("Type", style="cyan", width=10)
    table.add_column("Chunks", style="magenta", width=8)
    table.add_column("Ring", style="bold yellow", width=8)
    table.add_column("Sensitivity", style="bold", width=14)
    table.add_column("Indexed At", style="dim", width=20)

    for d in docs:
        fname = d.get("file_name", "Unknown")
        ftype = d.get("file_type", "").upper()
        chunks = str(d.get("total_chunks", 0))
        ring = f"Ring {d.get('permission_ring', 1)}"
        is_sens = d.get("is_sensitive", False)
        sens_style = "red" if is_sens else "green"
        sens_text = "SENSITIVE" if is_sens else "SAFE"
        ts = str(d.get("indexed_at", ""))[:19]

        table.add_row(fname, ftype, chunks, ring, f"[{sens_style}]{sens_text}[/{sens_style}]", ts)

    console.print(table)
    console.print()


def print_web_search_results(query: str, results: List[Dict[str, Any]]) -> None:
    """Render structured web search results."""
    console.print(f"\n[bold cyan]🌐 RAJ OS WEB SEARCH RESULTS[/bold cyan] [dim](Query: '{query}')[/dim]\n")

    if not results:
        console.print("[dim yellow]No search results found.[/dim yellow]\n")
        return

    table = Table(title=f"Web Intelligence Search — {len(results)} Results", border_style="cyan")
    table.add_column("#", style="dim", width=4)
    table.add_column("Title", style="bold white", width=30)
    table.add_column("Domain / Source", style="cyan", width=22)
    table.add_column("Trust", style="bold green", width=12)
    table.add_column("Snippet Preview", style="dim white", width=45)

    for i, r in enumerate(results):
        title = r.get("title", "Untitled")[:28]
        domain = r.get("domain", "") or r.get("url", "")[:20]
        trust = str(r.get("trust_level", "VERIFIED"))
        trust_badge = f"[bold green]{trust}[/bold green]" if "OFFICIAL" in trust or "VERIFIED" in trust else f"[dim yellow]{trust}[/dim yellow]"
        snippet = r.get("snippet", "")[:42] + ("..." if len(r.get("snippet", "")) > 42 else "")
        table.add_row(str(i + 1), title, domain, trust_badge, snippet)

    console.print(table)
    console.print()


def print_web_browse_result(result: Any) -> None:
    """Render browser extraction and DOM analysis panel."""
    def _get(key, default=""):
        if isinstance(result, dict):
            return result.get(key, default)
        return getattr(result, key, default)

    url = _get("url", "")
    title = _get("title", "")
    domain = _get("domain", "")
    summary = _get("summary", "")
    text = _get("markdown_text", "")
    screenshot = _get("screenshot_path", None)
    ingested = _get("ingested_to_brain", False)

    content = Text()
    content.append("URL:\n", style="bold cyan")
    content.append(f"{url}\n\n", style="underline white")

    content.append("Engine:\n", style="bold cyan")
    content.append("Brave Chromium (Isolated Profile)\n\n", style="bold magenta")

    content.append("Content:\n", style="bold cyan")
    preview = summary or text[:350].replace("\n", " ").strip()
    if len(preview) > 350:
        preview = preview[:350] + "..."
    content.append(f"{preview}\n\n", style="white")

    content.append("Brain Sync:\n", style="bold cyan")
    if ingested:
        content.append("✓ Document Brain (FTS5 BM25 Indexed)\n", style="green")
        content.append("✓ Knowledge Graph (Concepts Extracted)\n", style="green")
        content.append("✓ Semantic Memory (Permanent Ingestion)\n\n", style="green")
    else:
        content.append("✗ Not ingested\n\n", style="dim yellow")

    content.append("Screenshot:\n", style="bold cyan")
    if screenshot:
        content.append(f"✓ saved ({screenshot})\n", style="green")
    else:
        content.append("— none\n", style="dim white")

    console.print(Panel(
        content,
        title=f"🌐 Brave Browser Navigation ❯ {title or domain or 'Web Page'}",
        border_style="bright_blue",
        padding=(1, 2),
    ))
    console.print()


def print_web_research_synthesis(topic: str, synthesis: str, key_findings: List[str], sources: List[str], confidence: float = 0.90) -> None:
    """Render comprehensive web research synthesis panel."""
    console.print(f"\n[bold cyan]🔬 RAJ OS AUTONOMOUS WEB RESEARCH SYNTHESIS[/bold cyan]\n")

    content = Text()
    content.append(f"Topic: {topic}\n", style="bold white")
    content.append(f"Confidence Score: {int(confidence * 100)}%  │  Sources Consulted: {len(sources)}\n\n", style="bold green")

    content.append("Synthesis:\n", style="bold cyan")
    content.append(f"{synthesis}\n\n", style="white")

    if key_findings:
        content.append("Key Findings:\n", style="bold yellow")
        for i, f in enumerate(key_findings):
            content.append(f"  {i+1}. {f}\n", style="white")
        content.append("\n")

    if sources:
        content.append("Sources Consulted:\n", style="bold magenta")
        for s in sources[:5]:
            content.append(f"  • {s}\n", style="dim cyan")

    console.print(Panel(
        content,
        title=f"Autonomous Web Research ❯ {topic}",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_fact_check_report(report: Any) -> None:
    """Render FactCheckerAgent evaluation report."""
    def _get(key, default=None):
        if isinstance(report, dict):
            return report.get(key, default)
        return getattr(report, key, default)

    claim = _get("claim", "")
    verdict = _get("verdict", "VERIFIED")
    verdict_str = verdict.value if hasattr(verdict, "value") else str(verdict)
    confidence = _get("confidence", 0.90) or 0.90
    evidence = _get("supporting_evidence", []) or []
    reasoning = _get("reasoning", "")
    sources = _get("source_urls", []) or []

    content = Text()
    content.append("Claim: ", style="bold white")
    content.append(f'"{claim}"\n', style="italic white")

    verdict_style = "bold green" if "VERIFIED" in verdict_str else "bold red" if "CONTRADICTED" in verdict_str else "bold yellow"
    content.append("Verdict: ", style="bold white")
    content.append(f"[{verdict_str}]", style=verdict_style)
    content.append(f"  (Confidence: {int(confidence * 100)}%)\n\n", style="bold cyan")

    content.append("Reasoning:\n", style="bold cyan")
    content.append(f"{reasoning}\n\n", style="white")

    if evidence:
        content.append("Corroborating Evidence:\n", style="bold yellow")
        for e in evidence[:4]:
            content.append(f"  • {e}\n", style="dim white")
        content.append("\n")

    if sources:
        content.append("Sources Cross-Referenced:\n", style="bold magenta")
        for s in sources[:4]:
            content.append(f"  • {s}\n", style="dim cyan")

    console.print(Panel(
        content,
        title="🛡️ Fact Checker Agent ❯ Factual Claim Verification",
        border_style="bright_blue",
        padding=(1, 2),
    ))
    console.print()


def print_browser_dashboard(summary: Dict[str, Any]) -> None:
    """Render Browser Intelligence status dashboard."""
    console.print("\n[bold cyan]🌐 RAJ OS AUTONOMOUS BROWSER INTELLIGENCE DASHBOARD[/bold cyan]\n")

    # Metrics Panel
    metrics_text = (
        f"[bold white]Engine:[/] [bold magenta]Brave Chromium CDP[/bold magenta]  │  "
        f"[bold white]Total Visited Pages:[/] [bold green]{summary.get('total_visited_pages', 0)}[/bold green]  │  "
        f"[bold white]Search Queries:[/] [bold cyan]{summary.get('total_searches', 0)}[/bold cyan]  │  "
        f"[bold white]Research Insights:[/] [bold yellow]{summary.get('total_insights', 0)}[/bold yellow]"
    )
    console.print(Panel(metrics_text, border_style="cyan", padding=(0, 2)))
    console.print()

    pages = summary.get("recent_pages", [])
    if not pages:
        console.print("[dim yellow]No web pages visited yet. Use 'raj web browse <url>' or 'raj web search <query>'.[/dim yellow]\n")
        return

    table = Table(title="Recent Web Intelligence History", border_style="cyan")
    table.add_column("Domain / URL", style="bold white", width=30)
    table.add_column("Title", style="cyan", width=26)
    table.add_column("Trust", style="bold green", width=12)
    table.add_column("Ring", style="yellow", width=8)
    table.add_column("Visited At", style="dim", width=20)

    for p in pages:
        domain = p.get("domain", "") or p.get("url", "")[:28]
        title = p.get("title", "")[:24] or "Web Resource"
        trust = str(p.get("trust_level", "VERIFIED"))
        ring = f"Ring {p.get('permission_ring', 1)}"
        ts = str(p.get("visited_at", ""))[:19]
        table.add_row(domain, title, trust, ring, ts)

    console.print(table)
    console.print()


def print_user_prompt() -> str:
    return console.input("\n[bold green]Raj ❯ [/bold green]")

