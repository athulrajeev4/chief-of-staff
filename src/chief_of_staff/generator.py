"""Workspace generator — renders Jinja2 templates into OpenClaw workspace files.

Takes a Config object and produces a complete workspace directory with all
Markdown files, skills, and openclaw.json, tailored to the PM's feature flags.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from chief_of_staff.config import Config

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "workspace" / "templates"
STATIC_SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"

WORKSPACE_TEMPLATES = [
    "AGENTS.md.j2",
    "BOOT.md.j2",
    "HEARTBEAT.md.j2",
    "IDENTITY.md.j2",
    "MEMORY.md.j2",
    "SOUL.md.j2",
    "TOOLS.md.j2",
    "USER.md.j2",
    "openclaw.json.j2",
]

CORE_SKILLS = [
    "chief-of-staff-fetch",
    "meeting-processor",
    "morning-brief",
    "pm-notebook",
    "kaizen",
]

FEATURE_SKILLS: dict[str, str] = {
    "sprint_tracking": "sprint-tracker",
    "customer_feedback": "customer-signals",
    "competitive_intel": "competitive-intel",
    "roadmap_jpd": "roadmap-tracker",
}

MEMORY_DIRS: list[str] = [
    "people",
    "projects",
    "briefs",
    "kaizen",
]

FEATURE_MEMORY_DIRS: dict[str, str] = {
    "sprint_tracking": "sprints",
    "customer_feedback": "signals",
    "competitive_intel": "competitors",
    "roadmap_jpd": "roadmap",
    "decision_log": "decisions",
}


def _make_counter(start: int = 0):
    """Return a callable that increments and returns a counter each call."""
    state = {"n": start}

    def counter() -> int:
        state["n"] += 1
        return state["n"]

    return counter


def _build_jinja_env(templates_dir: Path | None = None) -> Environment:
    """Create a Jinja2 Environment pointed at the templates directory."""
    tdir = templates_dir or TEMPLATES_DIR
    env = Environment(
        loader=FileSystemLoader(str(tdir)),
        autoescape=select_autoescape([]),
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return env


def _template_context(config: Config) -> dict[str, Any]:
    """Build the Jinja2 context dict from a Config object."""
    return {
        "config": config,
        "program_counter": _make_counter(start=4),
        "step_counter": _make_counter(start=3),
    }


def render_template(
    template_name: str,
    config: Config,
    *,
    templates_dir: Path | None = None,
) -> str:
    """Render a single template file and return the result as a string."""
    env = _build_jinja_env(templates_dir)
    tmpl = env.get_template(template_name)
    ctx = _template_context(config)
    return tmpl.render(**ctx)


def render_skill_template(
    skill_name: str,
    config: Config,
    *,
    templates_dir: Path | None = None,
) -> str | None:
    """Render a skill template. Returns None if the template doesn't exist."""
    tdir = templates_dir or TEMPLATES_DIR
    skill_template = f"skills/{skill_name}/SKILL.md.j2"
    template_path = tdir / "skills" / skill_name / "SKILL.md.j2"
    if not template_path.exists():
        return None
    env = _build_jinja_env(tdir)
    tmpl = env.get_template(skill_template)
    ctx = _template_context(config)
    return tmpl.render(**ctx)


def generate_workspace(
    config: Config,
    output_dir: Path,
    *,
    templates_dir: Path | None = None,
    static_skills_dir: Path | None = None,
) -> dict[str, list[str]]:
    """Render all templates and write a complete workspace to *output_dir*.

    Returns a summary dict with keys 'files', 'skills', 'memory_dirs' listing
    what was generated.
    """
    tdir = templates_dir or TEMPLATES_DIR
    sdir = static_skills_dir or STATIC_SKILLS_DIR

    output_dir.mkdir(parents=True, exist_ok=True)

    generated_files: list[str] = []
    generated_skills: list[str] = []
    generated_memory: list[str] = []

    for tmpl_name in WORKSPACE_TEMPLATES:
        out_name = tmpl_name.removesuffix(".j2")
        content = render_template(tmpl_name, config, templates_dir=tdir)
        (output_dir / out_name).write_text(content)
        generated_files.append(out_name)

    skills_out = output_dir / "skills"
    skills_out.mkdir(exist_ok=True)

    for skill_name in CORE_SKILLS:
        src = sdir / skill_name / "SKILL.md"
        if src.exists():
            dest = skills_out / skill_name
            dest.mkdir(exist_ok=True)
            shutil.copy2(src, dest / "SKILL.md")
            generated_skills.append(skill_name)
        else:
            rendered = render_skill_template(skill_name, config, templates_dir=tdir)
            if rendered is not None:
                dest = skills_out / skill_name
                dest.mkdir(exist_ok=True)
                (dest / "SKILL.md").write_text(rendered)
                generated_skills.append(skill_name)

    for flag, skill_name in FEATURE_SKILLS.items():
        if not getattr(config.features, flag, False):
            continue
        rendered = render_skill_template(skill_name, config, templates_dir=tdir)
        if rendered is not None:
            dest = skills_out / skill_name
            dest.mkdir(exist_ok=True)
            (dest / "SKILL.md").write_text(rendered)
            generated_skills.append(skill_name)
        else:
            src = sdir / skill_name / "SKILL.md"
            if src.exists():
                dest = skills_out / skill_name
                dest.mkdir(exist_ok=True)
                shutil.copy2(src, dest / "SKILL.md")
                generated_skills.append(skill_name)

    memory_out = output_dir / "memory"
    memory_out.mkdir(exist_ok=True)

    for dirname in MEMORY_DIRS:
        (memory_out / dirname).mkdir(exist_ok=True)
        generated_memory.append(dirname)

    for flag, dirname in FEATURE_MEMORY_DIRS.items():
        if getattr(config.features, flag, False):
            (memory_out / dirname).mkdir(exist_ok=True)
            generated_memory.append(dirname)

    follow_ups = memory_out / "follow-ups.md"
    if not follow_ups.exists():
        follow_ups.write_text("# Follow-ups\n\n<!-- Active follow-ups tracked here -->\n")

    return {
        "files": generated_files,
        "skills": generated_skills,
        "memory_dirs": generated_memory,
    }
