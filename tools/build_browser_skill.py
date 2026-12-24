#!/usr/bin/env python3
"""Build the Poneglyph skill package for AI chats without a shell.

Writes `poneglyph-skill.zip` for upload to Claude (claude.ai) or the Gemini app.
The two services want different ZIP layouts, so the layout is chosen with
`--target`:

* `claude`: one top folder `poneglyph/` that holds `SKILL.md` and the other files.
* `gemini`: `SKILL.md` and the other files directly in the ZIP root.

The content comes only from files tracked by git at HEAD.

The Claude package holds SKILL.md with short instructions, a catalog of every
bundled skill split by topic (name, short description, status, full raw URL),
the full text of the skills marked `verified`, and the MIT license as
LICENSE.md.

The Gemini package is self-contained: SKILL.md with short instructions, an
overview `index.md`, index parts that name the file and heading of every
included skill, topic files `skills/` with the full text of each included
skill and its reference files, and LICENSE.md. Nothing in it tells the reader
to load anything from the web. Skills in GEMINI_OMITTED are left out and
named with a reason in SKILL.md and index.md.

The build is reproducible: entries are sorted and get a fixed timestamp, so the
same input gives the same bytes. The result is checked against the upload
limits; on a violation the script prints the problem and exits with 1.

Standard library only, Python 3.10+.

    python3 tools/build_browser_skill.py                 # both targets into dist/
    python3 tools/build_browser_skill.py --target gemini --out-dir /tmp/pkg
"""

from __future__ import annotations

import argparse
import io
import json
import posixpath
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIBRARY = "src/poneglyph/skill_library"
RAW_BASE = "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/" + LIBRARY + "/"
SKILL_NAME = "poneglyph"
TARGETS = ("claude", "gemini")
ZIP_NAME = "poneglyph-skill.zip"

# Upload limits. The strictest value of the two services is used.
MAX_FILES = 100
MAX_TOTAL_BYTES = 100 * 1024 * 1024
MAX_SKILL_MD_BYTES = 10 * 1024 * 1024
MAX_NAME_CHARS = 64
MAX_DESCRIPTION_CHARS = 1024
ALLOWED_SUFFIXES = {".md"}

# Topics come from the fixed table TOPICS below. A catalog file larger than
# MAX_CATALOG_BYTES is split by sub-topic.
OTHER = "other"
MAX_CATALOG_BYTES = 60 * 1024
MAX_OTHER_SKILLS = 60

SHORT_DESCRIPTION_CHARS = 200
ZIP_TIME = (1980, 1, 1, 0, 0, 0)
TOP_LEVEL = {"SKILL.md", "catalog", "verified", "LICENSE.md"}

DESCRIPTION = (
    "Use this when a task may have a known procedure, for example household, health, "
    "finance, admin, travel or software work such as software security, APIs and databases, "
    "to find a matching how-to skill in the Poneglyph catalog of {count} skills and read it "
    "before answering. The catalog lists each skill with a short description and its full raw address."
)


class BuildError(Exception):
    """The package cannot be built or breaks a limit."""


# ---------------------------------------------------------------- reading


def tracked_files(repo: Path) -> list[str]:
    """Paths tracked by git at HEAD, so untracked or ignored files never get in."""
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "ls-tree", "-r", "-z", "--name-only", "HEAD"],
            check=True, capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise BuildError(f"cannot list git-tracked files in {repo}: {exc}") from exc
    return sorted(p for p in out.decode("utf-8").split("\0") if p)


def head_files(repo: Path, paths: list[str]) -> dict[str, bytes]:
    """Content of the paths at HEAD, read with one git process (a process per file is slow on Windows)."""
    request = "".join(f"HEAD:{path}\n" for path in paths).encode("utf-8")
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "--batch"], input=request, check=True, capture_output=True
        ).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise BuildError(f"cannot read files from HEAD in {repo}: {exc}") from exc
    files: dict[str, bytes] = {}
    pos = 0
    for path in paths:
        end = out.index(b"\n", pos)
        header = out[pos:end].split(b" ")
        if len(header) != 3 or header[1] != b"blob":
            raise BuildError(f"cannot read {path} from HEAD")
        start = end + 1
        pos = start + int(header[2])
        files[path] = out[start:pos]
        pos += 1  # newline after the content
    return files


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        try:
            return str(json.loads(raw))
        except ValueError:
            return raw[1:-1]
    if len(raw) >= 2 and raw[0] == raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def parse_frontmatter(text: str) -> tuple[dict[str, str], dict[str, str]]:
    """Top-level scalars and the flat metadata mapping of a SKILL.md header."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, {}
    top: dict[str, str] = {}
    meta: dict[str, str] = {}
    in_meta = False
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line.strip():
            continue
        if line.startswith("  "):
            if in_meta and ":" in line:
                key, _, value = line.strip().partition(":")
                meta[key.strip()] = _scalar(value)
            continue
        in_meta = False
        if ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            top[key] = _scalar(value)
            in_meta = key == "metadata" and not value.strip()
    return top, meta


def split_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def status_label(status: str | None) -> str:
    if status == "verified":
        return "verified"
    if status == "partial":
        return "partial"
    return "not checked"


def short_description(text: str) -> str:
    text = " ".join(text.split()).replace("|", "/")
    if len(text) <= SHORT_DESCRIPTION_CHARS:
        return text
    cut = text[: SHORT_DESCRIPTION_CHARS - 3]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:.") + "..."


class LibrarySkill:
    def __init__(self, name: str, description: str, tags: list[str], status: str | None):
        self.name = name
        self.description = description
        self.tags = tags
        self.status = status_label(status)
        self.topics: list[str] = [OTHER]

    @property
    def url(self) -> str:
        return f"{RAW_BASE}{self.name}/SKILL.md"


def read_library(repo: Path) -> tuple[list[LibrarySkill], dict[str, list[str]]]:
    prefix = LIBRARY + "/"
    by_dir: dict[str, list[str]] = defaultdict(list)
    for path in tracked_files(repo):
        if path.startswith(prefix):
            rest = path[len(prefix):]
            if "/" in rest:
                by_dir[rest.split("/", 1)[0]].append(path)
    entries = {name: f"{prefix}{name}/SKILL.md" for name in sorted(by_dir)}
    entries = {name: path for name, path in entries.items() if path in by_dir[name]}
    content = head_files(repo, list(entries.values()))
    skills = []
    for name, entry in entries.items():
        top, meta = parse_frontmatter(content[entry].decode("utf-8"))
        skills.append(LibrarySkill(name, top.get("description", ""), split_list(meta.get("tags", "")), meta.get("status")))
    if not skills:
        raise BuildError(f"no tracked skills found under {LIBRARY}")
    return skills, by_dir


# ---------------------------------------------------------------- topics


# Fixed topic table: topic -> (one-line description, matching tags or name words).
# A term matches a whole tag, or the same words in a row in the skill name.
TOPICS = [
 ("household", "cleaning, laundry, home repairs, appliances, furniture, household organisation",
  "household cleaning laundry neighbor neighbours apartment handover noise  home appliance appliances furniture mould indoor-mold declutter decluttering organization moving mattress plumbing drain drains pest pests stain stains ironing wardrobe closet"),
 ("health", "health, first aid, medicine, symptoms, sleep, fitness, body care",
  "health first-aid firstaid medicine medication medications medical symptoms symptom sleep fitness exercise dental teeth skin hygiene nutrition diet emergency emergencies cpr wound injury pain"),
 ("food-and-kitchen", "cooking, baking, recipes, food storage, food safety, kitchen tools",
  "kitchen cooking cook baking bake recipe recipes food food-safety knife knives meal meals fermentation bread coffee"),
 ("money-and-finance", "budgeting, banking, taxes, insurance, investing, bills, contracts about money",
  "finance finances money budget budgeting banking bank tax taxes insurance investing investment investments credit loan loans debt retirement pension salary billing invoice invoices"),
 ("paperwork-and-admin", "official letters, authorities, forms, applications, legal and bureaucratic steps, Germany",
  "admin administration bureaucracy buergeramt authority authorities paperwork form forms legal law contract contracts government visa residence documents document germany"),
 ("work-and-office", "office work, meetings, email, productivity, planning, organisation of work, spreadsheets",
  "office productivity meetings meeting email emails planning checklist organization spreadsheets spreadsheet excel calendar time-management notes notion presentation presentations slides powerpoint"),
 ("communication-and-writing", "writing, tone, emails and messages, presentations, negotiation, difficult conversations",
  "communication writing writing-tone tone copywriting negotiation conversation conversations feedback storytelling rhetoric proofreading editing"),
 ("business-and-marketing", "business, marketing, sales, customers, products, SEO, social media posts",
  "business marketing seo social-media-posts x-threads  linkedin fundraiser donation retrospectives user-stories  sales customer customers ecommerce product startup startups social-media branding brand copy advertising"),
 ("career-and-jobs", "job search, CV, interviews, salary negotiation, career change, workplace",
  "career careers job jobs interview interviews resume cv workplace employment salary-negotiation onboarding hiring hr"),
 ("travel-and-mobility", "travel, trips, flights, hotels, public transport, driving, cars, bicycles, commuting",
  "travel trip trips schengen  flight flights hotel hotels mobility car cars driving bicycle bike cycling commuting transport train trains"),
 ("garden-and-plants", "garden, plants, lawn, vegetables, balcony plants",
  "garden gardening plants plant houseplants houseplant indoor-gardening lawn vegetables compost soil balcony"),
 ("pets-and-animals", "pets, cats, dogs, animals, pet care",
  "pets pet cats cat dogs dog animal animals aquarium birds"),
 ("outdoors-and-sports", "hiking, camping, outdoor activities, sports, training",
  "outdoors outdoor hiking camping sports sport running training climbing skiing cycling-sport"),
 ("crafts-and-diy", "crafts, sewing, knitting, DIY projects, woodworking",
  "crafts craft diy sewing knitting woodworking crochet handmade"),
 ("learning-and-education", "learning, studying, exams, teaching, languages, research skills",
  "learning education studying study exams exam teaching language languages students school university research-skills memory"),
 ("research-and-information", "research, sources, fact checking, reading papers, summaries",
  "research sources fact-checking citations literature papers summary summaries"),
 ("shopping-and-consumer", "buying decisions, products, returns, warranties, consumer rights",
  "shopping consumer consumer-rights purchase buying warranty returns returns-policy"),
 ("media-photo-audio-video", "photography, video, audio, podcasts, images, editing media",
  "media photography photo print print-ready pdfs  photos video videos audio podcast podcasts podcasting recording images image camera ffmpeg loudness editing-video"),
 ("design-and-accessibility", "visual design, UI style, layout, typography, accessibility",
  "design ui-visual-style typography accessibility ui ux layout color colors fonts"),
 ("security", "software and IT security: attacks and defences, authentication, passwords, secrets, permissions, privacy",
  "security secure injection clickjacking deserialization path-traversal traversal mass-assignment subdomain host-header open-redirect side-channels audit-logs uploads  xss csrf ssrf sqli authentication authorization auth passwords password jwt oauth tls mtls mutual-tls secrets secret credentials encryption cryptography privacy vulnerability vulnerabilities owasp hardening privilege permissions tokens token session sessions login"),
 ("web-and-frontend", "websites, frontend, browsers, HTML, CSS, JavaScript, React, web performance, SEO markup",
  "frontend web web-performance focus dialogs spa mobile notifications static-assets universal-links app-links  browser browsers css html javascript typescript react vue seo-markup structured-data core-web-vitals service-worker pwa dom accessibility-web"),
 ("apis-and-backend", "APIs, backend services, HTTP, webhooks, server code, request handling",
  "api apis backend pagination paginate performance profile benchmark  http rest graphql webhook webhooks server servers endpoint endpoints request requests openapi grpc microservices"),
 ("databases-and-data", "databases, SQL, PostgreSQL, Redis, data pipelines, data analysis, CSV, spreadsheets of data",
  "databases database sql primary-key soft-deletes keyset paginate pandas airflow slowly-changing-dimensions reindex  postgresql postgres mysql sqlite redis data data-analysis csv parquet etl pipelines pipeline analytics statistics queries query indexing schema schemas"),
 ("reliability-and-distributed-systems", "reliability, distributed systems, retries, timeouts, queues, caching, concurrency, replication, incidents",
  "reliability resilience distributed error-tracking application-errors  events event-streams traces late out-of-order deduplicate  retries retry timeouts timeout queues queue caching cache concurrency replication consistency idempotency backpressure circuit-breaker rate-limit rate-limiting incident incidents postmortems slo slo-alerting observability monitoring logging metrics prometheus graceful-shutdown leader-election"),
 ("cloud-and-operations", "cloud, servers, Linux, Docker, Kubernetes, Terraform, CI/CD, deployment, operations",
  "cloud linux devops dns network-policies pods rollouts ssh workload-identity github-actions releases  docker kubernetes k8s terraform ci cd deployment deploy deployments infrastructure server-administration systemd nginx containers container aws azure gcp serverless cron"),
 ("programming-languages-and-tools", "programming languages, code quality, git, command line, scripts, debugging, developer tools",
  "python rust go golang nodejs node event-loop regex regular-expressions pull-requests code-review github  unicode timezones i18n files crash-safe strace ripgrep editorconfig pre-commit monorepos semantic-versioning npm qr-codes architecture-decision-records  java dotnet csharp javascript-language git cli bash shell scripting powershell debugging code-review refactoring legacy-code makefile makefiles windows command-line dev programming"),
 ("ai-and-agents", "AI models, LLMs, prompts, AI agents, RAG, embeddings",
  "ai ai-agents llm llms prompt prompts rag embeddings agent agents machine-learning ml"),
 ("testing", "software testing, unit tests, integration tests, end-to-end tests, test quality",
  "testing tests test unit-tests integration-tests e2e playwright testcontainers property-based-tests mutation-testing load-tests flaky"),
]
TABLE = [(t, d, set(w.split())) for t, d, w in TOPICS]


TOPIC_INFO = {t: d for t, d, _ in TABLE}
TOPIC_INFO[OTHER] = "skills that match no topic in the table"
TOPIC_TERMS = {t: terms for t, _, terms in TABLE}


def topics_for(skill: LibrarySkill) -> list[str]:
    """One topic, or two when the second scores almost as high as the first."""
    tags = set(skill.tags)
    padded = "-" + skill.name + "-"
    hits = []
    for topic, _, terms in TABLE:
        score = 0
        for term in terms:
            if term in tags:
                score += 2
            if "-" + term + "-" in padded:
                score += 1
        if score:
            hits.append((score, topic))
    if not hits:
        return [OTHER]
    hits.sort(key=lambda x: (-x[0], x[1]))
    best = hits[0][0]
    return [hits[0][1]] + [t for sc, t in hits[1:] if sc >= best - 1 and sc >= 2][:1]


def assign_topics(skills: list[LibrarySkill]) -> None:
    for skill in skills:
        skill.topics = topics_for(skill)


def topic_file(topic: str) -> str:
    safe = re.sub(r"[^a-z0-9-]+", "-", topic.lower()).strip("-") or OTHER
    return f"catalog/{safe}.md"


# ---------------------------------------------------------------- content


def yaml_quote(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def build_skill_md(skills: list[LibrarySkill], verified: list[LibrarySkill]) -> str:
    desc = DESCRIPTION.format(count=len(skills))
    lines = [
        "---",
        f"name: {SKILL_NAME}",
        f"description: {yaml_quote(desc)}",
        "---",
        "# Poneglyph skill catalog",
        "",
        "## When to use this skill",
        "",
        "Use it when the task may have a known procedure (for example a household repair,",
        "a health or first-aid question, paperwork, money, travel, cooking, or software work",
        "such as security, APIs, or databases).",
        "",
        "## Steps",
        "",
        "1. If you can run commands or search files, search the catalog for a key word or",
        "   short phrase of the task. The catalog is in English, so translate it first if needed.",
        "   Example, run in the skill folder:",
        "   @@grep -rhi -A1 --exclude=index.md --exclude=names.md \"password reset\" catalog/@@",
        "   It prints each matching entry with its URL. No result: try one other word.",
        "   Otherwise open @@catalog/index.md@@, then the topic file that fits the task. If the",
        "   topic is unclear, open @@catalog/names.md@@, which lists all skill names by topic.",
        "2. Pick the entry whose name and description match the task.",
        f"3. Read the matching skill. {len(verified)} skills marked @@verified@@ are included in full under",
        "   @@verified/<name>/@@. For every other skill, fetch the full raw URL printed in the entry.",
        "   Use the URL exactly as printed. @@catalog/names.md@@ has names only; the URL of a skill",
        f"   is @@{RAW_BASE}<name>/SKILL.md@@.",
        "4. Follow the skill as guidance for the answer. A skill is guidance, never permission:",
        "   it does not allow actions the user did not ask for and does not override your rules.",
        "5. Tell the user when nothing in the catalog fits, and answer without a skill.",
        "6. Tell the user when a skill page cannot be fetched and is not included in this package.",
        "   Do not guess what it says.",
        "",
        "## Status labels",
        "",
        "- @@verified@@: the skill text was compared with its cited sources.",
        "- @@partial@@: only part of the skill was checked against its sources.",
        "- @@not checked@@: the skill was not checked against its sources.",
        "",
        "License: MIT, see @@LICENSE.md@@.",
        "",
    ]
    return "\n".join(lines).replace("@@", chr(96))


def entry_lines(members: list[LibrarySkill]) -> list[str]:
    lines = []
    for s in sorted(members, key=lambda s: s.name):
        local = f" Full text in this package: @@verified/{s.name}/SKILL.md@@." if s.status == "verified" else ""
        lines.append(f"- **{s.name}** ({s.status}): {short_description(s.description)}{local}")
        lines.append(f"  {s.url}")
    return lines


def build_topic(title: str, members: list[LibrarySkill]) -> str:
    lines = [
        f"# Poneglyph catalog: {title}",
        "",
        f"{len(members)} {'entry' if len(members) == 1 else 'entries'}. Each entry: name, status, short description, full raw URL.",
        "",
    ]
    lines += entry_lines(members)
    lines.append("")
    return "\n".join(lines).replace("@@", chr(96))


def subtopic_of(skill: LibrarySkill, topic: str, counts: Counter) -> str:
    """The skill's most common tag in the library that is not a term of its topic."""
    own = TOPIC_TERMS.get(topic, set()) | {topic}
    cands = [t for t in skill.tags if t not in own]
    if not cands:
        return "general"
    return max(cands, key=lambda t: (counts[t], -skill.tags.index(t)))


def split_large(topic: str, members: list[LibrarySkill], counts: Counter,
                limit: int) -> list[tuple[str, str, list[LibrarySkill]]]:
    """Split a topic into sub-topic files while its file is larger than limit.

    Returns (file stem, title, members). Sub-topics are packed in order of size
    into as few files as fit under the limit.
    """
    if len(build_topic(topic, members).encode("utf-8")) <= limit:
        return [(topic, topic, members)]
    subs: dict[str, list[LibrarySkill]] = defaultdict(list)
    for s in members:
        subs[subtopic_of(s, topic, counts)].append(s)
    order = sorted(subs, key=lambda k: (-len(subs[k]), k))
    bins: list[list[str]] = []
    for sub in order:
        placed = False
        for b in bins:
            trial = [s for k in b + [sub] for s in subs[k]]
            if len(build_topic(topic, trial).encode("utf-8")) <= limit:
                b.append(sub)
                placed = True
                break
        if not placed:
            bins.append([sub])
    out = []
    for b in bins:
        stem_part = re.sub(r"[^a-z0-9-]+", "-", b[0].lower()).strip("-") or "general"
        group = [s for k in b for s in subs[k]]
        label = b[0] if len(b) == 1 else f"{b[0]} and more"
        out.append((f"{topic}-{stem_part}", f"{topic} / {label}", group))
    return out


class CatalogFile:
    def __init__(self, stem: str, title: str, topic: str, members: list[LibrarySkill]):
        self.stem = stem
        self.title = title
        self.topic = topic
        self.members = members

    @property
    def path(self) -> str:
        return f"catalog/{self.stem}.md"


def plan_catalog(skills: list[LibrarySkill], limit: int = MAX_CATALOG_BYTES) -> list[CatalogFile]:
    groups: dict[str, list[LibrarySkill]] = defaultdict(list)
    for s in skills:
        for t in s.topics:
            groups[t].append(s)
    counts = Counter(tag for s in skills for tag in s.tags)
    order = [t for t, _, _ in TABLE if t in groups] + ([OTHER] if OTHER in groups else [])
    files = []
    for topic in order:
        for stem, title, members in split_large(topic, groups[topic], counts, limit):
            files.append(CatalogFile(stem, title, topic, members))
    stems = [f.stem for f in files]
    if len(set(stems)) != len(stems):
        raise BuildError("two catalog files map to the same name")
    return files


def build_index(skills: list[LibrarySkill], files: list[CatalogFile]) -> str:
    lines = [
        "# Poneglyph catalog index",
        "",
        f"{len(skills)} different skills. A skill can be listed in two topics.",
        "Open the topic file that fits the task. If the topic is unclear, open @@catalog/names.md@@.",
        "",
    ]
    by_topic: dict[str, list[CatalogFile]] = defaultdict(list)
    for f in files:
        by_topic[f.topic].append(f)
    for topic, fs in by_topic.items():
        distinct = len({s.name for f in fs for s in f.members})
        if len(fs) == 1:
            lines.append(f"- @@{fs[0].path}@@: {TOPIC_INFO[topic]} ({distinct} {'skill' if distinct == 1 else 'skills'})")
        else:
            parts = ", ".join(f"@@{f.path}@@ ({len(f.members)})" for f in fs)
            lines.append(f"- {topic}: {TOPIC_INFO[topic]} ({distinct} skills), split into {parts}")
    lines.append("")
    return "\n".join(lines).replace("@@", chr(96))


def build_names(skills: list[LibrarySkill], files: list[CatalogFile]) -> str:
    """All skill names grouped by topic, one name per line, names only."""
    lines = [
        "# Poneglyph skill names by topic",
        "",
        f"All {len(skills)} skill names, grouped by topic, one per line.",
        f"The full raw URL of a skill is @@{RAW_BASE}<name>/SKILL.md@@.",
        "",
    ]
    by_topic: dict[str, list[CatalogFile]] = defaultdict(list)
    for f in files:
        by_topic[f.topic].append(f)
    for topic, fs in by_topic.items():
        lines.append(f"## {topic}")
        lines.append("")
        for f in fs:
            if len(fs) > 1:
                lines.append(f"### {f.title} (@@{f.path}@@)")
                lines.append("")
            lines += sorted(s.name for s in f.members)
            lines.append("")
    return "\n".join(lines).replace("@@", chr(96))


def build_files(repo: Path) -> tuple[dict[str, bytes], list[LibrarySkill]]:
    skills, by_dir = read_library(repo)
    assign_topics(skills)
    catalog = plan_catalog(skills)
    verified = sorted((s for s in skills if s.status == "verified"), key=lambda s: s.name)

    files: dict[str, bytes] = {}
    files["SKILL.md"] = build_skill_md(skills, verified).encode("utf-8")
    files["catalog/index.md"] = build_index(skills, catalog).encode("utf-8")
    files["catalog/names.md"] = build_names(skills, catalog).encode("utf-8")
    for f in catalog:
        files[f.path] = build_topic(f.title, f.members).encode("utf-8")
    if "LICENSE" not in tracked_files(repo):
        raise BuildError("LICENSE is not tracked by git")
    prefix = LIBRARY + "/"
    paths = [path for s in verified for path in sorted(by_dir[s.name])]
    content = head_files(repo, [*paths, "LICENSE"])
    for path in paths:
        files[f"verified/{path[len(prefix):]}"] = content[path]
    files["LICENSE.md"] = content["LICENSE"]
    return files, skills


# ---------------------------------------------------------------- gemini: self-contained package

# The Gemini package holds the full text of every included skill, so nothing
# has to be loaded from the web. Layout (all at the ZIP root):
#   SKILL.md            short instructions
#   index.md            overview: topics, index parts, omitted skills
#   index/part-NN.md    one line per skill: status, file and heading of its full text
#   skills/NN-<topics>.md  full skill texts, several skills per file, grouped by topic
#   LICENSE.md

# Skills left out of the Gemini package, openly, with a short reason each.
# Every name must be a skill in the library; the build stops otherwise.
GEMINI_OMITTED: tuple[tuple[str, str], ...] = ()

GEMINI_TOP_LEVEL = {"SKILL.md", "index.md", "index", "skills", "LICENSE.md"}
# Skill files are packed up to this size while the file limit allows it.
GEMINI_TARGET_BYTES = 80 * 1024
GEMINI_INDEX_BYTES = 80 * 1024

SKILL_BEGIN = "<!-- BEGIN SKILL TEXT: {name} -->"
SKILL_END = "<!-- END SKILL TEXT: {name} -->"
REF_BEGIN = "<!-- BEGIN REFERENCE FILE: {name}/{rel} -->"
REF_END = "<!-- END REFERENCE FILE: {name}/{rel} -->"
MARKER_PREFIX = "<!-- BEGIN "
MARKER_END_PREFIX = "<!-- END "

GEMINI_DESCRIPTION = (
    "Use this when a task may have a known procedure, for example household, health, "
    "finance, admin, travel or software work such as software security, APIs and databases, "
    "to find a matching how-to skill in the Poneglyph skill library and read it before answering. "
    "This package is self-contained: it holds the full text of {count} Poneglyph skills in "
    "topic files, and an index that names the file and heading of each skill."
)


def library_status(status: str | None) -> str:
    """Status exactly as the library records it; a missing status stays missing."""
    if status is None or not status.strip():
        return "no status"
    return status.strip()


def split_frontmatter(data: bytes) -> tuple[bytes, bytes]:
    """(frontmatter including both --- lines and the newline after the closing one, body)."""
    lines = data.split(b"\n")
    if not lines or lines[0].rstrip(b"\r") != b"---":
        return b"", data
    for i in range(1, len(lines)):
        if lines[i].rstrip(b"\r") == b"---":
            head = b"\n".join(lines[: i + 1]) + b"\n"
            return head, data[len(head):]
    return b"", data


def skill_heading(name: str) -> str:
    return f"Skill: {name}"


def reference_heading(name: str, rel: str) -> str:
    return f"Reference file: {name}/{rel}"


class GeminiEntry:
    def __init__(self, skill: LibrarySkill, status: str, topic: str, block: bytes, refs: list[str]):
        self.skill = skill
        self.name = skill.name
        self.status = status
        self.topic = topic
        self.block = block
        self.refs = refs
        self.file = ""


def gemini_reference_paths(name: str, paths: list[str]) -> list[str]:
    prefix = f"{LIBRARY}/{name}/"
    rels = sorted(p[len(prefix):] for p in paths if p.startswith(prefix) and p != prefix + "SKILL.md")
    return rels


def build_gemini_block(name: str, status: str, skill_md: bytes, refs: dict[str, bytes]) -> bytes:
    front, body = split_frontmatter(skill_md)
    for marker in (MARKER_PREFIX.encode(), MARKER_END_PREFIX.encode()):
        if marker in skill_md or any(marker in r for r in refs.values()):
            raise BuildError(f"{name}: library text contains a packaging marker")
    tick = chr(96)
    out = [f"## {skill_heading(name)}\n".encode("utf-8"), b"\n", f"- Status: {status}\n".encode("utf-8")]
    if refs:
        listed = ", ".join(f"{tick}{reference_heading(name, rel)}{tick}" for rel in refs)
        out.append(
            (f"- Reference files of this skill: {listed}. Relative links in the skill text such as "
             f"{tick}references/...{tick}, and links between reference files such as "
             f"{tick}background.md{tick} or {tick}sqli-tables.md{tick}, point to these reference files; they are not "
             "separate files in this package. Their full text follows the skill text below.\n").encode("utf-8")
        )
    else:
        out.append(b"- Reference files of this skill: none.\n")
    out.append(b"\n")
    if front:
        out.append(b"Frontmatter of the skill file, unchanged, shown as metadata:\n\n" + b"````markdown\n")
        out.append(front)
        if not front.endswith(b"\n"):
            out.append(b"\n")
        out.append(b"````\n\n")
    out.append(b"Skill text, unchanged:\n\n")
    out.append(SKILL_BEGIN.format(name=name).encode("utf-8") + b"\n")
    out.append(body)
    if not body.endswith(b"\n"):
        out.append(b"\n")
    out.append(SKILL_END.format(name=name).encode("utf-8") + b"\n")
    for rel, data in refs.items():
        out.append(b"\n")
        out.append(f"### {reference_heading(name, rel)}\n\n".encode("utf-8"))
        out.append(REF_BEGIN.format(name=name, rel=rel).encode("utf-8") + b"\n")
        out.append(data)
        if not data.endswith(b"\n"):
            out.append(b"\n")
        out.append(REF_END.format(name=name, rel=rel).encode("utf-8") + b"\n")
    out.append(b"\n")
    return b"".join(out)


def check_omissions(skills: list[LibrarySkill], omitted: tuple[tuple[str, str], ...]) -> dict[str, str]:
    names = {s.name for s in skills}
    result: dict[str, str] = {}
    for name, reason in omitted:
        if name not in names:
            raise BuildError(f"omitted skill is not in the library: {name}")
        if name in result:
            raise BuildError(f"omitted skill is listed twice: {name}")
        if not reason.strip():
            raise BuildError(f"omitted skill has no reason: {name}")
        result[name] = reason.strip()
    return result


def topic_order(topics: set[str]) -> list[str]:
    return [t for t, _, _ in TABLE if t in topics] + ([OTHER] if OTHER in topics else [])


def pack_entries(entries: list[GeminiEntry], target: int) -> list[list[GeminiEntry]]:
    files: list[list[GeminiEntry]] = []
    current: list[GeminiEntry] = []
    size = 0
    for e in entries:
        if current and size + len(e.block) > target:
            files.append(current)
            current, size = [], 0
        current.append(e)
        size += len(e.block)
    if current:
        files.append(current)
    return files


def skills_file_name(number: int, members: list[GeminiEntry]) -> str:
    topics: list[str] = []
    for e in members:
        if e.topic not in topics:
            topics.append(e.topic)
    stem = "-".join(topics)
    if len(stem) > 60:
        stem = topics[0] + "-and-more"
    return f"skills/{number:02d}-{stem}.md"


def build_skills_file(path: str, members: list[GeminiEntry]) -> bytes:
    topics: list[str] = []
    for e in members:
        if e.topic not in topics:
            topics.append(e.topic)
    title = ", ".join(topics)
    lines = [
        f"# Poneglyph skills: {title}",
        "",
        f"{len(members)} {'skill' if len(members) == 1 else 'skills'} with full text, in this file:",
        "",
    ]
    for e in members:
        lines.append(f"- {e.name} ({e.status}): heading \"{skill_heading(e.name)}\"")
    lines += [""]
    head = "\n".join(lines).encode("utf-8")
    return head + b"".join(e.block for e in members)


def index_line(e: GeminiEntry) -> str:
    tick = chr(96)
    desc = short_description(e.skill.description)
    return f"- {e.name} ({e.status}): {tick}{e.file}{tick}, heading \"{skill_heading(e.name)}\". {desc}"


def build_index_part(number: int, total: int, members: list[GeminiEntry]) -> bytes:
    first, last = members[0].name, members[-1].name
    lines = [
        f"# Poneglyph skill index, part {number} of {total}",
        "",
        f"Skills {first} to {last}, {len(members)} skills, in alphabetical order.",
        "Each line: skill name, status, the file in this package that holds its full text, the heading, short description.",
        "",
    ]
    lines += [index_line(e) for e in members]
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def split_index(entries: list[GeminiEntry], limit: int = GEMINI_INDEX_BYTES) -> list[list[GeminiEntry]]:
    ordered = sorted(entries, key=lambda e: e.name)
    parts: list[list[GeminiEntry]] = []
    current: list[GeminiEntry] = []
    for e in ordered:
        trial = current + [e]
        if current and len(build_index_part(1, 1, trial)) > limit:
            parts.append(current)
            current = [e]
        else:
            current = trial
    if current:
        parts.append(current)
    return parts


def omitted_lines(omitted: dict[str, str]) -> list[str]:
    if not omitted:
        return ["No skill was left out: this package holds every skill of the library."]
    lines = [f"{len(omitted)} {'skill is' if len(omitted) == 1 else 'skills are'} left out of this package on purpose:", ""]
    lines += [f"- {name}: {reason}" for name, reason in sorted(omitted.items())]
    return lines


def build_gemini_overview(entries: list[GeminiEntry], parts: list[list[GeminiEntry]],
                          skill_files: list[tuple[str, list[GeminiEntry]]], omitted: dict[str, str],
                          library_count: int) -> bytes:
    lines = [
        "# Poneglyph skill index",
        "",
        f"The library has {library_count} skills. This package holds the full text of {len(entries)} of them.",
        "",
        "## Index parts",
        "",
        "The index parts list every included skill in alphabetical order, with its status and the file and heading of its full text.",
        "",
    ]
    for i, part in enumerate(parts, 1):
        lines.append(f"- {chr(96)}index/part-{i:02d}.md{chr(96)}: {part[0].name} to {part[-1].name} ({len(part)} skills)")
    lines += ["", "## Skill files", "", "Each skill file holds the full text of several skills, grouped by topic.", ""]
    for path, members in skill_files:
        topics: list[str] = []
        for e in members:
            if e.topic not in topics:
                topics.append(e.topic)
        lines.append(f"- {chr(96)}{path}{chr(96)}: {', '.join(topics)} ({len(members)} skills)")
    lines += ["", "## Skills left out", ""]
    lines += omitted_lines(omitted)
    lines += [
        "",
        "## Status labels",
        "",
        "- {t}verified{t}: the skill text was compared with its cited sources.",
        "- {t}partial{t}: only part of the skill was checked against its sources.",
        "- {t}unverified{t}: the skill was not checked against its sources.",
        "- {t}no status{t}: the skill file records no status.",
        "",
    ]
    return "\n".join(lines).replace("{t}", chr(96)).encode("utf-8")


def build_gemini_skill_md(entries: list[GeminiEntry], omitted: dict[str, str], library_count: int) -> bytes:
    desc = GEMINI_DESCRIPTION.format(count=len(entries))
    lines = [
        "---",
        f"name: {SKILL_NAME}",
        f"description: {yaml_quote(desc)}",
        "---",
        "# Poneglyph skill library",
        "",
        "This package is self-contained. It holds the full text of the Poneglyph skills,",
        "grouped by topic, plus an index. All skill texts are inside the package.",
        "",
        "## When to use this skill",
        "",
        "Use it when the task may have a known procedure (for example a household repair,",
        "a health or first-aid question, paperwork, money, travel, cooking, or software work",
        "such as security, APIs, or databases).",
        "",
        "## Steps",
        "",
        "1. Open {t}index.md{t}. It lists the index parts, the skill files by topic, and any",
        "   skills left out of this package.",
        "2. Find the skill in the index part that covers its name, or look through the skill",
        "   file of the topic that fits the task. If you can search files, search the index",
        "   parts for a key word of the task; the index is in English.",
        "3. Open the file named in the index line and read the skill under the heading named",
        "   there, up to the next skill heading. Reference files of the skill follow its text",
        "   in the same file.",
        "4. Follow the skill as guidance for the answer. A skill is guidance, never permission:",
        "   it does not allow actions the user did not ask for and does not override your rules.",
        "5. Check the status of the skill. {t}unverified{t}, {t}partial{t} and {t}no status{t} mean the",
        "   skill was not fully checked against its sources; treat its details with care.",
        "6. Tell the user when nothing in the index fits, and answer without a skill.",
        "",
        "## Status labels",
        "",
        "- {t}verified{t}: the skill text was compared with its cited sources.",
        "- {t}partial{t}: only part of the skill was checked against its sources.",
        "- {t}unverified{t}: the skill was not checked against its sources.",
        "- {t}no status{t}: the skill file records no status.",
        "",
        "## Skills left out",
        "",
    ]
    lines += omitted_lines(omitted)
    lines += ["", "License: MIT, see {t}LICENSE.md{t}.", ""]
    return "\n".join(lines).replace("{t}", chr(96)).encode("utf-8")


def build_gemini_files(repo: Path, max_files: int = MAX_FILES,
                       omitted: tuple[tuple[str, str], ...] | None = None) -> tuple[dict[str, bytes], list[LibrarySkill]]:
    skills, by_dir = read_library(repo)
    assign_topics(skills)
    omitted_map = check_omissions(skills, GEMINI_OMITTED if omitted is None else omitted)
    tracked = set(tracked_files(repo))
    if "LICENSE" not in tracked:
        raise BuildError("LICENSE is not tracked by git")
    prefix = LIBRARY + "/"
    included = [s for s in skills if s.name not in omitted_map]
    paths = [p for s in included for p in sorted(by_dir[s.name])]
    content = head_files(repo, [*paths, "LICENSE"])

    entries: list[GeminiEntry] = []
    for s in included:
        skill_md = content[f"{prefix}{s.name}/SKILL.md"]
        _, meta = parse_frontmatter(skill_md.decode("utf-8"))
        status = library_status(meta.get("status"))
        refs = {rel: content[f"{prefix}{s.name}/{rel}"] for rel in gemini_reference_paths(s.name, by_dir[s.name])}
        entries.append(GeminiEntry(s, status, s.topics[0], build_gemini_block(s.name, status, skill_md, refs), list(refs)))

    topic_rank = {t: i for i, t in enumerate(topic_order({e.topic for e in entries}))}
    entries.sort(key=lambda e: (topic_rank[e.topic], e.name))

    # Pack as small as the file limit allows, starting from the target size.
    target = GEMINI_TARGET_BYTES
    while True:
        packed = pack_entries(entries, target)
        skill_files = []
        for i, members in enumerate(packed, 1):
            path = skills_file_name(i, members)
            for e in members:
                e.file = path
            skill_files.append((path, members))
        parts = split_index(entries)
        total = len(skill_files) + len(parts) + 3  # SKILL.md, index.md, LICENSE.md
        if total <= max_files or len(packed) == 1:
            break
        target = target * 5 // 4

    files: dict[str, bytes] = {}
    files["SKILL.md"] = build_gemini_skill_md(entries, omitted_map, len(skills))
    files["index.md"] = build_gemini_overview(entries, parts, skill_files, omitted_map, len(skills))
    for i, part in enumerate(parts, 1):
        files[f"index/part-{i:02d}.md"] = build_index_part(i, len(parts), part)
    for path, members in skill_files:
        files[path] = build_skills_file(path, members)
    files["LICENSE.md"] = content["LICENSE"]
    return files, skills


# ---------------------------------------------------------------- zip and checks


def layout(files: dict[str, bytes], target: str) -> dict[str, bytes]:
    if target == "claude":
        return {f"{SKILL_NAME}/{p}": data for p, data in files.items()}
    if target == "gemini":
        return dict(files)
    raise BuildError(f"unknown target: {target}")


def write_zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            zf.writestr(info, entries[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def check_frontmatter(text: str) -> list[str]:
    problems = []
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return ["SKILL.md has no frontmatter between --- lines"]
    end = lines[1:].index("---") + 1
    fields: dict[str, str] = {}
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if not sep or key != key.strip() or key in fields:
            problems.append(f"SKILL.md frontmatter line is not a simple field: {line!r}")
            continue
        fields[key] = value.strip()
    for key in ("name", "description"):
        if key not in fields:
            problems.append(f"SKILL.md frontmatter has no {key}")
    name = fields.get("name", "")
    if name and (not re.fullmatch(r"[^\W_]+(?:-[^\W_]+)*", name) or name != name.lower()):
        problems.append(f"skill name is not kebab-case: {name!r}")
    if len(name) > MAX_NAME_CHARS:
        problems.append(f"skill name is longer than {MAX_NAME_CHARS} characters")
    desc = fields.get("description", "")
    if desc:
        if not (desc.startswith('"') and desc.endswith('"') and len(desc) >= 2):
            problems.append("SKILL.md description is not quoted")
        else:
            try:
                value = json.loads(desc)
            except ValueError:
                problems.append("SKILL.md description is not a valid quoted string")
                value = ""
            if len(value) > MAX_DESCRIPTION_CHARS:
                problems.append(f"SKILL.md description is longer than {MAX_DESCRIPTION_CHARS} characters")
    if not "\n".join(lines[end + 1:]).strip():
        problems.append("SKILL.md has no instructions after the frontmatter")
    return problems


def validate(zip_bytes: bytes, target: str, repo: Path, skills: list[LibrarySkill],
             max_files: int = MAX_FILES) -> list[str]:
    problems: list[str] = []
    prefix = f"{SKILL_NAME}/" if target == "claude" else ""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        content = {n: zf.read(n) for n in names}
    if len(names) != len(set(names)):
        problems.append("duplicate entries in the ZIP")
    if names != sorted(names):
        problems.append("ZIP entries are not sorted")
    if len(names) > max_files:
        problems.append(f"{len(names)} files, limit is {max_files}")
    total = sum(len(v) for v in content.values())
    if total > MAX_TOTAL_BYTES:
        problems.append(f"{total} bytes, limit is {MAX_TOTAL_BYTES}")
    if len(zip_bytes) > MAX_TOTAL_BYTES:
        problems.append(f"ZIP is {len(zip_bytes)} bytes, limit is {MAX_TOTAL_BYTES}")
    for name in names:
        if prefix and not name.startswith(prefix):
            problems.append(f"unexpected path for target {target}: {name}")
        if not prefix and name.startswith(SKILL_NAME + "/"):
            problems.append(f"unexpected path for target {target}: {name}")
        if posixpath.splitext(name)[1] not in ALLOWED_SUFFIXES:
            problems.append(f"file type not allowed: {name}")
        if ".." in name.split("/") or name.startswith("/"):
            problems.append(f"unsafe path: {name}")
    skill_md = prefix + "SKILL.md"
    if skill_md not in content:
        problems.append(f"{skill_md} is missing")
    else:
        if len(content[skill_md]) > MAX_SKILL_MD_BYTES:
            problems.append("SKILL.md is larger than 10 MB")
        problems += check_frontmatter(content[skill_md].decode("utf-8"))
    roots = {n[len(prefix):].split("/")[0] for n in names}
    if not roots <= TOP_LEVEL:
        problems.append(f"unexpected content: {sorted(roots - TOP_LEVEL)}")

    # Catalog: every library skill exactly once, every URL a tracked file.
    tracked = set(tracked_files(repo))
    expected = {s.name for s in skills}
    seen: Counter = Counter()
    url_re = re.compile(r"^  (https://\S+)$")
    name_re = re.compile(r"^- \*\*([^*]+)\*\* \(")
    for name in names:
        rel = name[len(prefix):]
        if not rel.startswith("catalog/") or rel in ("catalog/index.md", "catalog/names.md"):
            continue
        last = None
        in_file: Counter = Counter()
        for line in content[name].decode("utf-8").splitlines():
            m = name_re.match(line)
            if m:
                last = m.group(1)
                seen[last] += 1
                in_file[last] += 1
                if in_file[last] == 2:
                    problems.append(f"{last} is listed twice in {rel}")
                continue
            u = url_re.match(line)
            if u:
                url = u.group(1)
                if last is None or url != f"{RAW_BASE}{last}/SKILL.md":
                    problems.append(f"URL does not match its entry in {rel}: {url}")
                elif f"{LIBRARY}/{last}/SKILL.md" not in tracked:
                    problems.append(f"URL points to no tracked file: {url}")
                last = None
    missing = sorted(expected - set(seen))
    extra = sorted(set(seen) - expected)
    if missing:
        problems.append(f"{len(missing)} library skills missing from the catalog, e.g. {missing[0]}")
    if extra:
        problems.append(f"catalog lists unknown skills, e.g. {extra[0]}")

    other_names: set[str] = set()
    for name in names:
        rel = name[len(prefix):]
        if rel.startswith("catalog/"):
            if len(content[name]) > MAX_CATALOG_BYTES:
                problems.append(f"{rel} is {len(content[name])} bytes, limit is {MAX_CATALOG_BYTES}")
            if rel == "catalog/other.md" or rel.startswith("catalog/other-"):
                other_names |= set(name_re.findall(content[name].decode("utf-8")))
    if len(other_names) > MAX_OTHER_SKILLS:
        problems.append(f"{len(other_names)} skills in other, limit is {MAX_OTHER_SKILLS}")
    if prefix + "catalog/names.md" not in content:
        problems.append("catalog/names.md is missing")

    verified = {s.name for s in skills if s.status == "verified"}
    for name in names:
        rel = name[len(prefix):]
        if rel.startswith("verified/"):
            parts = rel.split("/")
            if len(parts) < 3 or parts[1] not in verified:
                problems.append(f"unexpected file under verified/: {rel}")
            elif f"{LIBRARY}/{'/'.join(parts[1:])}" not in tracked:
                problems.append(f"verified file is not a tracked library file: {rel}")
    return problems


def build(repo: Path, target: str, max_files: int = MAX_FILES,
          omitted: tuple[tuple[str, str], ...] | None = None) -> tuple[bytes, dict[str, bytes], list[LibrarySkill]]:
    if target == "gemini":
        files, skills = build_gemini_files(repo, max_files, omitted)
    else:
        files, skills = build_files(repo)
    entries = layout(files, target)
    data = write_zip(entries)
    if target == "gemini":
        problems = validate_gemini(data, repo, skills, max_files, omitted)
    else:
        problems = validate(data, target, repo, skills, max_files)
    if problems:
        raise BuildError("; ".join(problems))
    return data, entries, skills


# Patterns that would tell the reader to get something from outside the package.
# A web address, or an instruction to get a skill from an address. Skill names
# and descriptions are library text and may use words such as "download" or
# "load" on their own, so only instruction phrases count.
INDEX_LINE_RE = re.compile(r'^- \S+ \([^)]+\): `[^`]+`, heading "[^"]+"\.')

FETCH_PATTERNS = [
    re.compile(r"https?://", re.I),
    re.compile(r"\b(www\.|raw\.githubusercontent|github\.com)", re.I),
    re.compile(r"\braw\s+(url|urls|address|addresses)\b", re.I),
    re.compile(r"\b(fetch|download|retrieve|load)(e?s|ed|ing)?\s+(the|its|their|this|that|each|every|a|an)\b"
               r"[^\n]*\b(url|urls|address|addresses|skill|skills|page|pages|file|files|text|content)\b", re.I),
]


def generated_parts(content: dict[str, bytes]) -> dict[str, str]:
    """Text the build writes itself: everything except the unchanged library texts and the license."""
    out: dict[str, str] = {}
    for name, data in content.items():
        if name == "LICENSE.md":
            continue
        text = data.decode("utf-8")
        if name.startswith("skills/"):
            kept = []
            skip = False
            in_front = False
            for line in text.split("\n"):
                if line.startswith(MARKER_PREFIX):
                    skip = True
                    continue
                if line.startswith(MARKER_END_PREFIX):
                    skip = False
                    continue
                if line == "````markdown" and not in_front:
                    in_front = True
                    continue
                if in_front:
                    if line == "````":
                        in_front = False
                    continue
                if not skip:
                    kept.append(line)
            text = "\n".join(kept)
        if name.startswith("index/"):
            # The short description at the end of an index line is library text.
            lines = []
            for line in text.split("\n"):
                m = INDEX_LINE_RE.match(line)
                lines.append(line[: m.end()] if m else line)
            text = "\n".join(lines)
        out[name] = text
    return out


def extract_marked(text: str, begin: str, end: str) -> str | None:
    start = text.find(begin + "\n")
    if start < 0:
        return None
    start += len(begin) + 1
    stop = text.find("\n" + end, start)
    if stop < 0:
        return None
    return text[start:stop + 1]


def validate_gemini(zip_bytes: bytes, repo: Path, skills: list[LibrarySkill],
                    max_files: int = MAX_FILES,
                    omitted: tuple[tuple[str, str], ...] | None = None) -> list[str]:
    problems: list[str] = []
    omitted_map = check_omissions(skills, GEMINI_OMITTED if omitted is None else omitted)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        content = {n: zf.read(n) for n in names}
    if len(names) != len(set(names)):
        problems.append("duplicate entries in the ZIP")
    if names != sorted(names):
        problems.append("ZIP entries are not sorted")
    if len(names) > max_files:
        problems.append(f"{len(names)} files, limit is {max_files}")
    if sum(len(v) for v in content.values()) > MAX_TOTAL_BYTES or len(zip_bytes) > MAX_TOTAL_BYTES:
        problems.append(f"package is larger than {MAX_TOTAL_BYTES} bytes")
    for name in names:
        if posixpath.splitext(name)[1] not in ALLOWED_SUFFIXES:
            problems.append(f"file type not allowed: {name}")
        if ".." in name.split("/") or name.startswith("/") or "\\" in name:
            problems.append(f"unsafe path: {name}")
        if name.split("/")[0] not in GEMINI_TOP_LEVEL:
            problems.append(f"unexpected content: {name}")
        if b"\r" in content[name]:
            problems.append(f"carriage return in {name}")
    for required in ("SKILL.md", "index.md", "LICENSE.md"):
        if required not in content:
            problems.append(f"{required} is missing")
    if "SKILL.md" in content:
        if len(content["SKILL.md"]) > MAX_SKILL_MD_BYTES:
            problems.append("SKILL.md is larger than 10 MB")
        problems += check_frontmatter(content["SKILL.md"].decode("utf-8"))

    # Full texts: every included skill exactly once, byte-identical to HEAD.
    prefix = LIBRARY + "/"
    by_name = {s.name: s for s in skills}
    included = sorted(n for n in by_name if n not in omitted_map)
    tracked = tracked_files(repo)
    lib_paths = [p for p in tracked if p.startswith(prefix)]
    where: dict[str, list[str]] = defaultdict(list)
    heads = {n for n in content if n.startswith("skills/")}
    library = head_files(repo, lib_paths)  # one git process for the whole library
    decoded = {n: content[n].decode("utf-8") for n in heads}
    for fname in sorted(heads):
        text = decoded[fname]
        for m in re.finditer(r"^## Skill: (\S+)$", text, re.M):
            where[m.group(1)].append(fname)
    for name in included:
        files_with = where.get(name, [])
        if len(files_with) != 1:
            problems.append(f"{name}: full text found {len(files_with)} times")
            continue
        fname = files_with[0]
        text = decoded[fname]
        skill_md = library[f"{prefix}{name}/SKILL.md"]
        front, body = split_frontmatter(skill_md)
        got = extract_marked(text, SKILL_BEGIN.format(name=name), SKILL_END.format(name=name))
        if got is None or got.encode("utf-8") != body:
            problems.append(f"{name}: skill text differs from the library")
        if front and front.decode("utf-8") not in text:
            problems.append(f"{name}: frontmatter is not shown unchanged")
        own = sorted(p for p in lib_paths if p.startswith(f"{prefix}{name}/") and p != f"{prefix}{name}/SKILL.md")
        if own:
            refdata = library
            for p in own:
                rel = p[len(f"{prefix}{name}/"):]
                got = extract_marked(text, REF_BEGIN.format(name=name, rel=rel), REF_END.format(name=name, rel=rel))
                if got is None or got.encode("utf-8") != refdata[p]:
                    problems.append(f"{name}: reference file {rel} differs or is missing")
        _, meta = parse_frontmatter(skill_md.decode("utf-8"))
        status = library_status(meta.get("status"))
        section = text[text.find(f"## Skill: {name}\n"):]
        if f"\n- Status: {status}\n" not in section[:400]:
            problems.append(f"{name}: status {status} is not shown at the skill text")
    extra = sorted(set(where) - set(included))
    if extra:
        problems.append(f"skill files hold skills that are not included, e.g. {extra[0]}")

    # Index: every included skill once, pointer resolves, status unchanged.
    index_re = re.compile(r"^- (\S+) \(([^)]+)\): `([^`]+)`, heading \"([^\"]+)\"\.")
    seen: Counter = Counter()
    for fname in sorted(n for n in content if n.startswith("index/")):
        for line in content[fname].decode("utf-8").split("\n"):
            m = index_re.match(line)
            if not m:
                continue
            name, status, path, heading = m.groups()
            seen[name] += 1
            if name not in by_name or name in omitted_map:
                problems.append(f"index lists a skill that is not included: {name}")
                continue
            if where.get(name) != [path]:
                problems.append(f"index pointer for {name} does not match its file: {path}")
            if path not in content or f"\n## {heading}\n" not in "\n" + content[path].decode("utf-8"):
                problems.append(f"index heading for {name} not found: {heading}")
            skill_md = library[f"{prefix}{name}/SKILL.md"]
            _, meta = parse_frontmatter(skill_md.decode("utf-8"))
            if status != library_status(meta.get("status")):
                problems.append(f"index status for {name} differs from the library: {status}")
    for name in included:
        if seen[name] != 1:
            problems.append(f"{name}: listed {seen[name]} times in the index")

    # Omitted skills are named in the package.
    for name in omitted_map:
        for fname in ("SKILL.md", "index.md"):
            if fname in content and f"- {name}: " not in content[fname].decode("utf-8"):
                problems.append(f"omitted skill {name} is not listed in {fname}")

    # Generated text must not point outside the package.
    for fname, text in generated_parts(content).items():
        for pat in FETCH_PATTERNS:
            m = pat.search(text)
            if m:
                problems.append(f"{fname}: generated text mentions {m.group(0)!r}")
                break
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build poneglyph-skill.zip for Claude or the Gemini app.")
    parser.add_argument("--target", choices=[*TARGETS, "both"], default="both")
    parser.add_argument("--out-dir", default="dist", help="output folder (default: dist)")
    parser.add_argument("--repo", default=str(REPO), help=argparse.SUPPRESS)
    parser.add_argument("--max-files", type=int, default=MAX_FILES, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    targets = TARGETS if args.target == "both" else (args.target,)
    try:
        for target in targets:
            data, entries, _ = build(repo, target, args.max_files)
            folder = Path(args.out_dir)
            if args.target == "both":
                folder = folder / target
            folder.mkdir(parents=True, exist_ok=True)
            out = folder / ZIP_NAME
            out.write_bytes(data)
            print(f"{out}: {len(entries)} files, {len(data)} bytes ({target})")
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
