# RAJ OS — Visual Identity & Design System

## 1. Aesthetic Theme

- **Concept**: Futuristic Sovereign AI Operating System
- **Tone**: Technical, minimal, precise, high-agency, professional developer dashboard.
- **Style Invariants**: High information density, clean terminal layout, structured tables, visual ASCII/Unicode telemetry badges, and clear separation of cognitive tiers.

---

## 2. Color Palette & Typography

### Color Palette
| Role | Color Name | Hex Code | Terminal / Rich Code | Usage |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Background** | Deep Sovereign Black | `#0A0D14` | `black` / `on black` | Base terminal canvas, primary panels |
| **Secondary Accent** | Electric Blue | `#0066FF` | `bright_blue` / `blue` | System borders, kernel telemetry, headers |
| **Highlight Accent** | Neon Cyan | `#00F0FF` | `bold cyan` | System prompts, active model badges, identity badges |
| **Success State** | Cyberpunk Green | `#00FF66` | `bold green` | Passed health checks, verified proposals, active models |
| **Warning State** | High-Voltage Yellow| `#FFCC00` | `bold yellow` | Fallback warnings, uncommitted changes, confirmation alerts |
| **Error / Critical** | Laser Red | `#FF3366` | `bold red` | Ring 4 blocks, syntax errors, tool failures |

### Typography
- **Headings & Badges**: Clean geometric monospace (`JetBrains Mono`, `SF Mono`, `Fira Code`).
- **Body & Reasoning Output**: High-legibility modern sans/mono hybrid.
- **Code Blocks**: Formatted GitHub-flavored markdown with syntax highlighting.

---

## 3. Terminal UI Layout Guidelines (`apps/cli/ui.py`)

1. **System Banner**:
   - Compact 2-line header displaying system version, sovereign mode, and detected hardware (e.g. `Metal Apple Silicon`).
2. **Context & Execution Badges**:
   - Single-line telemetry badges indicating model name, provider, latency in ms, token usage, and cost:
     `[bold cyan]🧠 Route:[/] [green]ollama (qwen2.5:7b)[/] | [dim]Latency: 350ms | Cost: Free[/]`
3. **Multi-Column Dashboard Tables**:
   - Clean border styling (`border_style="cyan"`), distinct bold white attribute columns, and color-coded status badges.
4. **Structured Decision & Reflection Panels**:
   - Multi-dimensional scores presented with visual bar percentages and pros/cons tradeoff tables.
