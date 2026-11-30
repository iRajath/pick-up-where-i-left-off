"""Extract reviewable suggestions and resolve a spoken project name."""
import re
import unicodedata


NEXT_CUE = re.compile(
    r"(?:^|[.!?;]\s+|,\s+|\band\s+|\bso\s+)"
    r"(?:tomorrow|next time|next step(?: is)?|next|when i (?:get back|return))"
    r"\b[\s,:-]*(?:i (?:will|should|need to)\s+|i['’]ll\s+|is to\s+|is\s+|to\s+)?",
    re.IGNORECASE,
)
PROJECT_PREFIX = re.compile(
    r"^(?:for|on|about)\s+(?:the\s+)?([^,.!?;:]+)[,;:.]\s+(?=\S)",
    re.IGNORECASE,
)
NAME_REQUEST = re.compile(
    r"^(?:where (?:did i leave off|was i)(?:\s+(?:on|with|in))?|"
    r"what(?:'s| is) next(?:\s+for)?|resume|pick up(?:\s+on)?)\s*",
    re.IGNORECASE,
)


def project_key(name):
    name = unicodedata.normalize("NFKC", name).casefold()
    return " ".join(re.findall(r"[^\W_]+", name))


def suggest_handoff(transcript, selected_project=""):
    body = transcript.strip()
    project = selected_project.strip()
    if match := PROJECT_PREFIX.match(body):
        if len(match[1]) <= 80:
            project = project or match[1].strip()
            body = body[match.end():]

    next_steps = list(NEXT_CUE.finditer(body))
    if not next_steps:
        return {"project": project, "status": body, "next_action": ""}

    marker = next_steps[-1]
    status = body[:marker.start()].rstrip(" ,;:")
    if marker.start() < len(body) and body[marker.start()] in ".!?":
        status += body[marker.start()]
    action = body[marker.end():].strip()
    return {"project": project, "status": status, "next_action": action[:1].upper() + action[1:]}


def resolve_project(transcript, projects):
    spoken = transcript.strip().rstrip(".?!")
    name = NAME_REQUEST.sub("", spoken).strip()
    key = project_key(name)
    keys = {key}
    if key.startswith("the "):
        keys.add(key[4:])
    exact = [project for project in projects if project["key"] in keys]
    if len(exact) == 1:
        return exact[0]
    if not key or exact:
        return None
    spoken_key = f" {project_key(spoken)} "
    mentioned = [project for project in projects if f" {project['key']} " in spoken_key]
    if mentioned:
        return mentioned[0] if len(mentioned) == 1 else None
    partial = [
        project for project in projects
        if any(f" {candidate} " in f" {project['key']} " for candidate in keys)
    ]
    return partial[0] if len(partial) == 1 else None
