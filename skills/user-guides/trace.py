"""List local sessions or print a short, line-linked view of one JSONL file."""

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

SOURCES = {
    "claude": (".claude/projects", "*/*.jsonl"),
    "codex": (".codex/sessions", "*/*/*/rollout-*.jsonl"),
}
SENSITIVE = re.compile(
    r"-----BEGIN [^-\n]*PRIVATE KEY-----[\s\S]*?(?:-----END [^-\n]*PRIVATE KEY-----|\Z)|\bBearer\s+\S+|"
    r"\b(?:sk-|gh[pousr]_|github_pat_|xox[baprs]-|AKIA)[\w-]{8,}|"
    r"\beyJ[\w-]+\.[\w-]+\.[\w-]+|\b[\w.+-]{1,128}@[\w.-]+",
    re.IGNORECASE,
)
ASSIGNMENT = re.compile(
    r"""\b[\w-]{0,64}(?:secret[_-]?access[_-]?key|access[_-]?key|secret|token|password|passwd|api[_-]?key|authorization|cookie)["']?(?:[ \t]*[:=][ \t]*|[ \t]+)""",
    re.IGNORECASE,
)


def shell_word_end(text, start, quote=None):
    pos = start
    while pos < len(text):
        char = text[pos]
        if char == "\\" and quote != "'":
            pos = min(pos + 2, len(text))
            continue
        if quote:
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif pos >= start and (char.isspace() or char in ";&|<>()"):
            break
        pos += 1
    return pos


def redact_words(text, pattern, attached=False):
    quotes = []
    quote = None
    escaped = False
    for pos, char in enumerate(text):
        quotes.append(quote)
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "\"'" and not (char == "'" and pos > 0
                                     and text[pos - 1].isalnum()
                                     and not re.search(r"(?i)(?<![\w-])-u$", text[:pos])):
            quote = char
    quotes.append(quote)
    pieces = []
    cursor = 0
    for match in pattern.finditer(text):
        if match.start() < cursor:
            continue
        start = match.end()
        if attached is None and re.fullmatch(r"(?i)(?:set-)?cookie[ \t]*:[ \t]*", match.group()):
            continue
        end = shell_word_end(text, start, quotes[start])
        if text[start:start + 1] in ("'", '"') and quotes[start] != text[start]:
            end = max(end, shell_word_end(text, start))
        if attached is None and match.start() > 0 and text[match.start() - 1] == '"' and re.search(r'"\s*:\s*$', match.group()):
            try:
                _, length = json.JSONDecoder().raw_decode(text[start:])
                end = start + length
            except ValueError:
                pass
        if end == start:
            continue
        if attached is None and text[start:end].lower() in ("basic", "bearer"):
            next_start = end
            while next_start < len(text) and text[next_start] in " \t":
                next_start += 1
            if next_start > end:
                end = shell_word_end(text, next_start)
        word = text[start:end]
        if attached and ":" not in word:
            continue
        pieces.extend((text[cursor:match.start()], match.group() if attached is not None else "", "[redacted]"))
        cursor = end
    pieces.append(text[cursor:])
    return "".join(pieces)


def obj(value):
    return value if isinstance(value, dict) else {}


def excerpt(value, limit=None):
    if isinstance(value, list):
        value = " ".join(b.get("text", "") for b in value
                         if isinstance(b, dict) and b.get("type") in {"text", "input_text", "output_text"}
                         and isinstance(b.get("text"), str))
    if not isinstance(value, str) or not value:
        return "[no text]"
    def clean_url(match):
        url = match.group()
        url = re.sub(r"(?<=//)[^/@\s]+@", "[redacted]@", url)
        return re.sub(
            r"(?i)([?&](?:[^=&\s]*?(?:secret|token|password|passwd|api[_-]?key|signature|credential|auth|key[_-]?id)|sig|key|code)\s*=)[^&#\s]*",
            r"\1[redacted]", url,
        )
    value = re.sub(r"(?:https?|ssh)://[^\s<>\"']+", clean_url, value, flags=re.I)
    value = re.sub(
        r'''(?i)(["'])((?:set-)?cookie[ \t]*:)(?:\\[^\r\n]|(?!\1)[^\\\r\n])*(?:\1|\\?(?=\r?\n|$))|\b((?:set-)?cookie[ \t]*:)[^\r\n]*''',
        lambda match: (f"{match[1]}{match[2]} [redacted]{match[1]}"
                       if match[1] else f"{match[3]} [redacted]"), value,
    )
    value = redact_words(value, re.compile(r"(?i)(?<![\w-])(?:-u|--user)(?:[ \t]+|=)"))
    value = redact_words(value, re.compile(r"(?i)(?<![\w-])-u(?=[^\s=])"), attached=True)
    value = redact_words(value, ASSIGNMENT, attached=None)
    text = SENSITIVE.sub("[redacted]", value)
    text = "".join(c for c in text if c.isprintable() or c in "\n\t")
    if limit and len(text) > limit:
        half = limit // 2
        return text[:half] + f" ... [{len(text) - 2 * half} characters omitted] ... " + text[-half:]
    return text


def metadata(path, tool):
    cwd = started = None
    with path.open(encoding="utf-8", errors="replace") as stream:
        for raw in stream:
            try:
                row = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            if not isinstance(row, dict):
                continue
            if tool == "codex":
                if row.get("type") != "session_meta":
                    continue
                data = obj(row.get("payload"))
            else:
                data = row
            if not cwd and isinstance(data.get("cwd"), str):
                cwd = data["cwd"]
            if not started and isinstance(data.get("timestamp"), str):
                started = data["timestamp"]
            if cwd and started:
                break
    project = Path(cwd.rstrip("/\\")).name if cwd else "unknown"
    return excerpt(project), excerpt(started) if started else "unknown"


def redact_input(value):
    if isinstance(value, dict):
        return {
            key: "[redacted]" if re.search(
                r"secret|access[_-]?key|token|password|passwd|api[_-]?key|authorization|cookie", str(key), re.I
            ) else redact_input(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_input(item) for item in value]
    return excerpt(value) if isinstance(value, str) and value else value


def sessions(tool):
    folder, pattern = SOURCES[tool]
    root = Path.home() / folder
    for path in root.glob(pattern):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            continue
        alias = hashlib.sha256(str(path).encode()).hexdigest()[:16]
        yield alias, path


class ClaudeBranches:
    """Map each UUID to its latest conversation line, through intervening metadata."""

    def __init__(self):
        self.turns = {}
        self.previous = None

    def observe(self, row, line, hidden):
        key = row.get("uuid")
        parent = row.get("parentUuid")
        prior = self.turns.get(parent) if isinstance(parent, str) else None
        turn = row.get("type") in ("user", "assistant") and not hidden
        root = parent is None and ("parentUuid" in row or self.previous is None)
        if isinstance(key, str) and key:
            if key in self.turns or row.get("isSidechain"):
                prior = self.turns[key] = None
                root = False
            elif turn:
                self.turns[key] = line if root or prior is not None else None
            else:
                self.turns[key] = prior
        if not turn or row.get("isSidechain"):
            return False, ""
        previous, self.previous = self.previous, line
        if root:
            return False, "separate branch" if previous is not None else ""
        if prior is None:
            return False, "follow-up unknown"
        if prior != previous:
            return False, f"separate branch from L{prior}"
        return True, ""


def claude_speaker(row, blocks):
    if any(row.get(k) for k in ("isMeta", "isCompactSummary", "isSidechain")):
        return "automated"
    if blocks and all(b.get("type") == "tool_result" for b in blocks):
        return "automated"
    if any(b.get("type") == "tool_result" for b in blocks):
        return "unknown"
    origin = row.get("origin")
    if isinstance(origin, dict):
        origin = origin.get("type", "")
    turn = row.get("turnOrigin")
    source = row.get("promptSource")
    if any(value in ("task-notification", "peer", "system", "automated", "subagent")
           for value in (origin, turn, source)):
        return "automated"
    if turn == "human" and source in (None, "typed") and origin in (None, "human"):
        return "human"
    return "unknown"


def codex_speaker(meta, active_turn, source):
    if source in ("subagent", "internal") or "subagent" in obj(source) or "internal" in obj(source):
        return "automated"
    kinds = meta.get("content_item_kinds") or []
    entries = meta.get("content_item_metadata")
    sources = [obj(obj(m).get("provenance")).get("type") for m in entries] if isinstance(entries, list) else []
    turn = meta.get("turn_id")
    if str(turn).startswith("auto-compact-") or sources == ["harness"]:
        return "automated"
    if kinds == ["environments.environment_context"]:
        return "automated"
    # Later messages in the same turn can be delegated results with user provenance.
    if (source in (None, "cli", "vscode") and isinstance(turn, str) and turn
            and turn == active_turn and kinds == ["user.text"] and sources == ["user"]):
        return "human"
    return "unknown"


def private_phase(message):
    return any(str(message.get(key)).lower() in ("analysis", "reasoning", "thinking")
               for key in ("phase", "stop_reason"))


def trace(stream, tool, start, end, full_line=None, worker=False):
    branches = ClaudeBranches()
    source = None
    calls = {}
    active_turn = None
    codex_prompt = False
    codex_rollback = False
    for line, raw in enumerate(stream, 1):
        if end and line > end:
            break
        show = line >= start
        try:
            row = json.loads(raw)
        except (ValueError, RecursionError):
            if show:
                print(f"L{line} unreadable record")
            active_turn = None
            continue
        if not isinstance(row, dict):
            continue
        kind = row.get("type")
        message = obj(row.get("message"))
        relation = ""
        role = kind
        phase = message.get("stop_reason")
        if tool == "codex":
            message = obj(row.get("payload"))
            if kind == "session_meta":
                source = message.get("source")
                active_turn = None
                codex_prompt = False
                codex_rollback = False
                continue
            if kind == "event_msg":
                if message.get("type") == "task_started":
                    attribution = obj(message.get("turn_attribution"))
                    spawned = attribution.get("initiating_agent_path") or attribution.get("parent_turn_id")
                    active_turn = None if spawned else message.get("turn_id")
                elif message.get("type") in ("task_complete", "turn_aborted"):
                    active_turn = None
                elif message.get("type") == "thread_rolled_back":
                    active_turn = None
                    codex_rollback = True
                continue
            if kind != "response_item":
                continue
            meta = obj(message.get("internal_chat_message_metadata_passthrough"))
            role = message.get("role")
            phase = message.get("phase")
            if role == "assistant" and (private_phase(message) or str(meta.get("turn_id")).startswith("auto-compact-")):
                continue
            blocks = [message]
            if role == "user":
                speaker = codex_speaker(meta, active_turn, source)
                follows = codex_prompt and not codex_rollback
                if speaker == "human":
                    codex_prompt = True
                    if codex_rollback:
                        relation = "follow-up unknown"
                        codex_rollback = False
                if speaker != "automated":
                    active_turn = None
        else:
            content = message.get("content")
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            thoughts_only = blocks and all(b.get("type") in ("thinking", "redacted_thinking") for b in blocks)
            hidden = kind == "assistant" and (private_phase(message) or thoughts_only)
            follows, relation = branches.observe(row, line, hidden)
            if row.get("isSidechain") and kind == "user" and show:
                print(f"L{line} automated side branch")
            if hidden or kind not in ("assistant", "user") or row.get("isSidechain"):
                continue
            if role == "user":
                speaker = claude_speaker(row, blocks)
        if role == "user":
            if worker and speaker == "human":
                speaker = "unknown"
            label = speaker
            if speaker == "human":
                label += " next / prompt" if follows else " prompt"
                timestamp = row.get("timestamp")
                if isinstance(timestamp, str):
                    try:
                        label += " at " + datetime.fromisoformat(timestamp.replace("Z", "+00:00")).isoformat()
                    except ValueError:
                        pass
            if show:
                if relation:
                    label += f" ({relation})"
                text = "" if speaker == "automated" else excerpt(message.get("content"))
                print(f"L{line} {label} {text}".rstrip())
        elif role == "assistant":
            if show and relation:
                print(f"L{line} {relation}")
            text = excerpt(message.get("content"))
            if show and text != "[no text]":
                label = {"end_turn": "reply", "final_answer": "reply",
                         "commentary": "progress", "tool_use": "progress"}.get(str(phase), "assistant")
                print(f"L{line} {label} {text}")
        for block in blocks:
            event = block.get("type")
            if event in ("function_call", "custom_tool_call", "tool_use"):
                call_id = block.get("call_id") or block.get("id")
                name = excerpt(block.get("name"))
                if isinstance(call_id, str) and call_id:
                    calls[call_id] = (f"L{line} {name}", show)
                inputs = block.get("input", block.get("arguments"))
                details = []
                if isinstance(inputs, str):
                    try:
                        inputs = json.loads(inputs)
                    except (ValueError, RecursionError):
                        details.append(f"input: {excerpt(inputs)}")
                        inputs = None
                if isinstance(inputs, str):
                    details.append(f"input: {excerpt(inputs)}")
                if isinstance(inputs, dict):
                    for key, value in redact_input(inputs).items():
                        formatted = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                        details.append(f"{excerpt(str(key))}: {formatted}")
                elif inputs is not None and not isinstance(inputs, str):
                    details.append(f"input: {json.dumps(redact_input(inputs), ensure_ascii=False)}")
                detail = " " + " | ".join(details) if details else ""
                if show:
                    print(f"L{line} action {name}{detail}")
            elif event in ("function_call_output", "custom_tool_call_output", "tool_result"):
                call_id = block.get("call_id") or block.get("tool_use_id")
                action = calls.pop(call_id, ("unknown action", False))[0] if isinstance(call_id, str) else "unknown action"
                status = "error" if block.get("is_error") else "result"
                if show:
                    print(f"L{line} {status} for {action} {excerpt(block.get('output', block.get('content')), None if line == full_line else 480)}")
    for action, visible in calls.values():
        if visible:
            print(f"{action} result unknown in range")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    listing = commands.add_parser("list")
    listing.add_argument("tool", choices=SOURCES)
    listing.add_argument("--limit", type=int, default=10)
    listing.add_argument("--project")
    review = commands.add_parser("trace")
    review.add_argument("tool", choices=SOURCES)
    review.add_argument("alias")
    review.add_argument("--start", type=int, default=1)
    review.add_argument("--end", type=int)
    review.add_argument("--full-line", type=int)
    review.add_argument("--worker", action="store_true",
                        help="Treat apparent human input in a shared worker window as unknown.")
    args = parser.parse_args()
    files = dict(sessions(args.tool))
    if args.command == "list":
        recent = sorted(files.items(), key=lambda item: item[1].stat().st_mtime, reverse=True)
        count = 0
        for alias, path in recent:
            project, started = metadata(path, args.tool)
            if args.project is not None and project != args.project:
                continue
            if count >= args.limit:
                break
            count += 1
            info = path.stat()
            date = datetime.fromtimestamp(info.st_mtime).isoformat(timespec="seconds")
            print(alias, args.tool, f"project={project}", f"started={started}", f"modified={date}", info.st_size, "bytes")
        return
    if args.alias not in files or args.start < 1 or (args.end is not None and args.end < args.start):
        parser.error("Choose a listed session and a valid line range.")
    with files[args.alias].open("rb") as stream:
        trace(stream, args.tool, args.start, args.end, args.full_line, args.worker)


if __name__ == "__main__":
    main()
