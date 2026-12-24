"""Topics of the bundled skills, for browsing: 29 groups such as "security" or "garden-and-plants".

A skill gets its topic from its tags and the words of its name, by a fixed table: one topic, or two when
the second fits almost as well. The table is used by the index (`poneglyph categories --topics`, the web
catalog) and by tools/build_browser_skill.py. It never influences the search order.
"""

from __future__ import annotations

from typing import Iterable

__all__ = ["OTHER", "TABLE", "TOPIC_INFO", "TOPIC_TERMS", "TOPICS", "topics_for"]

OTHER = "other"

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
  "reliability resilience distributed error-tracking application-errors  events event-streams traces late out-of-order deduplicate  retries retry timeouts timeout queues queue caching cache concurrency replication consistency idempotency backpressure circuit-breaker rate-limit rate-limiting incident incidents postmortems slo slo-alerting observability monitoring logging metrics prometheus graceful-shutdown leader-election bulkheads consistent-hashing dead-letter shuffle-sharding saga transactional-outbox"),
 ("cloud-and-operations", "cloud, servers, Linux, Docker, Kubernetes, Terraform, CI/CD, deployment, operations",
  "cloud linux devops dns network-policies pods rollouts ssh workload-identity github-actions releases  docker kubernetes k8s terraform ci cd deployment deploy deployments infrastructure server-administration systemd nginx containers container aws azure gcp serverless cron"),
 ("programming-languages-and-tools", "programming languages, code quality, git, command line, scripts, debugging, developer tools",
  "code-quality feature-flags quality-assurance python rust go golang nodejs node event-loop regex regular-expressions pull-requests code-review github  unicode timezones i18n files crash-safe strace ripgrep editorconfig pre-commit monorepos semantic-versioning npm qr-codes architecture-decision-records  java dotnet csharp javascript-language git cli bash shell scripting powershell debugging code-review refactoring legacy-code makefile makefiles windows command-line dev programming"),
 ("ai-and-agents", "AI models, LLMs, prompts, AI agents, RAG, embeddings",
  "ai ai-agents llm llms prompt prompts rag embeddings agent agents machine-learning ml"),
 ("game-development", "making games: Roblox, Luau, gameplay, game interfaces, multiplayer, player data, monetization",
  "game-development gamedev gameplay roblox luau rojo robux gamepass datastore hud game-interface humanoid microprofiler roblox-ui roblox-monetization roblox-networking roblox-performance roblox-data roblox-gameplay unity unreal godot"),
 ("testing", "software testing, unit tests, integration tests, end-to-end tests, test quality",
  "testing tests test unit-tests integration-tests e2e playwright testcontainers property-based-tests mutation-testing load-tests flaky"),
]

TABLE = [(topic, info, frozenset(terms.split())) for topic, info, terms in TOPICS]
TOPIC_INFO = {topic: info for topic, info, _ in TABLE}
TOPIC_INFO[OTHER] = "skills that match no topic in the table"
TOPIC_TERMS = {topic: terms for topic, _, terms in TABLE}


def topics_for(name: str, tags: Iterable[str]) -> list[str]:
    """One topic, or two when the second scores almost as high as the first; [OTHER] when none fits."""
    tags = set(tags)
    # "design-..." is what the skill does ("design a queue"), not the topic design
    padded = "-" + name.removeprefix("design-") + "-"
    hits = []
    for topic, _, terms in TABLE:
        score = 2 * len(tags & terms) + sum("-" + term + "-" in padded for term in terms)
        if score:
            hits.append((score, topic))
    if not hits:
        return [OTHER]
    hits.sort(key=lambda hit: (-hit[0], hit[1]))
    best = hits[0][0]
    return [hits[0][1]] + [topic for score, topic in hits[1:] if score >= best - 1 and score >= 2][:1]
