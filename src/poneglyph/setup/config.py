"""Safe, one-command user configuration for supported MCP clients."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from typing import Any, Iterator, Sequence
from urllib.parse import urlsplit
from urllib.request import url2pathname

from poneglyph.installer import SKILL_DESCRIPTION, launcher_path, mcp_launch
from poneglyph.jsonutil import strict_json_loads
from poneglyph.retrieval_policy import RETRIEVAL_POLICY
from poneglyph.terminal import escape_terminal

_MAX_FILE_BYTES = 1_048_576
_MAX_COMMAND_OUTPUT_BYTES = 1_048_576
_COMMAND_TIMEOUT_SECONDS = 15.0
_SERVER_TIMEOUT_SECONDS = 15.0
_LOCK_TIMEOUT_SECONDS = 10.0
_LOCK_STALE_SECONDS = 300.0
# Tools a Poneglyph MCP launch must expose (each with an input schema).
# Additional tools are tolerated so additive contract changes stay compatible.
_REQUIRED_TOOLS = frozenset({"skill_list", "skill_search", "skill_open"})
_SAFE_RUNTIME_ENV = {
    "PONEGLYPH_SKILL_ROOT",
    "PONEGLYPH_BRAIN_ROOT",
    "PONEGLYPH_BRAIN_STANDALONE",
}
# 0.1.x knowledge-brain settings. Nothing in 0.2 reads them, so replacing a
# Poneglyph launch drops them instead of carrying them forward.
_LEGACY_RUNTIME_ENV = frozenset(
    {"PONEGLYPH_BRAIN_ROOT", "PONEGLYPH_BRAIN_STANDALONE"}
)
_CLIENTS = ("kiro", "claude", "codex", "opencode", "agy")
_CLAUDE_RECEIPT_VERSION = 2
_CLAUDE_RECEIPT_NAME = "registration-receipt.json"
_MIGRATION_JOURNAL_VERSION = 2
_MIGRATION_JOURNAL_NAME = "migration-journal.json"
_MIGRATION_TARGET_NAME = "poneglyph"
_MIGRATION_OPERATIONS = {"brain-cleanup", "target-upgrade"}
_MIGRATION_PHASES = {"authorized", "target-added"}
_BEGIN_MARKER = "<!-- poneglyph:instructions:begin -->"
_END_MARKER = "<!-- poneglyph:instructions:end -->"
# Managed-template versions that predate the current wording, accepted for
# in-place upgrade of setup-owned files that a user has not modified.
_PREVIOUS_KIRO_STEERING_SHA256 = (
    # Versions 0.2.0 to 0.2.6: skill_search and skill_list, before skill_find.
    "9acc8e401fea7c1324e38b0d9173715757ee795c6ea8ef2289c9e550524a3cd0",
    "2d62236241699281ff097b9a2e288ebe4a2723d00e43c911ad0d571662a0cd6a",
    "202e60b39ccfc9d3a0814ccb4cafb65aa2d9a6898d06288918144c30d451c369",
    # Task-domain retrieval policy before portable skill browsing.
    "a44ffb6ebe3a96020f7dee4d9c40f77000ed132b13be423089cd2973be193317",
    # Agent-only retrieval policy before task-level domain bundles.
    "4734f37ba68e4a96727ff8691956eb08bb9c9e4483c98a98685125372d24fbb9",
    "72852eb29d3d3fb4eda0f444af41df827dbb96caa483d01c9fde7e6dbced1f6a",
    "3012083f69b9a09d3ba24d6eef9877f4283e4bc86c92de6266c97b319f4bafa2",
    "d06b9800af670c2939155d015d04bbac1da3b740a7f0873e8f12ac7190a898d2",
    "6bc36d94c2686df9f67f8ae6e8a9f1a3ffcfdbc93995fe5e6bf2162d29809046",
    "e59733ee218edda5c9615d9d24345630899ffa4c1910210b61c9a45339a54991",
    "c134fe975f3f9d89e1df8a378e77515869762b854200a8cbf77fdb79dc8aaccf",
    "9923fed0c36a9c870fc30d913febe275babeb6867e0f3e04b192d8a1ea8fc4af",
    "a639475f84209046bbe2f4e07656d9e131dd0a9754ac58615c3a8b1804bf6f21",
    "20480b31d5454ae982fb02f6a937c506971f23a9ce4d4e12cf85bb5fc42c57bb",
    "ed7a0c4d7ccaa95eec08b608c20eb73295fe517c6f7fa2685b7799be5bfa22eb",
    # Pre-playbook short retrieval policy (v5-era wording).
    "c5bc2ac7ecee398f09b7355062e2d402dfb84029655de66b8c57ae029764e93c",
    # Mandatory retrieve-and-cite retrieval policy.
    "1910fb3cb4d4e497364c1abe1f5e492c9bf63e11510e3eaf2df0c0cd51a37fe1",
    # Optional search policy that still inlined expand host policy.
    "c4d8a6fad963aa6a36ac610efcc297229c4ba8e675ff101325364829b8fb8f5e",
    # Optional retrieval policy before UI/frontend trigger guidance.
    "67f825ec26557c5bf9700362d4c16c3e9e3726c2d5fb4c6263ef289d838e34f6",
    # UI/frontend trigger guidance before lookup-default + never-instructions.
    "512ca60d49037c94afa480c41b8d97f792771bb121dc18cf042a909d0b9c1ade",
    # Lookup-default + never-instructions before fail-open wording.
    "237d28d30bdd3efbf85cb1dab20e222a1f69070c841dd19f081880c0e9c28282",
)
_PREVIOUS_COMMAND_SKILL_SHA256 = (
    # Versions 0.2.0 to 0.2.6: skill_search and skill_list, before skill_find.
    "33441dc908700601028930689ebfbc19aa98c320fad45a16a7ea372b4483452c",
    "0b5909ed2d8440f2d98b93d515ed4ce9c11aec8ef410bbede0c12d5f8b76d2b6",
    "179095295eaa02f29799b358b6be22833a13a04e7d67255652f9846f39fd3ef0",
    # Task-domain command router before portable skill browsing.
    "afcd3348c2f11d11157906f53bf8656a3afce0f3dad257a5cbaf58c22acb9690",
    # Command skill before task-level domain bundles.
    "9df4e076e9f2db20797432c63a1df23d7ea66600314044db250846915d6ed832",
    "7972aff0c3354ee78bae32d6ec04a1c926dd6020784099d4662b8bb0c75cce17",
    "68a889804ceb11ccc2ace0462566e8d7a6f3ea3c980cbef973da30b3074da914",
    "3fc14ceb1b99e35092df271817b8bc4eb64564f7a82f68d88be63b20b4227a5f",
    "f798eec4a010e7807b616282f00ba54a2524a22ad04c3b7334740e66c62f3f59",
    "97b7cd4bf27fead041cc3d5718458ec1a30688b2f95f789a27eb2b6aed388d06",
    # Pre-playbook command skill body.
    "c81087a27a3788785293c6d90a06c75df4b38236b9247cfbbc0b5ebb83eab27d",
    # Command skill with mandatory retrieve-and-cite playbook.
    "bb8918fb7ebf55ec067d460b18a1f1b53a47a0a71573b342a78a851ecbdbb776",
    # Command skill after optional-search wording, before brain_lookup.
    "8b9aa245303db995632604a3575262ebfdcf3bba9cf9fc21decec3a742181363",
    # Optional lookup wording before UI/frontend trigger guidance.
    "ffd4cb056de8419720465e192bada84e15f26646fd04d35d799874288afbee4d",
    # UI/frontend trigger guidance before lookup-default + never-instructions.
    "a7ecc80c66bdbeb5755da608d26d6eaa6dcbc20262c739e006bd5f954232970a",
    # Lookup-default + never-instructions before fail-open wording.
    "1ef5569f7c46c59643d9da80674be219527b6260bd9130349dc5fd88a4761324",
)
_PREVIOUS_OPENCODE_INSTRUCTIONS_SHA256 = (
    # Versions 0.2.0 to 0.2.6: skill_search and skill_list, before skill_find.
    "298d400e5c6ddd14263d3eedca4b12cfe447046dccc0c42c49cac5177decc6cd",
    "950bb0ebce56aeb99e262b4972c688c849965085af030d6fdd5b68e51abd8a4b",
    "123f3a1a94629a4d852cac43bf9c193d580290fcadcc0b6d858c836196ee90d6",
    "a3babb709b5b7d37b0b7bc93f24599be2a49e8cd3f10c3490ef1760b560b760f",
    # Setup-owned instructions before task-level domain bundles.
    "50b24fe749c9c38850989727c5196527fd775fc839c9902867ce49a8a286532f",
    # Earlier setup-owned retrieval wording still present in existing installs.
    "40e8deed62a3a59423b24f4ddf1b6f4729b1df09e710f2a202c24953c40cc5ee",
)
_PREVIOUS_EXPANSION_SKILL_SHA256 = (
    "0a54b3cf922c754aae963f642392afab324a5d76f81e417ff21d368687be8b2b",
    "fa503bce3a21fadf4b9cbace03dfff375aa083d38952b13710d301c2dd6d226c",
    "324e982097d2f582cc640a4d9fa8754ab65cb333363bbcae6f054e91a43adca7",
    "33775b14a8db71126fa86b03c7dc3d2732043f0ca37d8e3187a4d8e86e672dcc",
    "e742e12f12b512cef10004fe37d6dc2768e07c7a915055dfb117df48742065d9",
    "b607327ff9b43ae2af55c26a5049e5e6a0154b97f0fda6b70fce33e06dc16088",
    "a49e0ff2b7f482774e5a3e928b4421f2ca4860533a422d5add996abd51a2ba2a",
    "6744b98a4eb4dcefacf51c32a2967f123b16da58c50bce873c74aa55bc12457b",
    "d8fcc1ff3617c70264ce8e49fe6e56e20a0b0ce2bf8f5479874aca2774cd7eab",
    "167d5119dc416ab212fc791e549304342e49324ecb0366a10685b4b76275471c",
    "e6efeaef00b7a8182df42011c4d80248c6c1d0a575d60bcf22f0ddc69a878efe",
    "7df08c5a631432fd28e4aa5087eaa07522c7a05273830cbb4f53e5d4779b7f11",
    "dba8a877231b1006547f4580e0515091351a9caa8042af8ea338b8994b17dc7c",
    "070d4ef37f1669b28a2f65adb3f748c49948a00e86abd91c0745af53f59a2e71",
    "f6c1cf5041b4033c7d287d20214de9faf1978c314e461063a335d7add6e97973",
    "2bc9cc4090725128da4c10f07c7fa673d502e2389f3f79767e2417ad08b68417",
    "b25cd3af654ce564702eb0a66a922bc3cd3c869c1842a8bbac81cf17266aef40",
)

# Host-injected agent policy (Claude/Codex/OpenCode markers, Kiro steering,
# Antigravity GEMINI.md).
# Same text as MCP SERVER_INSTRUCTIONS so agents get one lookup note everywhere.
_RETIRED_AGENT_SHA256 = {'kiro': {'poneglyph-web-researcher': ['98cf1e926e7bbd28ef6e59202329df1c6e3fae969ee702ff90ee04f7d6bbb128'], 'poneglyph-evidence-auditor': ['e8bdfc7d31b3108bb0d45775bead495d8c65fc695aaf5fb3ed109e9e421b8869'], 'poneglyph-counterevidence-scout': ['ec55229e81d120eb7549fd7866b0ba4b8516a5ffbe6c066e5aefe127ec436d83']}, 'claude': {'poneglyph-web-researcher': ['f20adfa83f16688e930e4e7fac4804d13154d4dc4cfd2453db70d5081d4fa38b', '78f0beb7c8b959a82d2d17282e2a0a9448788b93a50445c5884362cc2b9be113', '12b0b5ee0c440b3fd8b703d4b35bb6e04817ab55fcc0ab6a0a26420487808a73', 'c88f25a8afbdf639fd6787951f62ba426349128bb19f5aefa1a7f99deb6b07f9', '1e2372a7c510588868aa95272f8dafa7eb3dd37513c7a003e4d2e4d63409d983', 'bceb1b14a1da6af3f0b49f4ebd2f298e9f80bbf5714dd31f42c52fa9d0254fac', '20048f94c64df09189adb6fcb49261388fc18f9430fc7f255465b9d73ec9b34f', '6ecece37018117428fb872011c0683f538b0c9a81bae7ae069346a5875c10e66'], 'poneglyph-evidence-auditor': ['a35e68e0e60e3e5783287690c4de65fffb45c49b62b9a6431ec2bf0e077cf4fb'], 'poneglyph-counterevidence-scout': ['20222b73cd386c98d8ec063be388723363362d3e8d7a738ab3793ed72e96b617']}}

_MANAGED_BLOCK = f"{_BEGIN_MARKER}\n{RETRIEVAL_POLICY}\n{_END_MARKER}"
_KIRO_STEERING = (
    "---\n"
    "inclusion: always\n"
    "---\n\n"
    "<!-- Managed by `python -m poneglyph setup`; local edits make this file a conflict. -->\n\n"
    f"{RETRIEVAL_POLICY}\n"
)

_COMMAND_SKILL = f"""---
name: poneglyph
description: {json.dumps(SKILL_DESCRIPTION, ensure_ascii=False)}
---

# Poneglyph

""" + RETRIEVAL_POLICY + """

## Commands

Prefer the MCP tools. When MCP is unavailable, use the same steps in the shell:

- `python -m poneglyph find "csv export excel"`
- `python -m poneglyph open <name>`
- `python -m poneglyph open <name> --file <path>`

For an explicit `/poneglyph` request, search for its words, or open the skill it names.
`/poneglyph help` describes browsing without making changes.
`/poneglyph setup` runs `python -m poneglyph setup`, preserving supplied client
and dry-run options. Setup updates user-level MCP configuration and this skill.
For package updates, use the checkout's `python tools/install.py`.
"""


class SetupError(RuntimeError):
    """An operational setup failure."""


class SetupConflict(SetupError):
    """An existing user configuration conflicts with the requested setup."""


@dataclass(frozen=True)
class LaunchSpec:
    command: str
    args: tuple[str, ...]
    env: dict[str, str]

    def registration(self) -> dict[str, Any]:
        value: dict[str, Any] = {
            "command": self.command,
            "args": list(self.args),
        }
        if self.env:
            value["env"] = dict(self.env)
        return value


@dataclass(frozen=True)
class _FilePlan:
    path: Path
    expected: bytes | None
    content: bytes | None

    @property
    def changed(self) -> bool:
        return self.expected != self.content


@dataclass(frozen=True)
class _CommandResult:
    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class _LegacyDecision:
    env: dict[str, str]
    remove: bool
    note: str | None
    source_sha256: str | None = None


@dataclass(frozen=True)
class _MigrationJournal:
    path: Path
    content: bytes
    operation: str
    phase: str
    env: dict[str, str]
    source_sha256: str
    target_sha256: str


def build_launch_spec(*, mcp_args: Sequence[str] = ()) -> LaunchSpec:
    """Return a cwd/environment-independent launch for the current package."""

    package = Path(__file__).resolve().parent.parent
    executable, bootstrap = mcp_launch(package) or (
        Path(sys.executable).resolve(strict=True),
        (package / "_mcp_bootstrap.py").resolve(strict=True),
    )
    return LaunchSpec(str(executable), ("-I", str(bootstrap), *tuple(mcp_args)), {})


def _legacy_curation_launch_spec(
    write_root: Path | str, *, allow_publish: bool = False
) -> LaunchSpec:
    """Return a startup-bound curator or filesystem-publisher launch."""

    root = Path(write_root)
    if not root.is_absolute():
        raise SetupError(f"curation write root must be absolute: {root}")
    arguments = ["--write-root", str(Path(os.path.normpath(str(root))))]
    if allow_publish:
        arguments.append("--allow-publish")
    return build_launch_spec(mcp_args=arguments)


def _configured_absolute_path(variable: str) -> Path | None:
    if variable not in os.environ:
        return None
    configured = os.environ[variable]
    if not configured or not configured.strip():
        raise SetupError(f"{variable} must be a non-empty absolute path")
    path = Path(configured)
    if not path.is_absolute():
        raise SetupError(f"{variable} must be an absolute path: {configured!r}")
    return Path(os.path.normpath(str(path)))


def _windows_long_path(path: Path) -> Path:
    """Expand 8.3 short names such as RUNNER~1; parts that do not exist stay as they are."""
    existing = path
    missing: list[str] = []
    while not existing.exists() and existing.parent != existing:
        missing.append(existing.name)
        existing = existing.parent
    try:
        import ctypes

        buffer = ctypes.create_unicode_buffer(32768)
        length = ctypes.windll.kernel32.GetLongPathNameW(str(existing), buffer, len(buffer))
    except (ImportError, AttributeError, OSError):
        return path
    if not length:
        return path
    return Path(buffer.value).joinpath(*reversed(missing))


def _same_path(left: Path, right: Path) -> bool:
    if os.path.normcase(str(left)) == os.path.normcase(str(right)):
        return True
    if os.name == "nt":
        # The same folder can be spelled with a short name (RUNNER~1) and a long name.
        return os.path.normcase(str(_windows_long_path(left))) == os.path.normcase(
            str(_windows_long_path(right))
        )
    return False


def _user_home() -> Path:
    configured: Path | None = None
    if os.name == "nt":
        profile = _configured_absolute_path("USERPROFILE")
        drive_present = "HOMEDRIVE" in os.environ
        path_present = "HOMEPATH" in os.environ
        combined: Path | None = None
        if drive_present != path_present:
            raise SetupError(
                "HOMEDRIVE and HOMEPATH must be configured together"
            )
        if drive_present:
            drive = os.environ["HOMEDRIVE"]
            home_path = os.environ["HOMEPATH"]
            if not drive or not drive.strip() or not home_path or not home_path.strip():
                raise SetupError(
                    "HOMEDRIVE and HOMEPATH must form a non-empty absolute path"
                )
            candidate = Path(drive + home_path)
            if not candidate.is_absolute():
                raise SetupError(
                    "HOMEDRIVE and HOMEPATH must form an absolute path"
                )
            combined = Path(os.path.normpath(str(candidate)))
        if profile is not None and combined is not None and not _same_path(
            profile, combined
        ):
            raise SetupConflict(
                "USERPROFILE and HOMEDRIVE/HOMEPATH resolve to different homes"
            )
        configured = profile if profile is not None else combined
    else:
        configured = _configured_absolute_path("HOME")

    if configured is not None:
        return configured
    fallback = Path.home()
    if not fallback.is_absolute():
        raise SetupError("the operating-system home directory is not absolute")
    return Path(os.path.normpath(str(fallback)))


def _config_home(variable: str, default_name: str) -> Path:
    configured = _configured_absolute_path(variable)
    if configured is not None:
        return configured
    return _user_home() / default_name


def _xdg_config_home() -> Path | None:
    """Return $XDG_CONFIG_HOME when it is a non-empty absolute path.

    An unset or empty value is ignored so callers can fall back to the
    platform default. A relative or otherwise invalid value is rejected
    with the same checks used for other host path overrides.
    """
    configured = os.environ.get("XDG_CONFIG_HOME")
    if configured is None or not configured.strip():
        return None
    return _configured_absolute_path("XDG_CONFIG_HOME")


def _validate_home_overrides() -> None:
    _user_home()
    for variable, default_name in (
        ("KIRO_HOME", ".kiro"),
        ("CLAUDE_CONFIG_DIR", ".claude"),
        ("CODEX_HOME", ".codex"),
        ("GEMINI_HOME", ".gemini"),
    ):
        _config_home(variable, default_name)
    _opencode_root()


def _identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    # Windows may report creation time differently through a path lstat and an
    # open-handle fstat for the same file. Device/inode/mode plus size/mtime are
    # stable across both views and still detect replacement or content races.
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_size,
        info.st_mtime_ns,
    )


def _is_link_or_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return stat.S_ISLNK(info.st_mode) or bool(attributes & reparse_flag)


def _read_regular_file(path: Path) -> bytes | None:
    try:
        before = path.lstat()
    except FileNotFoundError:
        return None
    except PermissionError as error:
        raise SetupError(f"permission denied reading config target: {path}") from error
    if _is_link_or_reparse(before) or not stat.S_ISREG(before.st_mode):
        raise SetupConflict(f"refusing non-regular or symlink config target: {path}")
    if before.st_size > _MAX_FILE_BYTES:
        raise SetupConflict(f"config target is larger than {_MAX_FILE_BYTES} bytes: {path}")

    try:
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if (
                _is_link_or_reparse(opened)
                or not stat.S_ISREG(opened.st_mode)
                or _identity(opened) != _identity(before)
            ):
                raise SetupConflict(f"config target changed while being read: {path}")
            payload = stream.read(_MAX_FILE_BYTES + 1)
    except FileNotFoundError as error:
        raise SetupConflict(f"config target changed while being read: {path}") from error
    except PermissionError as error:
        raise SetupError(f"permission denied reading config target: {path}") from error
    if len(payload) > _MAX_FILE_BYTES:
        raise SetupConflict(f"config target is larger than {_MAX_FILE_BYTES} bytes: {path}")
    try:
        after = path.lstat()
    except FileNotFoundError as error:
        raise SetupConflict(f"config target changed while being read: {path}") from error
    if _is_link_or_reparse(after) or _identity(after) != _identity(before):
        raise SetupConflict(f"config target changed while being read: {path}")
    return payload


def _decode_utf8(payload: bytes, path: Path) -> str:
    if payload.startswith(b"\xef\xbb\xbf"):
        raise SetupConflict(f"config target must not contain a UTF-8 BOM: {path}")
    try:
        return payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise SetupConflict(f"config target is not valid UTF-8: {path}") from error


def _safe_directory(path: Path, *, create: bool) -> None:
    missing: list[Path] = []
    current = path
    while True:
        try:
            info = current.lstat()
        except FileNotFoundError:
            missing.append(current)
            parent = current.parent
            if parent == current:
                raise SetupError(f"cannot locate an existing parent for: {path}")
            current = parent
            continue
        if _is_link_or_reparse(info) or not stat.S_ISDIR(info.st_mode):
            raise SetupConflict(f"refusing non-directory or symlink config parent: {current}")
        break

    if not create:
        return
    for directory in reversed(missing):
        try:
            directory.mkdir()
        except FileExistsError:
            pass
        info = directory.lstat()
        if _is_link_or_reparse(info) or not stat.S_ISDIR(info.st_mode):
            raise SetupConflict(
                f"refusing non-directory or symlink config parent: {directory}"
            )


@contextmanager
def _exclusive_setup_lock(directory: Path) -> Iterator[None]:
    """Hold a bounded same-directory lock for setup-owned file replacement."""

    _safe_directory(directory, create=True)
    lock_path = directory / ".poneglyph-setup.lock"
    marker = f"{os.getpid()} {time.time_ns()}\n".encode("ascii")
    deadline = time.monotonic() + _LOCK_TIMEOUT_SECONDS
    descriptor: int | None = None

    while descriptor is None:
        try:
            descriptor = os.open(
                lock_path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                0o600,
            )
        except FileExistsError:
            try:
                info = lock_path.lstat()
            except FileNotFoundError:
                continue
            if _is_link_or_reparse(info) or not stat.S_ISREG(info.st_mode):
                raise SetupConflict(
                    f"refusing non-regular or symlink setup lock: {lock_path}"
                )
            age = max(0.0, time.time() - info.st_mtime)
            if age >= _LOCK_STALE_SECONDS:
                try:
                    lock_path.unlink()
                except FileNotFoundError:
                    pass
                continue
            if time.monotonic() >= deadline:
                raise SetupError(f"timed out waiting for setup lock: {lock_path}")
            time.sleep(0.05)
        except OSError as error:
            raise SetupError(f"could not create setup lock: {lock_path}") from error

    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(marker)
            stream.flush()
            os.fsync(stream.fileno())
        descriptor = None
        yield
    finally:
        if descriptor is not None:
            os.close(descriptor)
        try:
            current = _read_regular_file(lock_path)
        except SetupError:
            current = None
        if current == marker:
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass


def _atomic_write(plan: _FilePlan) -> bool:
    if not plan.changed:
        return False
    if plan.content is None:
        raise SetupError(f"cannot write retired setup-owned file: {plan.path}")
    _safe_directory(plan.path.parent, create=True)
    with _exclusive_setup_lock(plan.path.parent):
        current = _read_regular_file(plan.path)
        if current == plan.content:
            return False
        if current != plan.expected:
            raise SetupConflict(f"config target changed before update: {plan.path}")

        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{plan.path.name}.", suffix=".tmp", dir=str(plan.path.parent)
        )
        temporary = Path(temporary_name)
        try:
            try:
                os.chmod(temporary, 0o600)
            except OSError:
                pass
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(plan.content)
                stream.flush()
                os.fsync(stream.fileno())
            if _read_regular_file(plan.path) != plan.expected:
                raise SetupConflict(f"config target changed before update: {plan.path}")
            os.replace(temporary, plan.path)
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
    return True


def _atomic_delete(path: Path, expected: bytes) -> None:
    _safe_directory(path.parent, create=False)
    with _exclusive_setup_lock(path.parent):
        current = _read_regular_file(path)
        if current != expected:
            raise SetupConflict(f"setup-owned file changed before removal: {path}")
        try:
            path.unlink()
        except FileNotFoundError as error:
            raise SetupConflict(
                f"setup-owned file changed before removal: {path}"
            ) from error


def _owned_file_plan(
    path: Path,
    content: str,
    *,
    previous_sha256: Sequence[str] = (),
) -> _FilePlan:
    original = _read_regular_file(path)
    encoded = content.encode("utf-8")
    if original is not None and original != encoded:
        _decode_utf8(original, path)
        digest = hashlib.sha256(original).hexdigest()
        if digest not in previous_sha256:
            raise SetupConflict(
                f"managed Poneglyph file was modified; preserving it: {path}"
            )
    return _FilePlan(path, original, encoded)


def _retired_owned_file_plan(
    path: Path,
    *,
    known_sha256: Sequence[str],
) -> _FilePlan:
    original = _read_regular_file(path)
    if original is None:
        return _FilePlan(path, None, None)
    _decode_utf8(original, path)
    if hashlib.sha256(original).hexdigest() not in known_sha256:
        raise SetupConflict(
            f"retired Poneglyph file was modified; preserving it: {path}"
        )
    return _FilePlan(path, original, None)


def _managed_block_plan(path: Path) -> _FilePlan:
    original = _read_regular_file(path)
    if original is None:
        return _FilePlan(path, None, (_MANAGED_BLOCK + "\n").encode("utf-8"))
    text = _decode_utf8(original, path)
    begin_count = text.count(_BEGIN_MARKER)
    end_count = text.count(_END_MARKER)
    if begin_count == 0 and end_count == 0:
        separator = "" if not text else ("\n" if text.endswith("\n") else "\n\n")
        updated = text + separator + _MANAGED_BLOCK + "\n"
    elif begin_count == 1 and end_count == 1:
        begin = text.index(_BEGIN_MARKER)
        end_start = text.index(_END_MARKER)
        if end_start < begin:
            raise SetupConflict(f"malformed Poneglyph managed marker block: {path}")
        end = end_start + len(_END_MARKER)
        updated = text[:begin] + _MANAGED_BLOCK + text[end:]
    else:
        raise SetupConflict(f"malformed Poneglyph managed marker block: {path}")
    return _FilePlan(path, original, updated.encode("utf-8"))


def _normalized_command(value: str) -> str:
    return os.path.normcase(os.path.abspath(value))


def _valid_env(value: Any) -> bool:
    return value is None or (
        isinstance(value, dict)
        and all(
            isinstance(key, str) and isinstance(item, str)
            for key, item in value.items()
        )
    )


def _registration_mappings(value: Any) -> Iterator[dict[str, Any]]:
    if not isinstance(value, dict):
        return
    pending = [value]
    while pending:
        candidate = pending.pop()
        yield candidate
        for key in ("transport", "server", "config"):
            nested = candidate.get(key)
            if isinstance(nested, dict):
                pending.append(nested)


def _mapping_explicitly_disabled(value: Any) -> bool:
    for candidate in _registration_mappings(value):
        if candidate.get("enabled") is False or candidate.get("disabled") is True:
            return True
        disabled_reason = candidate.get("disabled_reason")
        if isinstance(disabled_reason, str) and disabled_reason.strip():
            return True
        status = candidate.get("status")
        if isinstance(status, str) and re.search(
            r"(?i)\bdisabled\b", status
        ) is not None:
            return True
    return False


def _read_only_launch(command: str, args: Sequence[str], spec: LaunchSpec) -> bool:
    """Return whether a launch is the exact current isolated bootstrap."""

    return (
        _normalized_command(command) == _normalized_command(spec.command)
        and list(args) == list(spec.args)
    )


def _installed_source_bootstrap() -> Path | None:
    """Read this installation's local checkout origin without importing its code."""
    try:
        installed = distribution("poneglyph")
        package = Path(__file__).resolve().parent.parent
        if not _same_path(Path(installed.locate_file("poneglyph")).resolve(), package):
            return None
        raw = installed.read_text("direct_url.json")
        if raw is None:
            return None
        origin = strict_json_loads(raw)
        if (
            not isinstance(origin, dict)
            or not isinstance(origin.get("dir_info"), dict)
            or not isinstance(origin.get("url"), str)
            or any(key in origin for key in ("vcs_info", "archive_info", "subdirectory"))
        ):
            return None
        url = urlsplit(origin["url"])
        if url.scheme != "file" or url.netloc or url.query or url.fragment:
            return None
        checkout = Path(url2pathname(url.path))
        if not checkout.is_absolute():
            return None
        return checkout / "src" / "poneglyph" / "_mcp_bootstrap.py"
    except (PackageNotFoundError, OSError, TypeError, ValueError):
        return None


def _trusted_isolated_bootstrap(
    bootstrap: Path, spec: LaunchSpec
) -> bool:
    """Accept current, recorded source, or this interpreter's legacy install paths."""

    if not bootstrap.is_absolute():
        return False
    normalized = Path(os.path.normpath(str(bootstrap)))
    current = Path(spec.args[1]) if len(spec.args) >= 2 else Path()
    if current.is_absolute() and _same_path(normalized, current):
        return True
    source = _installed_source_bootstrap()
    if source is not None and _same_path(normalized, source):
        return True
    if os.name != "nt":
        return False
    installed = (
        Path(spec.command).parent
        / "Lib"
        / "site-packages"
        / "poneglyph"
        / "_mcp_bootstrap.py"
    )
    if _same_path(normalized, Path(os.path.normpath(str(installed)))):
        return True
    roaming = _configured_absolute_path("APPDATA")
    if roaming is None:
        roaming = _user_home() / "AppData" / "Roaming"
    legacy = (
        roaming
        / "Python"
        / f"Python{sys.version_info.major}{sys.version_info.minor}"
        / "site-packages"
        / "poneglyph"
        / "_mcp_bootstrap.py"
    )
    return _same_path(normalized, Path(os.path.normpath(str(legacy))))


def _isolated_bootstrap_suffix(
    command: str, args: Sequence[str], spec: LaunchSpec
) -> list[str] | None:
    """Return arguments after a trusted setup-generated isolated launch."""

    values = list(args)
    if (
        _normalized_command(command) != _normalized_command(spec.command)
        or len(values) < 2
        or values[0] != "-I"
    ):
        return None
    bootstrap = Path(values[1])
    if (
        bootstrap.name != "_mcp_bootstrap.py"
        or bootstrap.parent.name.casefold() != "poneglyph"
        or not _trusted_isolated_bootstrap(bootstrap, spec)
    ):
        return None
    return values[2:]


def _historical_isolated_launch(
    command: str, args: Sequence[str], spec: LaunchSpec
) -> bool:
    """Recognize only prior setup-owned bootstrap argument shapes."""

    suffix = _isolated_bootstrap_suffix(command, args, spec)
    if suffix is None:
        return False
    if suffix == []:
        return True
    if len(suffix) not in {2, 3} or suffix[0] != "--write-root":
        return False
    root = Path(suffix[1])
    if not root.is_absolute():
        return False
    return len(suffix) == 2 or suffix[2] == "--allow-publish"


_PYTHON_EXECUTABLE = re.compile(r"pythonw?(?:\d+(?:\.\d+)*t?)?", re.IGNORECASE)
_WINDOWS_ABSOLUTE = re.compile(r"(?:[A-Za-z]:[\\/]|[\\/]{2}[^\\/])")


def _executable_stem(command: str) -> str:
    """Return the executable name for Windows or POSIX paths, without .exe."""

    name = re.split(r"[\\/]", command)[-1].casefold()
    return name[:-4] if name.endswith(".exe") else name


def _foreign_isolated_launch(command: str, args: Sequence[str]) -> bool:
    """Recognize a plain setup-style ``-I <...>/poneglyph/_mcp_bootstrap.py``.

    The interpreter may differ from the one running setup (another venv or the
    global Python), so only the shape is checked: a Python executable, exactly
    ``-I`` plus an absolute bootstrap path in Windows or POSIX form. Windows
    paths compare case-insensitively. Launches with extra arguments still need
    the stricter same-interpreter rules of ``_historical_isolated_launch``.
    """

    values = list(args)
    if (
        len(values) != 2
        or values[0] != "-I"
        or _PYTHON_EXECUTABLE.fullmatch(_executable_stem(command)) is None
    ):
        return False
    bootstrap = values[1]
    # Absolute means a drive with separator, a UNC share, or a leading "/".
    # Drive-relative ("C:poneglyph\\...") and relative ("..\\poneglyph\\...")
    # paths are not Poneglyph launches, backslashes or not.
    windows_style = _WINDOWS_ABSOLUTE.match(bootstrap) is not None
    if not (windows_style or bootstrap.startswith("/")):
        return False
    parts = [part for part in re.split(r"[\\/]", bootstrap) if part]
    if len(parts) < 2:
        return False
    tail = parts[-2:]
    if windows_style or os.name == "nt":
        tail = [part.casefold() for part in tail]
    return tail == ["poneglyph", "_mcp_bootstrap.py"]


def _legacy_command_launch(command: str, args: Sequence[str]) -> bool:
    """Recognize historical Poneglyph launches only as migration candidates."""

    executable = Path(command).name.casefold()
    if executable.endswith(".exe"):
        executable = executable[:-4]
    if executable == "poneglyph-mcp":
        return list(args) == []
    return bool(re.fullmatch(r"python(?:\d+(?:\.\d+)*)?", executable)) and list(
        args
    ) == ["-m", "poneglyph.mcp"]


def _recognized_poneglyph_launch(
    command: str, args: Sequence[str], spec: LaunchSpec
) -> bool:
    return (
        _read_only_launch(command, args, spec)
        or _historical_isolated_launch(command, args, spec)
        or _foreign_isolated_launch(command, args)
        or _legacy_command_launch(command, args)
    )


def _migrated_env(
    spec: LaunchSpec, legacy_env: dict[str, str] | None
) -> dict[str, str]:
    preserved = {
        key: value
        for key, value in (legacy_env or {}).items()
        if key.upper() in _SAFE_RUNTIME_ENV
        and key.upper() not in _LEGACY_RUNTIME_ENV
    }
    preserved.update(spec.env)
    return preserved


def _replaced_launch_env(
    spec: LaunchSpec, legacy_env: dict[str, str] | None
) -> dict[str, str]:
    """Environment for a replaced launch.

    Unknown keys stay, PONEGLYPH_SKILL_ROOT stays, the 0.1.x brain keys go, and
    PYTHONPATH/PYTHONHOME go because the isolated (-I) launch ignores them.
    """

    env = {
        key: value
        for key, value in (legacy_env or {}).items()
        if key.upper() not in {"PYTHONPATH", "PYTHONHOME"} | _SAFE_RUNTIME_ENV
    }
    env.update(_migrated_env(spec, legacy_env))
    return env


def _format_launch(command: str, args: Sequence[str]) -> str:
    return " ".join(
        f'"{part}"' if not part or any(char.isspace() for char in part) else part
        for part in (command, *args)
    )


def _replacement_note(
    label: str,
    old_command: str,
    old_args: Sequence[str],
    old_env: dict[str, str] | None,
    spec: LaunchSpec,
    new_env: dict[str, str] | None,
) -> str | None:
    """Describe how setup replaces an existing Poneglyph launch (old -> new)."""

    parts: list[str] = []
    if _normalized_command(old_command) != _normalized_command(spec.command) or list(
        old_args
    ) != list(spec.args):
        parts.append(
            f"replaces existing Poneglyph launch {label}: "
            f"{_format_launch(old_command, old_args)} -> "
            f"{_format_launch(spec.command, spec.args)}"
        )
    dropped = sorted(key for key in (old_env or {}) if key not in (new_env or {}))
    if dropped:
        legacy = [key for key in dropped if key.upper() in _LEGACY_RUNTIME_ENV]
        detail = " (0.1.x setting, unused since 0.2.0)" if legacy == dropped else ""
        parts.append(f"drops env {', '.join(dropped)} from {label}{detail}")
    return "; ".join(parts) or None


_BRAIN_MOVE_NOTE = "moves legacy {label} to {target}"


def _join_notes(*notes: str | None) -> str | None:
    present = [note for note in notes if note]
    return "; ".join(present) or None


def _kiro_migrated_registration(
    spec: LaunchSpec,
    legacy: Any,
    notes: list[str] | None = None,
    label: str = "mcpServers.poneglyph",
) -> dict[str, Any] | None:
    """Losslessly migrate one enabled Kiro launch, excluding Python scaffolding."""

    if not isinstance(legacy, dict) or _mapping_explicitly_disabled(legacy):
        return None
    matches: list[dict[str, Any]] = []
    for candidate in _registration_mappings(legacy):
        if "command" not in candidate:
            continue
        command = candidate.get("command")
        args = candidate.get("args", [])
        env = candidate.get("env", {})
        if not (
            isinstance(command, str)
            and isinstance(args, list)
            and all(isinstance(item, str) for item in args)
            and _valid_env(env)
            and _recognized_poneglyph_launch(command, args, spec)
        ):
            return None
        matches.append(candidate)
    if len(matches) != 1:
        return None
    launch = matches[0]
    original_launch_env = launch.get("env")
    if isinstance(original_launch_env, dict) and _relative_custom_root(
        original_launch_env
    ):
        return None

    def migrate(value: Any) -> Any:
        if isinstance(value, dict):
            migrated = {key: migrate(item) for key, item in value.items()}
            if value is launch:
                migrated["command"] = spec.command
                migrated["args"] = list(spec.args)
                original_env = value.get("env")
                if isinstance(original_env, dict):
                    env = _replaced_launch_env(spec, original_env)
                    if env:
                        migrated["env"] = env
                    else:
                        migrated.pop("env", None)
                elif spec.env:
                    migrated["env"] = dict(spec.env)
                if notes is not None:
                    note = _replacement_note(
                        label,
                        value["command"],
                        value.get("args", []),
                        original_env if isinstance(original_env, dict) else None,
                        spec,
                        migrated.get("env"),
                    )
                    if note:
                        notes.append(note)
            return migrated
        if isinstance(value, list):
            return [migrate(item) for item in value]
        return value

    migrated = migrate(legacy)
    return migrated if isinstance(migrated, dict) else None


def _kiro_plan(
    spec: LaunchSpec, notes: list[str] | None = None
) -> tuple[_FilePlan, _FilePlan]:
    root = _config_home("KIRO_HOME", ".kiro")
    config_path = root / "settings" / "mcp.json"
    steering_path = root / "steering" / "poneglyph.md"

    original = _read_regular_file(config_path)
    if original is None:
        config: Any = {}
    else:
        try:
            config = strict_json_loads(_decode_utf8(original, config_path))
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupConflict(
                f"config target contains malformed JSON: {config_path}"
            ) from error
    if not isinstance(config, dict):
        raise SetupConflict(f"config target must contain a JSON object: {config_path}")
    servers = config.get("mcpServers")
    if servers is None:
        servers = {}
    if not isinstance(servers, dict):
        raise SetupConflict(f"mcpServers must be a JSON object: {config_path}")

    updated_servers = dict(servers)
    target_present = "poneglyph" in servers
    if target_present:
        migrated_target = _kiro_migrated_registration(
            spec, servers["poneglyph"], notes
        )
        if migrated_target is None:
            raise SetupConflict(
                f"existing mcpServers.poneglyph is incompatible; preserving it: {config_path}"
            )
        updated_servers["poneglyph"] = migrated_target
        # Once the target exists, never infer ownership of or remove another key.
    else:
        brain_notes: list[str] = []
        migrated_legacy = _kiro_migrated_registration(
            spec, servers.get("brain"), brain_notes, "mcpServers.brain"
        )
        if migrated_legacy is None:
            updated_servers["poneglyph"] = spec.registration()
        else:
            updated_servers["poneglyph"] = migrated_legacy
            updated_servers.pop("brain", None)
            if notes is not None:
                notes.append(
                    _BRAIN_MOVE_NOTE.format(
                        label="mcpServers.brain", target="mcpServers.poneglyph"
                    )
                )
                notes.extend(brain_notes)

    updated_config = dict(config)
    updated_config["mcpServers"] = updated_servers
    if updated_config == config and original is not None:
        config_content = original
    else:
        config_content = (
            json.dumps(updated_config, indent=2, ensure_ascii=False, allow_nan=False)
            + "\n"
        ).encode("utf-8")
    return (
        _FilePlan(config_path, original, config_content),
        _owned_file_plan(
            steering_path,
            _KIRO_STEERING,
            previous_sha256=_PREVIOUS_KIRO_STEERING_SHA256,
        ),
    )


def _opencode_root() -> Path:
    configured = _configured_absolute_path("OPENCODE_CONFIG_DIR")
    if configured is not None:
        return configured
    xdg_home = _xdg_config_home()
    if xdg_home is not None:
        return xdg_home / "opencode"
    return _user_home() / os.path.join(".config", "opencode")


def _opencode_registration(spec: LaunchSpec) -> dict[str, Any]:
    value: dict[str, Any] = {
        "type": "local",
        "command": [spec.command, *spec.args],
        "enabled": True,
    }
    if spec.env:
        value["environment"] = dict(spec.env)
    return value


def _opencode_migrated_registration(
    value: Any,
    spec: LaunchSpec,
    notes: list[str] | None = None,
    label: str = "mcp.poneglyph",
) -> dict[str, Any] | None:
    """Upgrade a recognized enabled launch, preserving its non-legacy environment."""
    if not isinstance(value, dict) or set(value) - {"type", "command", "enabled", "environment"}:
        return None
    command = value.get("command")
    environment = value.get("environment", {})
    if (
        value.get("type") != "local" or value.get("enabled") is not True
        or not isinstance(command, list) or not command
        or not all(isinstance(part, str) for part in command)
        or not _valid_env(environment)
        or not _recognized_poneglyph_launch(command[0], command[1:], spec)
        or _relative_custom_root(environment)
    ):
        return None
    result = _opencode_registration(spec)
    merged = _replaced_launch_env(spec, environment)
    if merged:
        result["environment"] = merged
    if notes is not None:
        note = _replacement_note(
            label, command[0], command[1:], environment, spec, merged
        )
        if note:
            notes.append(note)
    return result


def _opencode_plan(
    spec: LaunchSpec, notes: list[str] | None = None
) -> tuple[_FilePlan, _FilePlan]:
    root = _opencode_root()
    instructions_path = root / ".poneglyph" / "instructions.md"
    registration = _opencode_registration(spec)
    loaded: dict[Path, tuple[bytes, dict[str, Any]]] = {}
    effective_instructions: list[str] = []
    for path in (
        root / "config.json",
        root / "opencode.json",
        root / "opencode.jsonc",
    ):
        content = _read_regular_file(path)
        if content is None:
            continue
        try:
            value = strict_json_loads(_decode_utf8(content, path))
        except (TypeError, ValueError, RecursionError) as error:
            detail = " with comments or trailing commas" if path.suffix == ".jsonc" else ""
            raise SetupConflict(
                f"cannot safely update OpenCode config{detail}; preserving it: {path}"
            ) from error
        if not isinstance(value, dict):
            raise SetupConflict(f"config target must contain a JSON object: {path}")
        servers = value.get("mcp", {})
        if not isinstance(servers, dict):
            raise SetupConflict(f"mcp must be a JSON object: {path}")
        instructions = value.get("instructions")
        if instructions is not None:
            if not isinstance(instructions, list) or not all(
                isinstance(item, str) for item in instructions
            ):
                raise SetupConflict(f"instructions must be an array of strings: {path}")
            effective_instructions = list(instructions)
        if "poneglyph" in servers:
            layer_notes: list[str] = []
            migrated = _opencode_migrated_registration(
                servers["poneglyph"], spec, layer_notes, f"mcp.poneglyph in {path.name}"
            )
            if notes is not None:
                notes.extend(layer_notes)
            if migrated is None:
                raise SetupConflict(
                    f"existing mcp.poneglyph is incompatible; preserving it: {path}"
                )
            registration = migrated
        loaded[path] = (content, value)

    config_path = next(
        (
            path
            for path in (root / "opencode.jsonc", root / "opencode.json")
            if path in loaded
        ),
        root / "opencode.json",
    )
    original, config = loaded.get(config_path, (None, {}))
    servers = config.get("mcp", {})
    updated_servers = dict(servers)
    updated_servers["poneglyph"] = registration
    updated_config = dict(config)
    if original is None:
        updated_config["$schema"] = "https://opencode.ai/config.json"
    updated_config["mcp"] = updated_servers
    instruction = str(instructions_path)
    if instruction not in effective_instructions:
        effective_instructions.append(instruction)
    updated_config["instructions"] = effective_instructions
    if updated_config == config and original is not None:
        config_content = original
    else:
        config_content = (
            json.dumps(updated_config, indent=2, ensure_ascii=False, allow_nan=False)
            + "\n"
        ).encode("utf-8")
    return (
        _FilePlan(config_path, original, config_content),
        _owned_file_plan(
            instructions_path,
            _MANAGED_BLOCK + "\n",
            previous_sha256=_PREVIOUS_OPENCODE_INSTRUCTIONS_SHA256,
        ),
    )


def _creation_options() -> dict[str, Any]:
    if os.name == "nt":
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    return {"start_new_session": True}


def _terminate_process_tree(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        try:
            completed = subprocess.run(
                ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
            if completed.returncode != 0 and process.poll() is None:
                process.kill()
        except (OSError, subprocess.SubprocessError):
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (OSError, ProcessLookupError):
            process.kill()


def _stop_process(process: subprocess.Popen[bytes]) -> None:
    _terminate_process_tree(process)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def _run_process(
    command: Sequence[str],
    *,
    input_bytes: bytes | None = None,
    environment: dict[str, str] | None = None,
    timeout: float = _COMMAND_TIMEOUT_SECONDS,
    cwd: Path | None = None,
) -> _CommandResult:
    with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
        try:
            process = subprocess.Popen(
                list(command),
                stdin=subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                env=environment,
                cwd=str(cwd) if cwd is not None else None,
                shell=False,
                **_creation_options(),
            )
        except OSError as error:
            raise SetupError(f"could not start command executable: {command[0]}") from error

        try:
            if input_bytes is not None and process.stdin is not None:
                try:
                    process.stdin.write(input_bytes)
                    process.stdin.flush()
                except BrokenPipeError:
                    pass
                finally:
                    process.stdin.close()

            deadline = time.monotonic() + timeout
            while True:
                stdout_size = os.fstat(stdout_file.fileno()).st_size
                stderr_size = os.fstat(stderr_file.fileno()).st_size
                if (
                    stdout_size > _MAX_COMMAND_OUTPUT_BYTES
                    or stderr_size > _MAX_COMMAND_OUTPUT_BYTES
                ):
                    _stop_process(process)
                    raise SetupError(f"command produced excessive output: {command[0]}")
                if process.poll() is not None:
                    break
                if time.monotonic() >= deadline:
                    _stop_process(process)
                    raise SetupError(f"command timed out: {command[0]}")
                time.sleep(0.02)

            stdout_size = os.fstat(stdout_file.fileno()).st_size
            stderr_size = os.fstat(stderr_file.fileno()).st_size
            if (
                stdout_size > _MAX_COMMAND_OUTPUT_BYTES
                or stderr_size > _MAX_COMMAND_OUTPUT_BYTES
            ):
                raise SetupError(f"command produced excessive output: {command[0]}")
            stdout_file.seek(0)
            stderr_file.seek(0)
            stdout = stdout_file.read(_MAX_COMMAND_OUTPUT_BYTES + 1)
            stderr = stderr_file.read(_MAX_COMMAND_OUTPUT_BYTES + 1)
        except BaseException:
            if process.poll() is None:
                _stop_process(process)
            raise

    try:
        stdout_text = stdout.decode("utf-8", errors="strict")
        stderr_text = stderr.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise SetupError(f"command output was not valid UTF-8: {command[0]}") from error
    return _CommandResult(process.returncode, stdout_text, stderr_text)


def verify_server(
    spec: LaunchSpec,
    *,
    required_tools: set[str] | frozenset[str] = _REQUIRED_TOOLS,
    expected_name: str = "poneglyph",
) -> None:
    """Start an exact configured launch and verify its MCP surface.

    The launch must expose every tool in ``required_tools`` with an input
    schema; additional tools are allowed.
    """

    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "poneglyph-setup", "version": "1"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
    ]
    if "skill_list" in required_tools:
        messages.append({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "skill_list", "arguments": {"limit": 1}},
        })
    encoded = b"".join(
        (json.dumps(message, ensure_ascii=False, allow_nan=False) + "\n").encode(
            "utf-8"
        )
        for message in messages
    )
    environment = os.environ.copy()
    environment.update(spec.env)
    result = _run_process(
        (spec.command, *spec.args),
        input_bytes=encoded,
        environment=environment,
        timeout=_SERVER_TIMEOUT_SECONDS,
        cwd=Path(tempfile.gettempdir()),
    )
    if result.returncode != 0:
        raise SetupError("Poneglyph MCP launch verification failed")

    responses: dict[Any, dict[str, Any]] = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        try:
            value = strict_json_loads(line)
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupError("Poneglyph MCP returned invalid JSON during verification") from error
        if isinstance(value, dict) and "id" in value:
            responses[value["id"]] = value
    initialize = responses.get(1, {}).get("result")
    tools_result = responses.get(2, {}).get("result")
    if not isinstance(initialize, dict):
        raise SetupError("Poneglyph MCP initialize verification failed")
    server_info = initialize.get("serverInfo")
    if not isinstance(server_info, dict) or server_info.get("name") != expected_name:
        raise SetupError("Poneglyph MCP reported an unexpected server name")
    from poneglyph.mcp.__main__ import SERVER_INSTRUCTIONS

    if initialize.get("instructions") != SERVER_INSTRUCTIONS:
        raise SetupError("Poneglyph MCP reported unexpected retrieval instructions")
    if not isinstance(tools_result, dict) or not isinstance(
        tools_result.get("tools"), list
    ):
        raise SetupError("Poneglyph MCP tools/list verification failed")
    listed_tools = tools_result["tools"]
    listed_by_name: dict[str, list[dict[str, Any]]] = {}
    for tool in listed_tools:
        if isinstance(tool, dict) and isinstance(tool.get("name"), str):
            listed_by_name.setdefault(tool["name"], []).append(tool)
    missing = sorted(set(required_tools) - set(listed_by_name))
    duplicated = sorted(
        name for name in required_tools if len(listed_by_name.get(name, ())) > 1
    )
    schemaless = sorted(
        name
        for name in required_tools
        if len(listed_by_name.get(name, ())) == 1
        and not isinstance(listed_by_name[name][0].get("inputSchema"), dict)
    )
    if missing or duplicated or schemaless:
        problems = []
        if missing:
            problems.append("missing " + ", ".join(missing))
        if duplicated:
            problems.append("listed more than once: " + ", ".join(duplicated))
        if schemaless:
            problems.append("no input schema for " + ", ".join(schemaless))
        raise SetupError(
            "Poneglyph MCP must expose "
            + ", ".join(sorted(required_tools))
            + " with input schemas (additional tools are allowed): "
            + "; ".join(problems)
        )
    if "skill_list" in required_tools:
        skill_result = responses.get(4, {}).get("result")
        if (
            not isinstance(skill_result, dict)
            or skill_result.get("isError") is not False
            or not isinstance(skill_result.get("content"), list)
            or len(skill_result["content"]) != 1
            or not isinstance(skill_result["content"][0], dict)
            or not isinstance(skill_result["content"][0].get("text"), str)
        ):
            raise SetupError("Poneglyph MCP skill_list verification failed")
        try:
            skills = strict_json_loads(skill_result["content"][0]["text"])
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupError("Poneglyph MCP skill_list returned invalid JSON") from error
        if (
            not isinstance(skills, dict)
            or type(skills.get("total")) is not int or skills["total"] < 1
            or not isinstance(skills.get("skills"), list) or len(skills["skills"]) != 1
            or not isinstance(skills["skills"][0], dict)
            or not isinstance(skills["skills"][0].get("id"), str)
            or not isinstance(skills.get("catalog_fingerprint"), str)
            or re.fullmatch(r"[0-9a-f]{64}", skills["catalog_fingerprint"]) is None
        ):
            raise SetupError("Poneglyph MCP skill_list reported an invalid catalog")


def _find_executables() -> dict[str, str | None]:
    kiro = shutil.which("kiro-cli") or shutil.which("kiro")
    if kiro is None:
        kiro_home = _config_home("KIRO_HOME", ".kiro")
        if kiro_home.is_dir():
            # Kiro IDE users can have a valid config home without its optional
            # CLI executable on PATH; setup writes this integration directly.
            kiro = str(kiro_home)
    return {
        "kiro": kiro,
        "claude": shutil.which("claude"),
        "codex": shutil.which("codex"),
        "opencode": shutil.which("opencode"),
        "agy": _find_agy(),
    }


def _selected_clients(
    requested: Sequence[str]
) -> tuple[list[str], dict[str, str]]:
    found = _find_executables()
    names = list(requested) if requested else ["auto"]
    selected: list[str] = []
    if "auto" in names:
        selected.extend(name for name in _CLIENTS if found[name] is not None)
    for name in names:
        if name == "auto" or name in selected:
            continue
        if found.get(name) is None:
            raise SetupError(f"requested client is not installed or not on PATH: {name}")
        selected.append(name)
    if not selected:
        raise SetupError(
            "no supported AI client detected; install Kiro CLI, Claude Code, "
            "Codex, OpenCode, or Antigravity CLI (agy) first, or run "
            "'poneglyph setup --print-config' for the configuration of any other MCP host"
        )
    return selected, {name: found[name] or "" for name in selected}


def _external_cwd() -> Path:
    home = _user_home()
    return home if home.is_dir() else Path(tempfile.gettempdir())


def _client_environment(client: str) -> dict[str, str]:
    environment = os.environ.copy()
    home = _user_home()
    if os.name == "nt":
        environment["USERPROFILE"] = str(home)
        drive, home_path = os.path.splitdrive(str(home))
        if drive:
            environment["HOMEDRIVE"] = drive
            environment["HOMEPATH"] = home_path or os.sep
        else:
            environment.pop("HOMEDRIVE", None)
            environment.pop("HOMEPATH", None)
    else:
        environment["HOME"] = str(home)

    variable = {
        "claude": "CLAUDE_CONFIG_DIR",
        "codex": "CODEX_HOME",
    }.get(client)
    if variable is None:
        raise SetupError(f"unsupported client command environment: {client}")
    if variable in os.environ:
        default_name = ".claude" if client == "claude" else ".codex"
        environment[variable] = str(_config_home(variable, default_name))
    return environment


def _run_client_process(client: str, command: Sequence[str]) -> _CommandResult:
    return _run_process(
        command,
        environment=_client_environment(client),
        cwd=_external_cwd(),
    )


def _missing_registration(
    result: _CommandResult, *, client: str, name: str
) -> bool:
    if result.returncode != 1:
        return False
    lines = [
        line.strip()
        for line in (result.stdout + "\n" + result.stderr).splitlines()
        if line.strip()
    ]
    if client == "claude":
        expected = {
            f'No MCP server named "{name}". Run `claude mcp add` to add one.',
            f'No MCP server named "{name}" in user scope',
        }
        configured_prefix = f'No MCP server named "{name}". Configured servers:'
        return any(line in expected or line.startswith(configured_prefix) for line in lines)
    if client == "codex":
        expected = f"Error: No MCP server named '{name}' found."
        return expected in lines
    return False


def _parse_args(value: Any) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if stripped.startswith("["):
        try:
            parsed = strict_json_loads(stripped)
        except (TypeError, ValueError):
            return None
        return parsed if isinstance(parsed, list) and all(
            isinstance(item, str) for item in parsed
        ) else None
    try:
        return shlex.split(stripped, posix=os.name != "nt")
    except ValueError:
        return None


def _registration_from_mapping(
    value: Any,
) -> tuple[str, list[str], dict[str, str] | None] | None:
    if not isinstance(value, dict):
        return None
    for candidate in reversed(list(_registration_mappings(value))):
        command = candidate.get("command")
        args = _parse_args(candidate.get("args", []))
        if isinstance(command, str) and args is not None:
            raw_env = candidate.get("env")
            if raw_env is None:
                env = None
            elif isinstance(raw_env, dict) and all(
                isinstance(key, str) and isinstance(item, str)
                for key, item in raw_env.items()
            ):
                env = dict(raw_env)
            else:
                return None
            return command, args, env
    return None


def _json_mapping(output: str) -> dict[str, Any] | None:
    stripped = output.strip()
    if not stripped.startswith("{"):
        return None
    try:
        value = strict_json_loads(stripped)
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _claude_explicitly_disabled(output: str) -> bool:
    mapped = _json_mapping(output)
    if _mapping_explicitly_disabled(mapped):
        return True
    return any(
        re.search(pattern, output) is not None
        for pattern in (
            r"(?im)^\s*Enabled:\s*false\s*$",
            r"(?im)^\s*Disabled:\s*true\s*$",
            r"(?im)^\s*Status:\s*(?:[^\r\n]*\b)?disabled\b[^\r\n]*$",
        )
    )


def _claude_reports_named_server(output: str, name: str) -> bool:
    mapped = _json_mapping(output)
    if mapped is not None:
        if name in mapped and isinstance(mapped[name], dict):
            return True
        for candidate in _registration_mappings(mapped):
            if candidate.get("name") == name:
                return True
    escaped = re.escape(name)
    return any(
        re.search(pattern, output) is not None
        for pattern in (
            rf"(?im)^\s*['\"]?{escaped}['\"]?\s*:\s*$",
            rf"(?im)^\s*(?:Name|Server):\s*['\"]?{escaped}['\"]?\s*$",
        )
    )


def _claude_user_scope(output: str) -> bool:
    mapped = _json_mapping(output)
    for candidate in _registration_mappings(mapped):
        scope = candidate.get("scope")
        if isinstance(scope, str) and scope.casefold() == "user":
            return True
    return re.search(r"(?im)^\s*Scope:\s*User\b.*$", output) is not None


def _registration_read_only(
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    spec: LaunchSpec,
) -> bool:
    if registration is None:
        return False
    command, args, _env = registration
    return _recognized_poneglyph_launch(command, args, spec)


def _secure_target_env(
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    spec: LaunchSpec,
) -> dict[str, str] | None:
    if registration is None:
        return None
    command, args, raw_env = registration
    env = dict(raw_env or {})
    if not _read_only_launch(command, args, spec):
        return None
    if any(key.upper() not in _SAFE_RUNTIME_ENV for key in env):
        return None
    # Legacy 0.1.x keys make an otherwise exact target an upgrade candidate, so
    # Claude and Codex drop them like Kiro, agy, and OpenCode do.
    if any(key.upper() in _LEGACY_RUNTIME_ENV for key in env):
        return None
    if any(env.get(key) != value for key, value in spec.env.items()):
        return None
    return env


def _field_name(value: str) -> str:
    separated = re.sub(r"(?<!^)(?=[A-Z])", "_", value)
    return re.sub(r"[^a-z0-9]+", "_", separated.casefold()).strip("_")


def _legacy_mapping_is_baseline(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    for raw_key, item in value.items():
        key = _field_name(raw_key)
        if key in {"command", "args", "env"}:
            continue
        if key in {"transport", "server", "config"}:
            if isinstance(item, dict):
                if not _legacy_mapping_is_baseline(item):
                    return False
            elif key != "transport" or not (
                isinstance(item, str) and item.casefold() == "stdio"
            ):
                return False
            continue
        if key == "enabled":
            if item is not True:
                return False
            continue
        if key == "disabled":
            if item not in (None, False):
                return False
            continue
        if key == "disabled_reason":
            if item not in (None, ""):
                return False
            continue
        if key == "scope":
            if not isinstance(item, str) or item.casefold() != "user":
                return False
            continue
        if key in {"type", "transport_type"}:
            if not isinstance(item, str) or item.casefold() != "stdio":
                return False
            continue
        if key in {"name", "status", "config_location"}:
            if not isinstance(item, str):
                return False
            continue
        if key == "env_vars":
            if item not in (None, [], {}):
                return False
            continue
        if item is not None:
            return False
    return True


def _legacy_has_cwd(client: str, output: str, payload: Any) -> bool:
    if client == "claude" and payload is None:
        return re.search(
            r"(?im)^\s*(?:cwd|working[ _-]*directory):\s*\S", output
        ) is not None
    for candidate in _registration_mappings(payload):
        for raw_key, item in candidate.items():
            if _field_name(raw_key) in {"cwd", "working_directory"} and item not in (
                None,
                "",
            ):
                return True
    return False


def _legacy_environment_supported(
    env: dict[str, str] | None, spec: LaunchSpec
) -> bool:
    for key, value in (env or {}).items():
        if key.upper() in _SAFE_RUNTIME_ENV | {"PYTHONPATH", "PYTHONHOME"}:
            continue
        if key in spec.env and spec.env[key] == value:
            continue
        return False
    return True


def _relative_custom_root(env: dict[str, str] | None) -> bool:
    for key, value in (env or {}).items():
        # Legacy brain roots are dropped on replacement, so only skill roots count.
        if key.upper() != "PONEGLYPH_SKILL_ROOT":
            continue
        for root in value.split(os.pathsep):
            if root and not Path(root).is_absolute():
                return True
    return False


def _claude_root() -> Path:
    return _config_home("CLAUDE_CONFIG_DIR", ".claude")


def _claude_registration_path() -> Path:
    configured = _configured_absolute_path("CLAUDE_CONFIG_DIR")
    if configured is not None:
        return configured / ".claude.json"
    return _user_home() / ".claude.json"


def _claude_authoritative_entry(name: str) -> dict[str, Any] | None:
    path = _claude_registration_path()
    original = _read_regular_file(path)
    if original is None:
        return None
    try:
        config = strict_json_loads(_decode_utf8(original, path))
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(
            f"Claude user registration contains malformed JSON: {path}"
        ) from error
    if not isinstance(config, dict):
        raise SetupConflict(
            f"Claude user registration must contain a JSON object: {path}"
        )
    servers = config.get("mcpServers", {})
    if not isinstance(servers, dict):
        raise SetupConflict(
            f"Claude user registration mcpServers must be an object: {path}"
        )
    if name not in servers:
        return None
    entry = servers[name]
    if not isinstance(entry, dict):
        raise SetupConflict(
            f"Claude user registration mcpServers.{name} must be an object: {path}"
        )
    return entry


def _strict_claude_registration(
    entry: dict[str, Any] | None,
) -> tuple[str, list[str], dict[str, str] | None] | None:
    if entry is None or entry.get("type") != "stdio":
        return None
    command = entry.get("command")
    args = entry.get("args")
    env = entry.get("env")
    if (
        not isinstance(command, str)
        or not isinstance(args, list)
        or not all(isinstance(item, str) for item in args)
        or not isinstance(env, dict)
        or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in env.items()
        )
    ):
        return None
    return command, list(args), dict(env)


def _registration_digest(entry: dict[str, Any]) -> str:
    encoded = json.dumps(
        entry,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _migration_journal_path(client: str) -> Path:
    if client == "claude":
        root = _claude_root()
    elif client == "codex":
        root = _config_home("CODEX_HOME", ".codex")
    else:
        raise SetupError(f"unsupported migration journal client: {client}")
    return root / ".poneglyph" / _MIGRATION_JOURNAL_NAME


def _migration_env_valid(env: Any, spec: LaunchSpec) -> bool:
    if not isinstance(env, dict):
        return False
    normalized: set[str] = set()
    for key, value in env.items():
        if not isinstance(key, str) or not isinstance(value, str):
            return False
        canonical = key.upper()
        if canonical not in _SAFE_RUNTIME_ENV or canonical in normalized:
            return False
        normalized.add(canonical)
    return all(env.get(key) == value for key, value in spec.env.items())


def _target_registration_digest(spec: LaunchSpec, env: dict[str, str]) -> str:
    return _registration_digest(
        {"command": spec.command, "args": list(spec.args), "env": dict(env)}
    )


def _migration_journal_content(
    client: str,
    operation: str,
    phase: str,
    env: dict[str, str],
    source_sha256: str,
    target_sha256: str,
) -> bytes:
    source_name = "brain" if operation == "brain-cleanup" else "poneglyph"
    record: dict[str, Any] = {
        "version": _MIGRATION_JOURNAL_VERSION,
        "client": client,
        "operation": operation,
        "phase": phase,
        "source_name": source_name,
        "source_registration_sha256": source_sha256,
        "target_name": _MIGRATION_TARGET_NAME,
        "target_registration_sha256": target_sha256,
        "target_env": dict(env),
    }
    canonical = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    record["payload_sha256"] = hashlib.sha256(canonical).hexdigest()
    return (
        json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    ).encode("ascii")


def _load_migration_journal(
    client: str, spec: LaunchSpec
) -> _MigrationJournal | None:
    path = _migration_journal_path(client)
    content = _read_regular_file(path)
    if content is None:
        return None
    try:
        value = strict_json_loads(_decode_utf8(content, path))
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(
            f"malformed Poneglyph migration journal; preserving it: {path}"
        ) from error
    expected_fields = {
        "version",
        "client",
        "operation",
        "phase",
        "source_name",
        "source_registration_sha256",
        "target_name",
        "target_registration_sha256",
        "target_env",
        "payload_sha256",
    }
    if not isinstance(value, dict) or set(value) != expected_fields:
        raise SetupConflict(
            f"malformed Poneglyph migration journal; preserving it: {path}"
        )
    legacy_env = value.get("target_env")
    if isinstance(legacy_env, dict):
        legacy_keys = sorted(
            key
            for key in legacy_env
            if isinstance(key, str) and key.upper() in _LEGACY_RUNTIME_ENV
        )
        if legacy_keys:
            # Written before 0.2.1 dropped the 0.1.x brain settings. Resuming it
            # would re-add them, so stop before any client call; setup never
            # deletes the journal itself.
            raise SetupConflict(
                f"legacy Poneglyph migration journal targets 0.1.x env "
                f"{', '.join(legacy_keys)}; setup will not resume it. Check the "
                f"{client} MCP registrations 'poneglyph' and 'brain', then remove "
                f"the journal and run setup again: {path}"
            )
    operation = value.get("operation")
    phase = value.get("phase")
    source_sha256 = value.get("source_registration_sha256")
    target_sha256 = value.get("target_registration_sha256")
    payload_sha256 = value.get("payload_sha256")
    env = value.get("target_env")
    expected_source = (
        "brain" if operation == "brain-cleanup" else "poneglyph"
    )
    if (
        type(value.get("version")) is not int
        or value["version"] != _MIGRATION_JOURNAL_VERSION
        or value.get("client") != client
        or operation not in _MIGRATION_OPERATIONS
        or phase not in _MIGRATION_PHASES
        or value.get("source_name") != expected_source
        or value.get("target_name") != _MIGRATION_TARGET_NAME
        or not _migration_env_valid(env, spec)
        or not isinstance(source_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", source_sha256) is None
        or not isinstance(target_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", target_sha256) is None
        or target_sha256 != _target_registration_digest(spec, env)
        or not isinstance(payload_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", payload_sha256) is None
    ):
        raise SetupConflict(
            f"stale or malformed Poneglyph migration journal; preserving it: {path}"
        )
    unsigned = dict(value)
    del unsigned["payload_sha256"]
    canonical = json.dumps(
        unsigned,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    if hashlib.sha256(canonical).hexdigest() != payload_sha256:
        raise SetupConflict(
            f"malformed Poneglyph migration journal; preserving it: {path}"
        )
    return _MigrationJournal(
        path,
        content,
        operation,
        phase,
        dict(env),
        source_sha256,
        target_sha256,
    )


def _write_migration_journal(
    client: str,
    spec: LaunchSpec,
    operation: str,
    env: dict[str, str],
    source_sha256: str,
) -> _MigrationJournal:
    if operation not in _MIGRATION_OPERATIONS:
        raise SetupError(f"unsupported migration operation: {operation}")
    if not _migration_env_valid(env, spec):
        raise SetupConflict("refusing to journal an unsafe migration environment")
    target_sha256 = _target_registration_digest(spec, env)
    path = _migration_journal_path(client)
    content = _migration_journal_content(
        client,
        operation,
        "authorized",
        env,
        source_sha256,
        target_sha256,
    )
    existing = _load_migration_journal(client, spec)
    if existing is not None:
        if existing.content != content:
            raise SetupConflict(
                f"existing Poneglyph migration journal is incompatible; preserving it: {path}"
            )
        return existing
    _atomic_write(_FilePlan(path, None, content))
    return _MigrationJournal(
        path,
        content,
        operation,
        "authorized",
        dict(env),
        source_sha256,
        target_sha256,
    )


def _advance_migration_journal(
    client: str, journal: _MigrationJournal, phase: str
) -> _MigrationJournal:
    if phase not in _MIGRATION_PHASES:
        raise SetupError(f"unsupported migration phase: {phase}")
    if journal.phase == phase:
        return journal
    content = _migration_journal_content(
        client,
        journal.operation,
        phase,
        journal.env,
        journal.source_sha256,
        journal.target_sha256,
    )
    _atomic_write(_FilePlan(journal.path, journal.content, content))
    return _MigrationJournal(
        journal.path,
        content,
        journal.operation,
        phase,
        dict(journal.env),
        journal.source_sha256,
        journal.target_sha256,
    )


def _clear_migration_journal(journal: _MigrationJournal) -> None:
    _atomic_delete(journal.path, journal.content)


def _legacy_candidate_decision(
    client: str,
    name: str,
    output: str,
    payload: dict[str, Any] | None,
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    spec: LaunchSpec,
    *,
    explicitly_disabled: bool,
) -> _LegacyDecision:
    if explicitly_disabled or not _registration_read_only(registration, spec):
        return _LegacyDecision(
            dict(spec.env),
            False,
            f"preserved legacy '{name}' because it is not an unambiguous enabled read-only Poneglyph registration",
        )

    legacy_env = registration[2] if registration is not None else None
    migrated_env = _migrated_env(spec, legacy_env)
    has_cwd = _legacy_has_cwd(client, output, payload)
    relative_root = _relative_custom_root(legacy_env)
    baseline = _legacy_mapping_is_baseline(payload)
    if (
        has_cwd
        or relative_root
        or not baseline
        or not _legacy_environment_supported(legacy_env, spec)
    ):
        return _LegacyDecision(
            dict(spec.env),
            False,
            f"preserved legacy '{name}' because its execution metadata cannot be migrated losslessly by official mcp add",
        )
    return _LegacyDecision(migrated_env, True, None)


def _brain_removal_note(
    client_label: str,
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    spec: LaunchSpec,
    env: dict[str, str],
) -> str:
    """Describe removing a legacy 'brain' server in favor of 'poneglyph'."""

    label = f"{client_label} MCP server 'brain'"
    note = _BRAIN_MOVE_NOTE.format(
        label=label, target=f"{client_label} MCP server 'poneglyph'"
    )
    if registration is None:
        return note
    command, args, old_env = registration
    return _join_notes(
        note, _replacement_note(label, command, args, old_env, spec, env)
    ) or note


def _legacy_decision(
    client: str, executable: str, spec: LaunchSpec
) -> _LegacyDecision:
    command = [executable, "mcp", "get", "brain"]
    if client == "codex":
        command.append("--json")
    result = _run_client_process(client, command)
    missing = _missing_registration(result, client=client, name="brain")

    if client == "claude":
        entry = _claude_authoritative_entry("brain")
        if missing:
            if entry is not None:
                raise SetupConflict(
                    "Claude CLI and authoritative user registration disagree about 'brain'"
                )
            return _LegacyDecision(dict(spec.env), False, None)
        if result.returncode != 0:
            raise SetupError("claude mcp get brain failed")
        if (
            not _claude_reports_named_server(result.stdout, "brain")
            or not _claude_user_scope(result.stdout)
            or entry is None
        ):
            return _LegacyDecision(
                dict(spec.env),
                False,
                "preserved legacy 'brain' because its authoritative user-scope registration could not be proven",
            )
        decision = _legacy_candidate_decision(
            client,
            "brain",
            result.stdout,
            entry,
            _strict_claude_registration(entry),
            spec,
            explicitly_disabled=(
                _mapping_explicitly_disabled(entry)
                or _claude_explicitly_disabled(result.stdout)
            ),
        )
        if not decision.remove:
            return decision
        return _LegacyDecision(
            decision.env,
            True,
            _brain_removal_note(
                "Claude", _strict_claude_registration(entry), spec, decision.env
            ),
            _registration_digest(entry),
        )

    if missing:
        return _LegacyDecision(dict(spec.env), False, None)
    if result.returncode != 0:
        raise SetupError("codex mcp get brain failed")
    try:
        parsed_payload = strict_json_loads(result.stdout)
    except (TypeError, ValueError):
        parsed_payload = None
    payload = parsed_payload if isinstance(parsed_payload, dict) else None
    decision = _legacy_candidate_decision(
        client,
        "brain",
        result.stdout,
        payload,
        _registration_from_mapping(payload),
        spec,
        explicitly_disabled=_mapping_explicitly_disabled(payload),
    )
    if not decision.remove or payload is None:
        return decision
    return _LegacyDecision(
        decision.env,
        True,
        _brain_removal_note(
            "Codex", _registration_from_mapping(payload), spec, decision.env
        ),
        _registration_digest(payload),
    )


def _claude_plan() -> _FilePlan:
    return _managed_block_plan(_claude_root() / "CLAUDE.md")


def _claude_receipt_content(spec: LaunchSpec, registration_digest: str) -> bytes:
    launch = json.dumps(
        spec.registration(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")
    receipt = {
        "version": _CLAUDE_RECEIPT_VERSION,
        "launch_spec_sha256": hashlib.sha256(launch).hexdigest(),
        "registration_sha256": registration_digest,
    }
    return (
        json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False)
        + "\n"
    ).encode("ascii")


def _claude_receipt_plan(
    spec: LaunchSpec, registration_digest: str
) -> _FilePlan:
    path = _claude_root() / ".poneglyph" / _CLAUDE_RECEIPT_NAME
    _safe_directory(path.parent, create=False)
    return _FilePlan(
        path,
        _read_regular_file(path),
        _claude_receipt_content(spec, registration_digest),
    )


def _codex_plan() -> _FilePlan:
    root = _config_home("CODEX_HOME", ".codex")
    override = root / "AGENTS.override.md"
    if _read_regular_file(override) is not None:
        target = override
    else:
        target = root / "AGENTS.md"
    return _managed_block_plan(target)


def _configure_kiro(
    spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    notes: list[str] = []
    config_plan, steering_plan = _kiro_plan(spec, notes)
    changed = config_plan.changed or steering_plan.changed
    if not dry_run:
        _atomic_write(config_plan)
        _atomic_write(steering_plan)
    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, config_plan.path, _join_notes(*notes)


def _gemini_home() -> Path:
    return _config_home("GEMINI_HOME", ".gemini")


def _find_agy() -> str | None:
    """Return the agy binary, or the Gemini home when only the app config exists."""

    agy = shutil.which("agy")
    if agy is not None:
        return agy
    home = _gemini_home()
    # A bare ~/.gemini directory also belongs to Gemini CLI. Only the
    # Antigravity CLI or IDE directories mean this host is installed.
    if (home / "antigravity-cli").is_dir() or (home / "antigravity").is_dir():
        return str(home)
    return None


def _agy_config_root() -> Path:
    return _gemini_home() / "config"


def _agy_cli_root() -> Path:
    return _gemini_home() / "antigravity-cli"


def _agy_mcp_path() -> Path:
    return _agy_config_root() / "mcp_config.json"


def _agy_read_servers(path: Path) -> tuple[bytes | None, dict[str, Any], dict[str, Any]]:
    original = _read_regular_file(path)
    if original is None:
        config: Any = {}
    else:
        try:
            config = strict_json_loads(_decode_utf8(original, path))
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupConflict(
                f"config target contains malformed JSON: {path}"
            ) from error
    if not isinstance(config, dict):
        raise SetupConflict(f"config target must contain a JSON object: {path}")
    servers = config.get("mcpServers")
    if servers is None:
        servers = {}
    if not isinstance(servers, dict):
        raise SetupConflict(f"mcpServers must be a JSON object: {path}")
    return original, config, servers


def _agy_plan(
    spec: LaunchSpec, notes: list[str] | None = None
) -> tuple[_FilePlan, _FilePlan]:
    """Global MCP for CLI, IDE, and 2.0, plus the always-on GEMINI.md rule."""
    config_path = _agy_mcp_path()
    rules_path = _gemini_home() / "GEMINI.md"
    original, config, servers = _agy_read_servers(config_path)
    updated_servers = dict(servers)
    if "poneglyph" in servers:
        migrated_target = _kiro_migrated_registration(
            spec, servers["poneglyph"], notes
        )
        if migrated_target is None:
            raise SetupConflict(
                f"existing mcpServers.poneglyph is incompatible; preserving it: {config_path}"
            )
        updated_servers["poneglyph"] = migrated_target
    else:
        brain_notes: list[str] = []
        migrated_legacy = _kiro_migrated_registration(
            spec, servers.get("brain"), brain_notes, "mcpServers.brain"
        )
        if migrated_legacy is None:
            updated_servers["poneglyph"] = spec.registration()
        else:
            updated_servers["poneglyph"] = migrated_legacy
            updated_servers.pop("brain", None)
            if notes is not None:
                notes.append(
                    _BRAIN_MOVE_NOTE.format(
                        label="mcpServers.brain", target="mcpServers.poneglyph"
                    )
                )
                notes.extend(brain_notes)
    updated_config = dict(config)
    updated_config["mcpServers"] = updated_servers
    if updated_config == config and original is not None:
        config_content = original
    else:
        config_content = (
            json.dumps(updated_config, indent=2, ensure_ascii=False, allow_nan=False)
            + "\n"
        ).encode("utf-8")
    return (
        _FilePlan(config_path, original, config_content),
        _managed_block_plan(rules_path),
    )


def _configure_agy(
    spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    notes: list[str] = []
    config_plan, rules_plan = _agy_plan(spec, notes)
    changed = config_plan.changed or rules_plan.changed
    if not dry_run:
        _atomic_write(config_plan)
        _atomic_write(rules_plan)
    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, config_plan.path, _join_notes(*notes)


def _configure_opencode(
    spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    notes: list[str] = []
    config_plan, instructions_plan = _opencode_plan(spec, notes)
    changed = config_plan.changed or instructions_plan.changed
    if not dry_run:
        _atomic_write(config_plan)
        _atomic_write(instructions_plan)
    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, config_plan.path, _join_notes(*notes)


def _target_registration_exact(
    client: str,
    output: str,
    payload: dict[str, Any] | None,
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    spec: LaunchSpec,
    env: dict[str, str],
) -> bool:
    expected_spec = LaunchSpec(spec.command, spec.args, dict(env))
    if (
        payload is None
        or _mapping_explicitly_disabled(payload)
        or not _legacy_mapping_is_baseline(payload)
        or _legacy_has_cwd(client, output, payload)
        or _secure_target_env(registration, expected_spec) != env
        or registration is None
    ):
        return False
    command, args, actual_env = registration
    actual_digest = _registration_digest(
        {"command": command, "args": args, "env": dict(actual_env or {})}
    )
    return actual_digest == _target_registration_digest(spec, env)


def _journal_source_matches(
    journal: _MigrationJournal, decision: _LegacyDecision
) -> bool:
    return (
        decision.remove
        and decision.source_sha256 is not None
        and decision.source_sha256 == journal.source_sha256
        and decision.env == journal.env
    )


def _verified_claude_target(
    executable: str, spec: LaunchSpec, env: dict[str, str]
) -> dict[str, Any]:
    result = _run_client_process(
        "claude", (executable, "mcp", "get", "poneglyph")
    )
    entry = _claude_authoritative_entry("poneglyph")
    if (
        result.returncode != 0
        or not _claude_reports_named_server(result.stdout, "poneglyph")
        or not _claude_user_scope(result.stdout)
        or entry is None
        or not _target_registration_exact(
            "claude",
            result.stdout,
            entry,
            _strict_claude_registration(entry),
            spec,
            env,
        )
    ):
        raise SetupConflict(
            "Claude authoritative user registration does not exactly match the intended secure target"
        )
    return entry


def _verified_codex_target(
    executable: str, spec: LaunchSpec, env: dict[str, str]
) -> dict[str, Any]:
    result = _run_client_process(
        "codex", (executable, "mcp", "get", "poneglyph", "--json")
    )
    try:
        parsed = strict_json_loads(result.stdout)
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(
            "Codex did not return the intended secure target"
        ) from error
    payload = parsed if isinstance(parsed, dict) else None
    if (
        result.returncode != 0
        or payload is None
        or not _target_registration_exact(
            "codex",
            result.stdout,
            payload,
            _registration_from_mapping(payload),
            spec,
            env,
        )
    ):
        raise SetupConflict(
            "Codex registration does not exactly match the intended secure target"
        )
    return payload


def _configure_claude_once(
    executable: str, spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    instruction_plan = _claude_plan()
    journal = _load_migration_journal("claude", spec)
    get_result = _run_client_process(
        "claude", (executable, "mcp", "get", "poneglyph")
    )
    target_was_missing = _missing_registration(
        get_result, client="claude", name="poneglyph"
    )
    entry = _claude_authoritative_entry("poneglyph")
    add_target = False
    upgrade_target = False
    upgrade_source_sha256: str | None = None
    replacement_note: str | None = None

    if target_was_missing:
        if journal is not None and journal.phase == "target-added":
            raise SetupConflict(
                "Claude target disappeared after the journal recorded its creation; preserving the journal"
            )
        if entry is not None:
            raise SetupConflict(
                "Claude CLI and authoritative user registration disagree about 'poneglyph'"
            )
        target_env = dict(journal.env if journal is not None else spec.env)
        add_target = True
    else:
        if get_result.returncode != 0:
            raise SetupError("claude mcp get failed")
        if (
            not _claude_reports_named_server(get_result.stdout, "poneglyph")
            or not _claude_user_scope(get_result.stdout)
            or entry is None
        ):
            raise SetupConflict(
                "could not authoritatively verify existing Claude MCP server 'poneglyph'; preserving it"
            )
        if (
            _mapping_explicitly_disabled(entry)
            or _claude_explicitly_disabled(get_result.stdout)
        ):
            raise SetupConflict(
                "existing Claude MCP server 'poneglyph' is disabled; preserving it"
            )
        registration = _strict_claude_registration(entry)
        if journal is not None and _target_registration_exact(
            "claude",
            get_result.stdout,
            entry,
            registration,
            spec,
            journal.env,
        ):
            target_env = dict(journal.env)
        else:
            target_decision = _legacy_candidate_decision(
                "claude",
                "poneglyph",
                get_result.stdout,
                entry,
                registration,
                spec,
                explicitly_disabled=False,
            )
            if journal is None and _target_registration_exact(
                "claude",
                get_result.stdout,
                entry,
                registration,
                spec,
                dict(_secure_target_env(registration, spec) or {}),
            ):
                target_env = dict(_secure_target_env(registration, spec) or {})
            elif (
                journal is None
                and target_decision.remove
                and _target_registration_exact(
                    "claude",
                    get_result.stdout,
                    entry,
                    registration,
                    spec,
                    target_decision.env,
                )
            ):
                target_env = dict(target_decision.env)
            elif target_decision.remove:
                upgrade_source_sha256 = _registration_digest(entry)
                if registration is not None:
                    replacement_note = _replacement_note(
                        "Claude MCP server 'poneglyph'",
                        registration[0],
                        registration[1],
                        registration[2],
                        spec,
                        target_decision.env,
                    )
                if journal is not None:
                    if (
                        journal.operation != "target-upgrade"
                        or journal.phase != "authorized"
                        or journal.source_sha256 != upgrade_source_sha256
                        or journal.env != target_decision.env
                    ):
                        raise SetupConflict(
                            "existing Claude MCP server 'poneglyph' conflicts with the migration journal; preserving both"
                        )
                    target_env = dict(journal.env)
                else:
                    target_env = dict(target_decision.env)
                upgrade_target = True
            else:
                raise SetupConflict(
                    "existing Claude MCP server 'poneglyph' is incompatible; preserving it"
                )

    legacy = _legacy_decision("claude", executable, spec)
    fresh_cleanup = (
        journal is None
        and target_was_missing
        and not upgrade_target
        and legacy.remove
        and legacy.source_sha256 is not None
    )
    if fresh_cleanup:
        target_env = dict(legacy.env)

    if journal is not None and journal.operation == "brain-cleanup":
        if legacy.source_sha256 is None:
            if target_was_missing:
                raise SetupConflict(
                    "legacy 'brain' disappeared before its authorized replacement target was created"
                )
        elif not _journal_source_matches(journal, legacy):
            raise SetupConflict(
                "legacy 'brain' conflicts with the cleanup journal; preserving both"
            )

    cleanup_authorized = fresh_cleanup or (
        journal is not None and journal.operation == "brain-cleanup"
    )
    note = legacy.note
    if legacy.remove and not cleanup_authorized:
        note = (
            "preserved legacy 'brain' because no setup-owned cleanup authorization "
            "predates the existing target"
        )

    receipt_plan: _FilePlan | None = None
    if entry is not None and not upgrade_target:
        receipt_spec = LaunchSpec(spec.command, spec.args, dict(target_env))
        receipt_plan = _claude_receipt_plan(
            receipt_spec, _registration_digest(entry)
        )
    changed = (
        add_target
        or upgrade_target
        or cleanup_authorized
        or journal is not None
        or instruction_plan.changed
        or (receipt_plan is not None and receipt_plan.changed)
    )

    if not dry_run:
        active_journal = journal
        if upgrade_target:
            if upgrade_source_sha256 is None:
                raise SetupError("Claude target upgrade was not fully proven")
            if active_journal is None:
                active_journal = _write_migration_journal(
                    "claude",
                    spec,
                    "target-upgrade",
                    target_env,
                    upgrade_source_sha256,
                )
            current_result = _run_client_process(
                "claude", (executable, "mcp", "get", "poneglyph")
            )
            current = _claude_authoritative_entry("poneglyph")
            if (
                current_result.returncode != 0
                or not _claude_reports_named_server(
                    current_result.stdout, "poneglyph"
                )
                or not _claude_user_scope(current_result.stdout)
                or current is None
                or _registration_digest(current)
                != active_journal.source_sha256
            ):
                raise SetupConflict(
                    "Claude user registration changed before target upgrade"
                )
            remove_result = _run_client_process(
                "claude",
                (executable, "mcp", "remove", "--scope", "user", "poneglyph"),
            )
            if remove_result.returncode != 0:
                raise SetupError("claude mcp remove poneglyph failed")
            if _claude_authoritative_entry("poneglyph") is not None:
                raise SetupError("Claude did not remove the old 'poneglyph' registration")
            add_target = True

        if fresh_cleanup:
            if legacy.source_sha256 is None:
                raise SetupError("Claude brain cleanup was not fully proven")
            if active_journal is not None:
                raise SetupConflict(
                    "another migration journal prevents brain cleanup authorization"
                )
            active_journal = _write_migration_journal(
                "claude",
                spec,
                "brain-cleanup",
                target_env,
                legacy.source_sha256,
            )
            current_legacy = _legacy_decision("claude", executable, spec)
            if not _journal_source_matches(active_journal, current_legacy):
                raise SetupConflict(
                    "legacy 'brain' changed before replacement target creation; preserving it"
                )

        if add_target:
            command = [
                executable,
                "mcp",
                "add",
                "--scope",
                "user",
                "poneglyph",
            ]
            for key, value in target_env.items():
                command.extend(("--env", f"{key}={value}"))
            command.extend(("--", spec.command, *spec.args))
            add_result = _run_client_process("claude", command)
            if add_result.returncode != 0:
                raise SetupError("claude mcp add failed")

        entry = _verified_claude_target(executable, spec, target_env)
        if active_journal is not None:
            if (
                active_journal.target_sha256
                != _target_registration_digest(spec, target_env)
            ):
                raise SetupConflict(
                    "Claude target conflicts with the migration journal"
                )
            active_journal = _advance_migration_journal(
                "claude", active_journal, "target-added"
            )

        expected_spec = LaunchSpec(spec.command, spec.args, dict(target_env))
        receipt_plan = _claude_receipt_plan(
            expected_spec, _registration_digest(entry)
        )
        _atomic_write(receipt_plan)
        current_entry = _claude_authoritative_entry("poneglyph")
        if current_entry is None or _registration_digest(
            current_entry
        ) != _registration_digest(entry):
            raise SetupConflict(
                "Claude user registration changed while recording setup state"
            )

        if active_journal is not None and active_journal.operation == "brain-cleanup":
            _verified_claude_target(executable, spec, active_journal.env)
            current_legacy = _legacy_decision("claude", executable, spec)
            if current_legacy.source_sha256 is not None:
                if not _journal_source_matches(active_journal, current_legacy):
                    raise SetupConflict(
                        "legacy 'brain' changed before cleanup; preserving it"
                    )
                remove_result = _run_client_process(
                    "claude",
                    (executable, "mcp", "remove", "--scope", "user", "brain"),
                )
                if remove_result.returncode != 0 and not _missing_registration(
                    remove_result, client="claude", name="brain"
                ):
                    raise SetupError("claude mcp remove brain failed")
            removed_legacy = _legacy_decision("claude", executable, spec)
            if removed_legacy.source_sha256 is not None:
                raise SetupError("Claude did not remove the legacy 'brain' registration")
            _clear_migration_journal(active_journal)
        elif active_journal is not None:
            _clear_migration_journal(active_journal)
        _atomic_write(instruction_plan)

    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, instruction_plan.path, _join_notes(replacement_note, note)


def _configure_claude(
    executable: str, spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    if dry_run:
        return _configure_claude_once(executable, spec, dry_run=True)
    lock_root = _claude_root() / ".poneglyph" / "operations"
    with _exclusive_setup_lock(lock_root):
        return _configure_claude_once(executable, spec, dry_run=False)


def _configure_codex_once(
    executable: str, spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    instruction_plan = _codex_plan()
    journal = _load_migration_journal("codex", spec)
    get_result = _run_client_process(
        "codex", (executable, "mcp", "get", "poneglyph", "--json")
    )
    target_was_missing = _missing_registration(
        get_result, client="codex", name="poneglyph"
    )
    add_target = False
    upgrade_target = False
    payload: dict[str, Any] | None = None
    upgrade_source_sha256: str | None = None
    replacement_note: str | None = None

    if target_was_missing:
        if journal is not None and journal.phase == "target-added":
            raise SetupConflict(
                "Codex target disappeared after the journal recorded its creation; preserving the journal"
            )
        target_env = dict(journal.env if journal is not None else spec.env)
        add_target = True
    else:
        if get_result.returncode != 0:
            raise SetupError("codex mcp get failed")
        try:
            parsed_payload = strict_json_loads(get_result.stdout)
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupConflict(
                "could not verify existing Codex MCP server 'poneglyph'; preserving it"
            ) from error
        payload = parsed_payload if isinstance(parsed_payload, dict) else None
        if payload is None:
            raise SetupConflict(
                "could not verify existing Codex MCP server 'poneglyph'; preserving it"
            )
        if _mapping_explicitly_disabled(payload):
            raise SetupConflict(
                "existing Codex MCP server 'poneglyph' is disabled; preserving it"
            )
        registration = _registration_from_mapping(payload)
        if journal is not None and _target_registration_exact(
            "codex",
            get_result.stdout,
            payload,
            registration,
            spec,
            journal.env,
        ):
            target_env = dict(journal.env)
        else:
            target_decision = _legacy_candidate_decision(
                "codex",
                "poneglyph",
                get_result.stdout,
                payload,
                registration,
                spec,
                explicitly_disabled=False,
            )
            if journal is None and _target_registration_exact(
                "codex",
                get_result.stdout,
                payload,
                registration,
                spec,
                dict(_secure_target_env(registration, spec) or {}),
            ):
                target_env = dict(_secure_target_env(registration, spec) or {})
            elif (
                journal is None
                and target_decision.remove
                and _target_registration_exact(
                    "codex",
                    get_result.stdout,
                    payload,
                    registration,
                    spec,
                    target_decision.env,
                )
            ):
                target_env = dict(target_decision.env)
            elif target_decision.remove:
                upgrade_source_sha256 = _registration_digest(payload)
                if registration is not None:
                    replacement_note = _replacement_note(
                        "Codex MCP server 'poneglyph'",
                        registration[0],
                        registration[1],
                        registration[2],
                        spec,
                        target_decision.env,
                    )
                if journal is not None:
                    if (
                        journal.operation != "target-upgrade"
                        or journal.phase != "authorized"
                        or journal.source_sha256 != upgrade_source_sha256
                        or journal.env != target_decision.env
                    ):
                        raise SetupConflict(
                            "existing Codex MCP server 'poneglyph' conflicts with the migration journal; preserving both"
                        )
                    target_env = dict(journal.env)
                else:
                    target_env = dict(target_decision.env)
                upgrade_target = True
            else:
                raise SetupConflict(
                    "existing Codex MCP server 'poneglyph' is incompatible; preserving it"
                )

    legacy = _legacy_decision("codex", executable, spec)
    fresh_cleanup = (
        journal is None
        and target_was_missing
        and not upgrade_target
        and legacy.remove
        and legacy.source_sha256 is not None
    )
    if fresh_cleanup:
        target_env = dict(legacy.env)

    if journal is not None and journal.operation == "brain-cleanup":
        if legacy.source_sha256 is None:
            if target_was_missing:
                raise SetupConflict(
                    "legacy 'brain' disappeared before its authorized replacement target was created"
                )
        elif not _journal_source_matches(journal, legacy):
            raise SetupConflict(
                "legacy 'brain' conflicts with the cleanup journal; preserving both"
            )

    cleanup_authorized = fresh_cleanup or (
        journal is not None and journal.operation == "brain-cleanup"
    )
    note = legacy.note
    if legacy.remove and not cleanup_authorized:
        note = (
            "preserved legacy 'brain' because no setup-owned cleanup authorization "
            "predates the existing target"
        )
    changed = (
        add_target
        or upgrade_target
        or cleanup_authorized
        or journal is not None
        or instruction_plan.changed
    )

    if not dry_run:
        active_journal = journal
        if upgrade_target:
            if upgrade_source_sha256 is None:
                raise SetupError("Codex target upgrade was not fully proven")
            if active_journal is None:
                active_journal = _write_migration_journal(
                    "codex",
                    spec,
                    "target-upgrade",
                    target_env,
                    upgrade_source_sha256,
                )
            current_result = _run_client_process(
                "codex", (executable, "mcp", "get", "poneglyph", "--json")
            )
            try:
                current_payload = strict_json_loads(current_result.stdout)
            except (TypeError, ValueError, RecursionError) as error:
                raise SetupConflict("Codex target changed before upgrade") from error
            if (
                current_result.returncode != 0
                or not isinstance(current_payload, dict)
                or _registration_digest(current_payload)
                != active_journal.source_sha256
            ):
                raise SetupConflict("Codex target changed before upgrade")
            remove_result = _run_client_process(
                "codex", (executable, "mcp", "remove", "poneglyph")
            )
            if remove_result.returncode != 0:
                raise SetupError("codex mcp remove poneglyph failed")
            removed_target = _run_client_process(
                "codex", (executable, "mcp", "get", "poneglyph", "--json")
            )
            if not _missing_registration(
                removed_target, client="codex", name="poneglyph"
            ):
                raise SetupError("Codex did not remove the old 'poneglyph' registration")
            add_target = True

        if fresh_cleanup:
            if legacy.source_sha256 is None:
                raise SetupError("Codex brain cleanup was not fully proven")
            if active_journal is not None:
                raise SetupConflict(
                    "another migration journal prevents brain cleanup authorization"
                )
            active_journal = _write_migration_journal(
                "codex",
                spec,
                "brain-cleanup",
                target_env,
                legacy.source_sha256,
            )
            current_legacy = _legacy_decision("codex", executable, spec)
            if not _journal_source_matches(active_journal, current_legacy):
                raise SetupConflict(
                    "legacy 'brain' changed before replacement target creation; preserving it"
                )

        if add_target:
            command = [executable, "mcp", "add"]
            for key, value in target_env.items():
                command.extend(("--env", f"{key}={value}"))
            command.extend(("poneglyph", "--", spec.command, *spec.args))
            add_result = _run_client_process("codex", command)
            if add_result.returncode != 0:
                raise SetupError("codex mcp add failed")

        _verified_codex_target(executable, spec, target_env)
        if active_journal is not None:
            if (
                active_journal.target_sha256
                != _target_registration_digest(spec, target_env)
            ):
                raise SetupConflict("Codex target conflicts with the migration journal")
            active_journal = _advance_migration_journal(
                "codex", active_journal, "target-added"
            )

        if active_journal is not None and active_journal.operation == "brain-cleanup":
            _verified_codex_target(executable, spec, active_journal.env)
            current_legacy = _legacy_decision("codex", executable, spec)
            if current_legacy.source_sha256 is not None:
                if not _journal_source_matches(active_journal, current_legacy):
                    raise SetupConflict(
                        "legacy 'brain' changed before cleanup; preserving it"
                    )
                remove_result = _run_client_process(
                    "codex", (executable, "mcp", "remove", "brain")
                )
                if remove_result.returncode != 0 and not _missing_registration(
                    remove_result, client="codex", name="brain"
                ):
                    raise SetupError("codex mcp remove brain failed")
            removed_legacy = _legacy_decision("codex", executable, spec)
            if removed_legacy.source_sha256 is not None:
                raise SetupError("Codex did not remove the legacy 'brain' registration")
            _clear_migration_journal(active_journal)
        elif active_journal is not None:
            _clear_migration_journal(active_journal)
        _atomic_write(instruction_plan)

    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, instruction_plan.path, _join_notes(replacement_note, note)


def _configure_codex(
    executable: str, spec: LaunchSpec, *, dry_run: bool
) -> tuple[str, Path, str | None]:
    if dry_run:
        return _configure_codex_once(executable, spec, dry_run=True)
    lock_root = _config_home("CODEX_HOME", ".codex") / ".poneglyph" / "operations"
    with _exclusive_setup_lock(lock_root):
        return _configure_codex_once(executable, spec, dry_run=False)


def _written_by_installer(path: Path) -> bool:
    """Whether tools/install.py wrote this skill file and nobody changed it since."""
    from poneglyph import installer

    original = _read_regular_file(path)
    if original is None:
        return False
    try:
        manifest = installer.read_manifest(installer.program_dir()) or {}
    except installer.InstallError:
        return False
    digest = hashlib.sha256(original).hexdigest()
    return any(
        isinstance(entry, dict)
        and entry.get("sha256") == digest
        and _same_path(Path(str(entry.get("path"))), path)
        for entry in manifest.get("files", [])
    )


def _skill_file_plans(client: str) -> tuple[_FilePlan, ...]:
    """Upgrade the browser skill and retire only unchanged generated research assets."""
    if client == "kiro":
        roots = (_config_home("KIRO_HOME", ".kiro"),)
    elif client == "claude":
        roots = (_claude_root(),)
    elif client == "codex":
        roots = (_user_home() / ".agents",)
    elif client == "opencode":
        roots = (_opencode_root(),)
    elif client == "agy":
        # The CLI and the IDE/2.0 app load skills from different directories.
        # The CLI copy is first because setup reports file_plans[0].
        roots = (_agy_cli_root(), _agy_config_root())
    else:
        raise SetupError(f"unsupported client: {client}")
    plans: list[_FilePlan] = []
    for root in roots:
        skill = root / "skills" / "poneglyph" / "SKILL.md"
        if _written_by_installer(skill):
            # It explains the same steps with the installed program; the installer updates and removes it.
            current = _read_regular_file(skill)
            plans.append(_FilePlan(skill, current, current))
        else:
            plans.append(
                _owned_file_plan(
                    skill,
                    _COMMAND_SKILL,
                    previous_sha256=_PREVIOUS_COMMAND_SKILL_SHA256,
                )
            )
        plans.append(
            _retired_owned_file_plan(
                root / "skills" / "poneglyph-expand" / "SKILL.md",
                known_sha256=_PREVIOUS_EXPANSION_SKILL_SHA256,
            )
        )
    suffix = "json" if client == "kiro" else "md"
    for name, hashes in _RETIRED_AGENT_SHA256.get(client, {}).items():
        plans.append(
            _retired_owned_file_plan(
                roots[0] / "agents" / f"{name}.{suffix}",
                known_sha256=tuple(hashes),
            )
        )
    return tuple(plans)


def _managed_curation_spec(
    registration: tuple[str, list[str], dict[str, str] | None] | None,
    *,
    allow_publish: bool,
) -> LaunchSpec | None:
    """Recognize a current or historical setup-generated curation launch."""

    if registration is None:
        return None
    command, args, env = registration
    if (env or {}) != {}:
        return None
    base_spec = build_launch_spec()
    suffix = _isolated_bootstrap_suffix(command, args, base_spec)
    expected_length = 3 if allow_publish else 2
    if (
        suffix is None
        or len(suffix) != expected_length
        or suffix[0] != "--write-root"
        or (allow_publish and suffix[2] != "--allow-publish")
    ):
        return None
    raw_root = suffix[1]
    root = Path(raw_root)
    if (
        not root.is_absolute()
        or str(Path(os.path.normpath(str(root)))) != raw_root
    ):
        return None
    return _legacy_curation_launch_spec(root, allow_publish=allow_publish)


def _discover_setup_curation_spec(
    client: str,
    executable: str,
    *,
    name: str,
    allow_publish: bool,
) -> LaunchSpec | None:
    """Discover a removable curator/publisher from its exact registration."""

    if (name, allow_publish) not in {
        ("poneglyph-curator", False),
        ("poneglyph-publisher", True),
    }:
        raise SetupError(f"unsupported setup-managed curation profile: {name}")
    if client == "opencode":
        return None
    if client in {"kiro", "agy"}:
        path = (
            _agy_mcp_path()
            if client == "agy"
            else _config_home("KIRO_HOME", ".kiro") / "settings" / "mcp.json"
        )
        original = _read_regular_file(path)
        if original is None:
            return None
        try:
            config = strict_json_loads(_decode_utf8(original, path))
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupConflict(f"config target contains malformed JSON: {path}") from error
        if not isinstance(config, dict):
            raise SetupConflict(f"config target must contain a JSON object: {path}")
        servers = config.get("mcpServers", {})
        if not isinstance(servers, dict):
            raise SetupConflict(f"mcpServers must be a JSON object: {path}")
        if name not in servers:
            return None
        value = servers[name]
        spec = _managed_curation_spec(
            _registration_from_mapping(value), allow_publish=allow_publish
        )
        if (
            spec is None
            or not _legacy_mapping_is_baseline(value)
            or _legacy_has_cwd(client, "", value)
        ):
            raise SetupConflict(
                f"existing mcpServers.{name} is not a setup-managed profile; preserving it"
            )
        return spec

    command = [executable, "mcp", "get", name]
    if client == "codex":
        command.append("--json")
    result = _run_client_process(client, command)
    if _missing_registration(result, client=client, name=name):
        if client == "claude" and _claude_authoritative_entry(name) is not None:
            raise SetupConflict(
                f"Claude CLI and authoritative user registration disagree about '{name}'"
            )
        return None
    if result.returncode != 0:
        raise SetupError(f"{client} mcp get {name} failed")

    if client == "claude":
        entry = _claude_authoritative_entry(name)
        if (
            entry is None
            or not _claude_reports_named_server(result.stdout, name)
            or not _claude_user_scope(result.stdout)
            or _mapping_explicitly_disabled(entry)
            or _claude_explicitly_disabled(result.stdout)
        ):
            raise SetupConflict(
                f"existing Claude MCP server '{name}' is not an enabled authoritative user profile; preserving it"
            )
        registration = _strict_claude_registration(entry)
        payload = entry
    else:
        try:
            parsed = strict_json_loads(result.stdout)
        except (TypeError, ValueError, RecursionError) as error:
            raise SetupConflict(
                f"could not verify existing Codex MCP server '{name}'; preserving it"
            ) from error
        payload = parsed if isinstance(parsed, dict) else None
        if payload is None or _mapping_explicitly_disabled(payload):
            raise SetupConflict(
                f"existing Codex MCP server '{name}' is incompatible; preserving it"
            )
        registration = _registration_from_mapping(payload)

    spec = _managed_curation_spec(registration, allow_publish=allow_publish)
    if (
        spec is None
        or not _legacy_mapping_is_baseline(payload)
        or _legacy_has_cwd(client, result.stdout, payload)
    ):
        raise SetupConflict(
            f"existing {client} MCP server '{name}' is not a setup-managed profile; preserving it"
        )
    return spec


def _discover_setup_curator_spec(
    client: str, executable: str
) -> LaunchSpec | None:
    return _discover_setup_curation_spec(
        client,
        executable,
        name="poneglyph-curator",
        allow_publish=False,
    )


def _discover_setup_publisher_spec(
    client: str, executable: str
) -> LaunchSpec | None:
    return _discover_setup_curation_spec(
        client,
        executable,
        name="poneglyph-publisher",
        allow_publish=True,
    )


def _remove_kiro_profile(
    name: str, spec: LaunchSpec, *, dry_run: bool
) -> bool:
    root = _config_home("KIRO_HOME", ".kiro")
    path = root / "settings" / "mcp.json"
    original = _read_regular_file(path)
    if original is None:
        return False
    try:
        config = strict_json_loads(_decode_utf8(original, path))
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(f"config target contains malformed JSON: {path}") from error
    if not isinstance(config, dict):
        raise SetupConflict(f"config target must contain a JSON object: {path}")
    servers = config.get("mcpServers", {})
    if not isinstance(servers, dict):
        raise SetupConflict(f"mcpServers must be a JSON object: {path}")
    if name not in servers:
        return False
    value = servers[name]
    actual_spec = _managed_curation_spec(
        _registration_from_mapping(value),
        allow_publish=name == "poneglyph-publisher",
    )
    if (
        actual_spec != spec
        or not _legacy_mapping_is_baseline(value)
        or _legacy_has_cwd("kiro", "", value)
    ):
        raise SetupConflict(
            f"existing mcpServers.{name} is not the expected setup-managed profile; preserving it"
        )
    updated_servers = dict(servers)
    del updated_servers[name]
    updated = dict(config)
    updated["mcpServers"] = updated_servers
    content = (
        json.dumps(updated, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")
    plan = _FilePlan(path, original, content)
    if not dry_run:
        _atomic_write(plan)
    return True


def _remove_agy_profile(
    name: str, spec: LaunchSpec, *, dry_run: bool
) -> bool:
    path = _agy_mcp_path()
    original = _read_regular_file(path)
    if original is None:
        return False
    try:
        config = strict_json_loads(_decode_utf8(original, path))
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(f"config target contains malformed JSON: {path}") from error
    if not isinstance(config, dict):
        raise SetupConflict(f"config target must contain a JSON object: {path}")
    servers = config.get("mcpServers", {})
    if not isinstance(servers, dict):
        raise SetupConflict(f"mcpServers must be a JSON object: {path}")
    if name not in servers:
        return False
    value = servers[name]
    actual_spec = _managed_curation_spec(
        _registration_from_mapping(value),
        allow_publish=name == "poneglyph-publisher",
    )
    if (
        actual_spec != spec
        or not _legacy_mapping_is_baseline(value)
        or _legacy_has_cwd("agy", "", value)
    ):
        raise SetupConflict(
            f"existing mcpServers.{name} is not the expected setup-managed profile; preserving it"
        )
    updated_servers = dict(servers)
    del updated_servers[name]
    updated = dict(config)
    updated["mcpServers"] = updated_servers
    content = (
        json.dumps(updated, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")
    plan = _FilePlan(path, original, content)
    if not dry_run:
        _atomic_write(plan)
    return True


def _remove_claude_profile(
    executable: str, name: str, spec: LaunchSpec, *, dry_run: bool
) -> bool:
    result = _run_client_process("claude", (executable, "mcp", "get", name))
    entry = _claude_authoritative_entry(name)
    if _missing_registration(result, client="claude", name=name):
        if entry is not None:
            raise SetupConflict(
                f"Claude CLI and authoritative user registration disagree about '{name}'"
            )
        return False
    registration = _strict_claude_registration(entry) if entry is not None else None
    actual_spec = _managed_curation_spec(
        registration,
        allow_publish=name == "poneglyph-publisher",
    )
    if (
        result.returncode != 0
        or not _claude_reports_named_server(result.stdout, name)
        or not _claude_user_scope(result.stdout)
        or entry is None
        or actual_spec != spec
        or not _legacy_mapping_is_baseline(entry)
        or _legacy_has_cwd("claude", result.stdout, entry)
    ):
        raise SetupConflict(
            f"existing Claude MCP server '{name}' is not the expected setup-managed profile; preserving it"
        )
    if dry_run:
        return True
    removed = _run_client_process(
        "claude", (executable, "mcp", "remove", "--scope", "user", name)
    )
    if removed.returncode != 0:
        raise SetupError(f"claude mcp remove {name} failed")
    after = _run_client_process("claude", (executable, "mcp", "get", name))
    if not _missing_registration(after, client="claude", name=name) or (
        _claude_authoritative_entry(name) is not None
    ):
        raise SetupError(f"Claude did not remove '{name}'")
    return True


def _remove_codex_profile(
    executable: str, name: str, spec: LaunchSpec, *, dry_run: bool
) -> bool:
    result = _run_client_process(
        "codex", (executable, "mcp", "get", name, "--json")
    )
    if _missing_registration(result, client="codex", name=name):
        return False
    try:
        parsed = strict_json_loads(result.stdout)
    except (TypeError, ValueError, RecursionError) as error:
        raise SetupConflict(
            f"could not verify existing Codex MCP server '{name}'; preserving it"
        ) from error
    payload = parsed if isinstance(parsed, dict) else None
    registration = _registration_from_mapping(payload)
    actual_spec = _managed_curation_spec(
        registration,
        allow_publish=name == "poneglyph-publisher",
    )
    if (
        result.returncode != 0
        or payload is None
        or actual_spec != spec
        or not _legacy_mapping_is_baseline(payload)
        or _legacy_has_cwd("codex", result.stdout, payload)
    ):
        raise SetupConflict(
            f"existing Codex MCP server '{name}' is not the expected setup-managed profile; preserving it"
        )
    if dry_run:
        return True
    removed = _run_client_process(
        "codex", (executable, "mcp", "remove", name)
    )
    if removed.returncode != 0:
        raise SetupError(f"codex mcp remove {name} failed")
    after = _run_client_process(
        "codex", (executable, "mcp", "get", name, "--json")
    )
    if not _missing_registration(after, client="codex", name=name):
        raise SetupError(f"Codex did not remove '{name}'")
    return True


def _remove_expansion_profile(
    client: str,
    executable: str,
    name: str,
    spec: LaunchSpec,
    *,
    dry_run: bool,
) -> bool:
    if client == "kiro":
        return _remove_kiro_profile(name, spec, dry_run=dry_run)
    if client == "agy":
        return _remove_agy_profile(name, spec, dry_run=dry_run)
    if client == "claude":
        return _remove_claude_profile(
            executable, name, spec, dry_run=dry_run
        )
    return _remove_codex_profile(executable, name, spec, dry_run=dry_run)


def _configure_skill_client(
    client: str,
    executable: str,
    *,
    dry_run: bool,
    legacy_profiles: tuple[LaunchSpec | None, LaunchSpec | None],
    file_plans: tuple[_FilePlan, ...],
) -> tuple[str, Path]:
    """Install the browser skill and retire setup-owned legacy assets."""

    existing_curator, existing_publisher = legacy_profiles
    changed = False
    if existing_curator is not None and _remove_expansion_profile(
        client,
        executable,
        "poneglyph-curator",
        existing_curator,
        dry_run=dry_run,
    ):
        changed = True
    if existing_publisher is not None and _remove_expansion_profile(
        client,
        executable,
        "poneglyph-publisher",
        existing_publisher,
        dry_run=dry_run,
    ):
        changed = True

    changed = changed or any(plan.changed for plan in file_plans)
    if not dry_run:
        for plan in file_plans:
            if plan.content is None:
                if plan.expected is not None:
                    _atomic_delete(plan.path, plan.expected)
                    try:
                        plan.path.parent.rmdir()
                    except OSError:
                        pass
            else:
                _atomic_write(plan)
    status = (
        "would configure"
        if dry_run and changed
        else "configured"
        if changed
        else "already configured"
    )
    return status, file_plans[0].path


def run_setup(clients: Sequence[str], *, dry_run: bool = False) -> int:
    """Verify and preflight every selected client before the first mutation."""
    try:
        _validate_home_overrides()
        selected, executables = _selected_clients(clients)
        spec = build_launch_spec()
        verify_server(spec)
        plans = {client: _skill_file_plans(client) for client in selected}
        legacy = {client: (
            _discover_setup_curator_spec(client, executables[client]),
            _discover_setup_publisher_spec(client, executables[client]),
        ) for client in selected}
        handlers = {
            "kiro": _configure_kiro,
            "opencode": _configure_opencode,
            "agy": _configure_agy,
            "claude": _configure_claude,
            "codex": _configure_codex,
        }
        def configure(client: str, preview: bool):
            handler = handlers[client]
            arguments = (
                (spec,)
                if client in {"kiro", "opencode", "agy"}
                else (executables[client], spec)
            )
            result = handler(*arguments, dry_run=preview)
            skill_result = _configure_skill_client(
                client, executables[client], dry_run=preview,
                legacy_profiles=legacy[client], file_plans=plans[client],
            )
            return result, skill_result
        previews = {client: configure(client, True) for client in selected}
        # Paths and notes can carry values from existing (foreign) configs.
        print(escape_terminal(f"Verified Poneglyph skill browser with {spec.command}"), flush=True)
        for client in selected:
            primary, skill = previews[client] if dry_run else configure(client, False)
            status, target, note = primary
            print(escape_terminal(f"{client}: {status} ({target})"))
            if note:
                print(escape_terminal(f"{client}: note: {note}"))
            print(escape_terminal(f"{client}: skill {skill[0]} ({skill[1]})"))
        if not dry_run:
            print("Restart your agent session to load the updated skills and MCP tools.")
        return 0
    except SetupConflict as error:
        print(f"setup conflict: {escape_terminal(str(error))}", file=sys.stderr)
        return 2
    except (SetupError, OSError) as error:
        print(f"setup error: {escape_terminal(str(error))}", file=sys.stderr)
        return 1


def _command_exists(command: str) -> bool:
    """Return True if command resolves to an existing file or executable on PATH."""
    text = command.strip()
    if not text or "\0" in text:
        return False
    if os.path.sep in text or (os.path.altsep and os.path.altsep in text) or Path(text).is_absolute():
        candidate = Path(text).expanduser()
        try:
            return candidate.is_file()
        except OSError:
            return False
    return shutil.which(text) is not None


def _extract_json_status(
    client: str,
    path: Path,
    *,
    section_key: str,
    command_as_list: bool = False,
) -> dict[str, Any]:
    try:
        raw = _read_regular_file(path)
    except SetupConflict as error:
        return {
            "client": client,
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": str(error),
        }
    except (SetupError, OSError) as error:
        return {
            "client": client,
            "status": "unreadable",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": str(error),
        }

    if raw is None:
        return {
            "client": client,
            "status": "not_configured",
            "config_path": str(path),
            "exists": False,
            "command": None,
            "detail": "config file not found",
        }

    try:
        config = strict_json_loads(_decode_utf8(raw, path))
    except (SetupConflict, TypeError, ValueError, RecursionError) as error:
        return {
            "client": client,
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": f"malformed JSON: {error}",
        }

    if not isinstance(config, dict):
        return {
            "client": client,
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": "config root must be a JSON object",
        }

    servers = config.get(section_key)
    if servers is None:
        return {
            "client": client,
            "status": "not_configured",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": f"no {section_key}.poneglyph entry",
        }
    if not isinstance(servers, dict):
        return {
            "client": client,
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": f"{section_key} must be a JSON object",
        }

    entry = servers.get("poneglyph")
    if entry is None:
        return {
            "client": client,
            "status": "not_configured",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": f"no {section_key}.poneglyph entry",
        }
    if not isinstance(entry, dict):
        return {
            "client": client,
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": f"{section_key}.poneglyph must be a JSON object",
        }

    raw_cmd = entry.get("command")
    command: str | None = None
    if command_as_list and isinstance(raw_cmd, list):
        if raw_cmd and all(isinstance(part, str) and part.strip() for part in raw_cmd):
            command = raw_cmd[0].strip()
    elif isinstance(raw_cmd, str) and raw_cmd.strip():
        command = raw_cmd.strip()

    if not command:
        return {
            "client": client,
            "status": "stale_command",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": "missing or empty command",
        }
    if not _command_exists(command):
        return {
            "client": client,
            "status": "stale_command",
            "config_path": str(path),
            "exists": True,
            "command": command,
            "detail": f"command not found: {command}",
        }
    return {
        "client": client,
        "status": "configured",
        "config_path": str(path),
        "exists": True,
        "command": command,
        "detail": f"command: {command}",
    }


def _codex_toml_extract_command(data: object) -> tuple[bool, str | None, str | None]:
    if not isinstance(data, dict):
        return False, None, "config root must be a TOML table"
    servers = data.get("mcp_servers")
    if servers is None:
        return False, None, None
    if not isinstance(servers, dict):
        return False, None, "mcp_servers must be a TOML table"
    entry = servers.get("poneglyph")
    if entry is None:
        return False, None, None
    if not isinstance(entry, dict):
        return False, None, "mcp_servers.poneglyph must be a TOML table"
    cmd = entry.get("command")
    return True, cmd.strip() if isinstance(cmd, str) and cmd.strip() else None, None


def _toml10_normalize_table_path(header: str) -> str:
    header = header.strip()
    if '"' not in header and "'" not in header:
        return "".join(header.split())
    return header


def _toml10_strip_hash_comment(text: str) -> str:
    quote: str | None = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote in ('"""', "'''"):
            index, closed = _toml10_advance_multiline(text, index, quote)
            if not closed:
                return text
            quote = None
            continue
        if quote == "'":
            if char == "'":
                quote = None
            index += 1
            continue
        if quote == '"':
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = None
            index += 1
            continue
        triple = text[index : index + 3]
        if triple in ('"""', "'''"):
            quote = triple
            index += 3
            continue
        if char in ("'", '"'):
            quote = char
            index += 1
            continue
        if char == "#":
            return text[:index]
        index += 1
    return text


_TOML10_BASIC_ESCAPES = {
    "b": "\x08",
    "t": "\t",
    "n": "\n",
    "f": "\x0c",
    "r": "\r",
    '"': '"',
    "\\": "\\",
}


def _toml10_malformed_escape() -> str:
    return "malformed TOML: invalid escape sequence"


def _toml10_read_hex_codepoint(
    raw: str, start: int, digits: int, content_end: int
) -> tuple[int | None, str | None]:
    if start + digits > content_end:
        return None, _toml10_malformed_escape()
    chunk = raw[start : start + digits]
    if len(chunk) != digits:
        return None, _toml10_malformed_escape()
    for char in chunk:
        if char not in "0123456789abcdefABCDEF":
            return None, _toml10_malformed_escape()
    code = int(chunk, 16)
    if 0xD800 <= code <= 0xDFFF or code > 0x10FFFF:
        return None, _toml10_malformed_escape()
    return code, None


def _toml10_decode_basic_string_content(body: str) -> tuple[str | None, str | None]:
    chars: list[str] = []
    index = 0
    end = len(body)
    while index < end:
        char = body[index]
        if char != "\\":
            chars.append(char)
            index += 1
            continue
        if index + 1 >= end:
            return None, _toml10_malformed_escape()
        nxt = body[index + 1]
        if nxt in _TOML10_BASIC_ESCAPES:
            chars.append(_TOML10_BASIC_ESCAPES[nxt])
            index += 2
            continue
        if nxt == "u":
            code, err = _toml10_read_hex_codepoint(body, index + 2, 4, end)
            if err is not None:
                return None, err
            chars.append(chr(code))
            index += 6
            continue
        if nxt == "U":
            code, err = _toml10_read_hex_codepoint(body, index + 2, 8, end)
            if err is not None:
                return None, err
            chars.append(chr(code))
            index += 10
            continue
        return None, _toml10_malformed_escape()
    return "".join(chars), None


def _toml10_trim_multiline_leading_newline(body: str) -> str:
    if body.startswith("\r\n"):
        return body[2:]
    if body.startswith("\n") or body.startswith("\r"):
        return body[1:]
    return body


def _toml10_skip_ml_basic_line_escape(body: str, index: int) -> int | None:
    """If body[index] starts a line-ending backslash, return the index after trimmed whitespace."""
    look = index
    end = len(body)
    while look < end and body[look] in " \t":
        look += 1
    if look >= end or body[look] not in "\n\r":
        return None
    if body[look] == "\r" and look + 1 < end and body[look + 1] == "\n":
        look += 2
    else:
        look += 1
    while look < end and body[look] in " \t\n\r":
        look += 1
    return look


def _toml10_decode_multiline_basic_content(body: str) -> tuple[str | None, str | None]:
    body = _toml10_trim_multiline_leading_newline(body)
    chars: list[str] = []
    index = 0
    end = len(body)
    while index < end:
        char = body[index]
        if char != "\\":
            chars.append(char)
            index += 1
            continue
        if index + 1 >= end:
            return None, _toml10_malformed_escape()
        skipped = _toml10_skip_ml_basic_line_escape(body, index + 1)
        if skipped is not None:
            index = skipped
            continue
        nxt = body[index + 1]
        if nxt in _TOML10_BASIC_ESCAPES:
            chars.append(_TOML10_BASIC_ESCAPES[nxt])
            index += 2
            continue
        if nxt == "u":
            code, err = _toml10_read_hex_codepoint(body, index + 2, 4, end)
            if err is not None:
                return None, err
            chars.append(chr(code))
            index += 6
            continue
        if nxt == "U":
            code, err = _toml10_read_hex_codepoint(body, index + 2, 8, end)
            if err is not None:
                return None, err
            chars.append(chr(code))
            index += 10
            continue
        return None, _toml10_malformed_escape()
    return "".join(chars), None


def _toml10_malformed_command_value() -> str:
    return "malformed TOML: invalid command value"


def _toml10_multiline_body_has_forbidden_control(body: str) -> bool:
    """True when body contains a raw control tomllib rejects in multiline strings."""
    for char in body:
        code = ord(char)
        if code in (0x09, 0x0A):
            continue
        if code < 0x20 or code == 0x7F:
            return True
    return False


def _toml10_config_lines(text: str) -> list[str]:
    """Split on LF and CRLF only, matching splitlines() at a trailing newline."""
    if not text:
        return []
    lines: list[str] = []
    start = 0
    index = 0
    length = len(text)
    while index < length:
        if text[index] == "\r" and index + 1 < length and text[index + 1] == "\n":
            lines.append(text[start:index])
            index += 2
            start = index
            continue
        if text[index] == "\n":
            lines.append(text[start:index])
            index += 1
            start = index
            continue
        index += 1
    if start < length:
        lines.append(text[start:])
    return lines


def _toml10_unquoted_command_is_non_string(value: str) -> bool:
    """True when tomllib would accept value as a non-string command."""
    if not value:
        return False
    if value[0] in "[{":
        return True
    if value in {"true", "false", "inf", "nan", "+inf", "-inf", "+nan", "-nan"}:
        return True
    return value[0] in "+-" or value[0].isdigit()


def _toml10_quoted_string_end(raw: str) -> tuple[int | None, str | None]:
    """Return the index after a quoted TOML string that starts at raw[0]."""
    quote = raw[0]
    index = 1
    if quote == "'":
        while index < len(raw):
            if raw[index] == "'":
                return index + 1, None
            index += 1
        return None, _toml10_malformed_command_value()
    while index < len(raw):
        char = raw[index]
        if char == "\\":
            if index + 1 >= len(raw):
                return None, _toml10_malformed_escape()
            index += 2
            continue
        if char == '"':
            return index + 1, None
        index += 1
    return None, _toml10_malformed_command_value()


def _toml10_multiline_command_delim(raw: str) -> str | None:
    if raw.startswith('"""'):
        return '"""'
    if raw.startswith("'''"):
        return "'''"
    return None


def _toml10_parse_multiline_command_value(
    raw: str,
) -> tuple[str | None, str | None, bool]:
    """Parse a command value that starts with a triple quote.

    Return (value, error, incomplete). incomplete is True when the closing
    delimiter has not appeared yet.
    """
    raw = raw.strip()
    delim = _toml10_multiline_command_delim(raw)
    if delim is None:
        return None, _toml10_malformed_command_value(), False
    end, closed = _toml10_advance_multiline(raw, 3, delim)
    if not closed:
        return None, None, True
    remainder = _toml10_strip_hash_comment(raw[end:]).strip()
    if remainder:
        return None, _toml10_malformed_command_value(), False
    # Extra quotes consumed with the closer stay in the body; the closer itself is three quotes.
    body = raw[3 : end - 3]
    if _toml10_multiline_body_has_forbidden_control(body):
        return None, _toml10_malformed_command_value(), False
    if delim == '"""':
        parsed, parse_err = _toml10_decode_multiline_basic_content(body)
        return parsed, parse_err, False
    return _toml10_trim_multiline_leading_newline(body), None, False


def _toml10_parse_quoted_command_value(raw: str) -> tuple[str | None, str | None]:
    raw = raw.strip()
    if not raw:
        return None, None
    if _toml10_multiline_command_delim(raw) is not None:
        parsed, parse_err, incomplete = _toml10_parse_multiline_command_value(raw)
        if incomplete:
            return None, None
        return parsed, parse_err
    if raw[0] not in ("'", '"'):
        return None, None
    end, scan_err = _toml10_quoted_string_end(raw)
    if scan_err is not None:
        return None, scan_err
    if end is None or raw[end:].strip():
        return None, _toml10_malformed_command_value()
    if raw[0] == '"':
        return _toml10_decode_basic_string_content(raw[1 : end - 1])
    return raw[1 : end - 1], None


def _toml10_unclosed_table_header_error(
    line_no: int, line: str, *, array_table: bool
) -> str:
    if array_table and line.endswith("]"):
        column = len(line)
    else:
        column = len(line) + 1
    kind = "array declaration" if array_table else "table declaration"
    return (
        f"malformed TOML: Expected ']]' at the end of an {kind} (at line {line_no}, column {column})"
        if array_table
        else f"malformed TOML: Expected ']' at the end of a table declaration (at line {line_no}, column {column})"
    )


def _toml10_table_header_is_closed(stripped: str) -> tuple[bool, bool]:
    """Return (is_closed, is_array_table_header)."""
    if stripped.startswith("[["):
        index = 2
        is_array = True
    elif stripped.startswith("["):
        index = 1
        is_array = False
    else:
        return True, False
    quote: str | None = None
    while index < len(stripped):
        char = stripped[index]
        if quote == "'":
            if char == "'":
                quote = None
            index += 1
            continue
        if quote == '"':
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quote = None
            index += 1
            continue
        if char in ("'", '"'):
            quote = char
            index += 1
            continue
        if is_array:
            if stripped[index : index + 2] == "]]":
                return True, is_array
            index += 1
            continue
        if char == "]":
            return True, is_array
        index += 1
    return False, is_array


def _toml10_advance_multiline(line: str, index: int, delim: str) -> tuple[int, bool]:
    """Return (next_index, closed_on_line)."""
    quote = delim[0]
    basic = delim == '"""'
    length = len(line)
    while index < length:
        if basic and line[index] == "\\":
            index += 2
            continue
        if line[index] == quote:
            start = index
            while index < length and line[index] == quote:
                index += 1
            count = index - start
            if count >= 3:
                extra = min(count - 3, 2)
                return start + 3 + extra, True
            continue
        index += 1
    return length, False


_TOML10_NO_COMMAND = object()


def _toml10_scan_line(
    line: str,
    line_no: int,
    *,
    depth: int,
    multiline: str | None,
    in_section: bool,
) -> tuple[int, str | None, str | None, bool, object]:
    """Return depth, multiline, parse_error, in_section, and command assignment if any."""
    index = 0
    in_single = False
    in_double = False
    section = in_section
    command_assignment: object = _TOML10_NO_COMMAND

    if index == 0 and depth == 0 and multiline is None:
        stripped = _toml10_strip_hash_comment(line).strip()
        if stripped.startswith("["):
            closed, is_array = _toml10_table_header_is_closed(stripped)
            if not closed:
                return (
                    depth,
                    multiline,
                    _toml10_unclosed_table_header_error(
                        line_no, stripped, array_table=is_array
                    ),
                    section,
                    command_assignment,
                )
            if is_array and stripped.endswith("]]"):
                path = _toml10_normalize_table_path(stripped[2:-2])
                if path == "mcp_servers.poneglyph":
                    return (
                        depth,
                        multiline,
                        "mcp_servers.poneglyph must be a TOML table",
                        section,
                        command_assignment,
                    )
                section = False
            elif not is_array and stripped.endswith("]"):
                path = _toml10_normalize_table_path(stripped[1:-1])
                section = path in {"mcp_servers.poneglyph", 'mcp_servers."poneglyph"'}
            return depth, multiline, None, section, command_assignment

    while index < len(line):
        if multiline is not None:
            index, closed = _toml10_advance_multiline(line, index, multiline)
            if not closed:
                return depth, multiline, None, section, command_assignment
            multiline = None
            continue
        if in_single:
            if line[index] == "'":
                in_single = False
            index += 1
            continue
        if in_double:
            if line[index] == "\\":
                index += 2
                continue
            if line[index] == '"':
                in_double = False
            index += 1
            continue
        triple = line[index : index + 3]
        if triple in ('"""', "'''"):
            index += 3
            index, closed = _toml10_advance_multiline(line, index, triple)
            if not closed:
                multiline = triple
                return depth, multiline, None, section, command_assignment
            continue
        if line[index] == "#":
            break
        if line[index] == "'":
            in_single = True
            index += 1
            continue
        if line[index] == '"':
            in_double = True
            index += 1
            continue
        if line[index] == "[":
            depth += 1
        elif line[index] == "]":
            depth = max(0, depth - 1)
        index += 1

    if section and multiline is None and depth == 0:
        body = _toml10_strip_hash_comment(line).strip()
        if "=" in body:
            key, _, value = body.partition("=")
            if key.strip() == "command":
                stripped_value = value.strip()
                if not stripped_value:
                    return (
                        depth,
                        multiline,
                        _toml10_malformed_command_value(),
                        section,
                        command_assignment,
                    )
                parsed, parse_err = _toml10_parse_quoted_command_value(value)
                if parse_err is not None:
                    return depth, multiline, parse_err, section, command_assignment
                if parsed is not None:
                    stripped = parsed.strip()
                    command_assignment = stripped or None
                elif stripped_value[0] in ("'", '"'):
                    command_assignment = None
                elif _toml10_unquoted_command_is_non_string(stripped_value):
                    command_assignment = None
                else:
                    return (
                        depth,
                        multiline,
                        _toml10_malformed_command_value(),
                        section,
                        command_assignment,
                    )
    return depth, multiline, None, section, command_assignment


def _toml10_command_assignment_value(line: str) -> str | None:
    # Keep trailing spaces and tabs: they may belong to an unclosed multiline value.
    body = _toml10_strip_hash_comment(line).lstrip()
    if "=" not in body:
        return None
    key, _, value = body.partition("=")
    if key.strip() != "command":
        return None
    return value


def _parse_codex_toml_command_fallback(text: str) -> tuple[bool, str | None, str | None]:
    depth = 0
    multiline: str | None = None
    in_section = False
    found = False
    command: str | None = None
    collecting_command: str | None = None
    for line_no, raw_line in enumerate(_toml10_config_lines(text), 1):
        was_multiline = multiline
        was_section = in_section
        depth, multiline, error, in_section, command_assignment = _toml10_scan_line(
            raw_line,
            line_no,
            depth=depth,
            multiline=multiline,
            in_section=in_section,
        )
        if error is not None:
            return False, None, error
        if in_section:
            found = True
        if collecting_command is not None:
            collecting_command += "\n" + raw_line
            parsed, parse_err, incomplete = _toml10_parse_multiline_command_value(
                collecting_command
            )
            if parse_err is not None:
                return False, None, parse_err
            if not incomplete:
                stripped = parsed.strip() if isinstance(parsed, str) else ""
                command = stripped or None
                collecting_command = None
        elif command_assignment is not _TOML10_NO_COMMAND:
            command = command_assignment  # type: ignore[assignment]
        elif (
            was_section
            and was_multiline is None
            and multiline is not None
            and depth == 0
        ):
            assigned = _toml10_command_assignment_value(raw_line)
            if assigned is not None:
                value = assigned.lstrip()
                if _toml10_multiline_command_delim(value) == multiline:
                    collecting_command = value
    if collecting_command is not None or multiline is not None:
        return False, None, _toml10_malformed_command_value()
    if found:
        if isinstance(command, str):
            command = command.strip() or None
        return True, command, None
    return False, None, None


def _parse_codex_toml_command(text: str) -> tuple[bool, str | None, str | None]:
    """Return (found, command, parse_error) for [mcp_servers.poneglyph] in Codex config.toml."""
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10 fallback
        tomllib = None

    if tomllib is not None:
        try:
            data = tomllib.loads(text)
        except Exception as error:
            return False, None, f"malformed TOML: {error}"
        return _codex_toml_extract_command(data)

    return _parse_codex_toml_command_fallback(text)


def _inspect_codex_status() -> dict[str, Any]:
    path = _config_home("CODEX_HOME", ".codex") / "config.toml"
    try:
        raw = _read_regular_file(path)
    except SetupConflict as error:
        return {
            "client": "codex",
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": str(error),
        }
    except (SetupError, OSError) as error:
        return {
            "client": "codex",
            "status": "unreadable",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": str(error),
        }

    if raw is None:
        return {
            "client": "codex",
            "status": "not_configured",
            "config_path": str(path),
            "exists": False,
            "command": None,
            "detail": "config file not found",
        }

    try:
        text = _decode_utf8(raw, path)
    except SetupConflict as error:
        return {
            "client": "codex",
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": str(error),
        }

    found, command, parse_error = _parse_codex_toml_command(text)
    if parse_error is not None:
        return {
            "client": "codex",
            "status": "invalid_config",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": parse_error,
        }
    if not found:
        return {
            "client": "codex",
            "status": "not_configured",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": "no mcp_servers.poneglyph entry",
        }
    if not command:
        return {
            "client": "codex",
            "status": "stale_command",
            "config_path": str(path),
            "exists": True,
            "command": None,
            "detail": "missing or empty command",
        }
    if not _command_exists(command):
        return {
            "client": "codex",
            "status": "stale_command",
            "config_path": str(path),
            "exists": True,
            "command": command,
            "detail": f"command not found: {command}",
        }
    return {
        "client": "codex",
        "status": "configured",
        "config_path": str(path),
        "exists": True,
        "command": command,
        "detail": f"command: {command}",
    }


def _inspect_opencode_status() -> dict[str, Any]:
    root = _opencode_root()
    candidates = (root / "opencode.jsonc", root / "opencode.json", root / "config.json")
    existing_results: list[dict[str, Any]] = []
    for path in candidates:
        result = _extract_json_status("opencode", path, section_key="mcp", command_as_list=True)
        if result["exists"]:
            existing_results.append(result)
            if result["status"] in {"configured", "stale_command", "invalid_config", "unreadable"}:
                return result
    if existing_results:
        return existing_results[0]
    return {
        "client": "opencode",
        "status": "not_configured",
        "config_path": str(root / "opencode.json"),
        "exists": False,
        "command": None,
        "detail": "config file not found",
    }


def _starts_this_copy(command: str, config: Path) -> bool | None:
    """Whether a host configuration starts the running copy of Poneglyph; None if it does not say (read-only)."""
    start = Path(build_launch_spec().args[1])
    names = [str(start)]
    if start.parent.parent.name == "mcp":  # installed by tools/install.py: the launcher next to it is the same server
        launcher = launcher_path(start.parents[2])
        names.append(str(launcher.with_name("poneglyph-mcp" + launcher.suffix)))
    try:
        text = config.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match[1], 16)), text)
    if os.name == "nt":  # two backslashes, one backslash and a slash separate the same folders
        text = re.sub(r"[\\/]+", "/", text).casefold()
        names = [name.replace("\\", "/").casefold() for name in names]
    if any(name in text for name in names):
        return True
    if "poneglyph/_mcp_bootstrap.py" in text:
        return False
    if "poneglyph.mcp" in text and os.path.isabs(command):
        return _normalized_command(command) == _normalized_command(sys.executable)
    return None


def inspect_setup_status(clients: Sequence[str] | None = None) -> dict[str, Any]:
    """Inspect supported MCP client config locations read-only and report per-client status."""
    requested = list(clients or ("auto",))
    if not requested or "auto" in requested:
        selected = list(_CLIENTS)
    else:
        selected = []
        for client in requested:
            if client not in _CLIENTS:
                raise SetupError(f"unsupported client: {client}")
            if client not in selected:
                selected.append(client)

    records: list[dict[str, Any]] = []
    for client in selected:
        if client == "kiro":
            path = _config_home("KIRO_HOME", ".kiro") / "settings" / "mcp.json"
            records.append(_extract_json_status("kiro", path, section_key="mcpServers"))
        elif client == "claude":
            records.append(_extract_json_status("claude", _claude_registration_path(), section_key="mcpServers"))
        elif client == "codex":
            records.append(_inspect_codex_status())
        elif client == "opencode":
            records.append(_inspect_opencode_status())
        elif client == "agy":
            records.append(_extract_json_status("agy", _agy_mcp_path(), section_key="mcpServers"))

    summary = {
        "configured": 0,
        "not_configured": 0,
        "stale_command": 0,
        "invalid_config": 0,
        "unreadable": 0,
    }
    for item in records:
        status = item["status"]
        summary[status] = summary.get(status, 0) + 1
        if status in ("configured", "stale_command"):
            item["this_copy"] = status == "configured" and _starts_this_copy(item["command"], Path(item["config_path"]))
    return {"clients": records, "summary": summary}


def run_setup_status(clients: Sequence[str] | None = None, *, as_json: bool = False) -> int:
    """CLI handler for read-only 'poneglyph setup --status [--json]'."""
    try:
        report = inspect_setup_status(clients)
    except (SetupError, OSError) as error:
        print(f"setup error: {escape_terminal(str(error))}", file=sys.stderr)
        return 1
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for item in report["clients"]:
            line = f"{item['client']}: {item['status']} ({item['config_path']})"
            if item.get("detail"):
                line += f" — {item['detail']}"
            if item["status"] == "configured" and item["this_copy"] is False:
                line += " (another copy of Poneglyph than this one)"
            print(escape_terminal(line))
    summary = report["summary"]
    has_issues = (
        summary.get("stale_command", 0) > 0
        or summary.get("invalid_config", 0) > 0
        or summary.get("unreadable", 0) > 0
    )
    return 1 if has_issues else 0
