"""Typed loader for the ONE shared config file /agents/config.env (INI format) with env-var overrides.

Every agent uses that same file. Settings that differ per agent live in it too, in override sections named
`[<section>:<agent>]` (for example `[agent:lalkitab]`), which win over `[<section>]` when the agent is started with `--agent <name>`.
"""
from __future__ import annotations

import configparser
import os
import re
from dataclasses import dataclass, field, fields
from pathlib import Path

# /agent-framework/config.py  ->  <project root>/agents/config.env  (shared by all agents)
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "agents" / "config.env"
_LEGACY_CONFIG = DEFAULT_CONFIG.with_name("configfile.config")  # older projects; used only when config.env is absent
_AGENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


class ConfigError(Exception):
    pass


@dataclass
class LLMConfig:
    provider: str = "mock"
    model: str = "mock-1"
    base_url: str = ""
    api_key_env: str = ""
    temperature: float = 0.2
    max_output_tokens: int = 1024
    timeout: int = 60
    max_retries: int = 3
    retry_backoff: float = 1.5
    anthropic_version: str = "2023-06-01"
    stream: bool = False  # print the reply as it is generated (openai_compatible only; env AGENTFW_LLM_STREAM)


@dataclass
class ContextConfig:
    max_context_tokens: int = 8000
    strategy: str = "summarize"
    summarize_trigger: float = 0.8
    keep_last_messages: int = 6
    max_message_tokens: int = 2000
    summary_max_tokens: int = 400
    token_counter: str = "approx"


@dataclass
class AgentConfig:
    name: str = "assistant"
    prompt_file: str = "agents/prompt.md"
    max_steps: int = 8
    show_thinking: bool = True
    think_tool: bool = True
    # comma separated names of [mcp] servers this agent may use; their tools are added to the agent automatically
    mcp_servers: str = ""

    @property
    def mcp_server_list(self) -> list[str]:
        return [t.strip() for t in self.mcp_servers.split(",") if t.strip()]


@dataclass
class MCPConfig:
    """Settings of the [mcp] section. Every OTHER key in that section is a server:  name = streamable-http URL."""
    autostart: bool = True  # start a LOCAL server (mcp/<name>/main.py --http) on first use when nothing listens on its URL
    timeout: int = 60  # seconds per MCP request
    max_result_chars: int = 6000  # longer tool results are cut (the model is told how to ask for less)


@dataclass
class PlanningConfig:
    enabled: bool = True
    # JSON file rewritten on every plan change (progress, bar, checklist) - poll it from any UI
    status_file: str = "data/plan_status.json"


@dataclass
class ToolsConfig:
    enabled: str = "current_time, calculator"
    workspace: str = "workspace"  # sandbox for read_file / list_files (and custom tools)
    custom_module: str = ""

    @property
    def enabled_list(self) -> list[str]:
        return [t.strip() for t in self.enabled.split(",") if t.strip()]


@dataclass
class MemoryConfig:
    enabled: bool = True
    memory_file: str = "data/memory.json"
    top_k: int = 4
    max_items: int = 500
    max_inject_tokens: int = 400
    session_dir: str = "data/sessions"
    autosave: bool = True


@dataclass
class MetricsConfig:
    enabled: bool = True
    export_path: str = "metrics/metrics.json"  # project-level /metrics folder (relative to the project root)
    format: str = "json, prometheus"  # one or more of: json | jsonl | prometheus (comma separated)
    export_every_run: bool = True
    price_input_per_1k: float = 0.0
    price_output_per_1k: float = 0.0


@dataclass
class SafetyConfig:
    require_approval: str = ""  # comma separated tool names that need a yes/no from the user
    tool_timeout: int = 30  # seconds, 0 = no limit
    max_run_tokens: int = 0  # 0 = unlimited
    max_run_cost_usd: float = 0.0
    max_run_seconds: int = 0
    loop_limit: int = 3  # identical consecutive tool calls before they are blocked

    @property
    def require_approval_list(self) -> list[str]:
        return [t.strip() for t in self.require_approval.split(",") if t.strip()]


@dataclass
class MonitorConfig:
    enabled: bool = False  # opt-in: starts a local HTTP dashboard + health/metrics endpoints
    host: str = "127.0.0.1"  # anything other than loopback requires token_env
    port: int = 8765  # 0 = pick a free port
    token_env: str = ""  # NAME of the env var holding a bearer token (blank = no auth, loopback only)
    event_buffer: int = 200  # recent events kept for the dashboard
    history_size: int = 50  # finished runs kept
    stall_seconds: int = 60  # a run with no activity this long is "stuck" (0 = off)
    alert_run_seconds: int = 0  # alert when one run takes longer than this (0 = off)
    alert_consecutive_failures: int = 3  # alert/unhealthy after this many failed runs in a row (0 = off)
    alert_error_rate: float = 0.0  # alert when > this fraction of recent LLM/tool calls failed (0 = off)
    alert_cost_usd: float = 0.0  # alert when cumulative cost reaches this (0 = off)
    alert_context_percent: int = 90  # alert when the context window is this full (0 = off)
    alert_cooldown_seconds: int = 60  # don't repeat the same alert more often than this
    alert_file: str = ""  # also append alerts here as JSON lines
    alert_webhook: str = ""  # also POST alerts (JSON) to this http(s) URL


@dataclass
class LoggingConfig:
    level: str = "WARNING"
    trace_file: str = "data/trace.jsonl"  # blank = off


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    context: ContextConfig = field(default_factory=ContextConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    planning: PlanningConfig = field(default_factory=PlanningConfig)
    tools: ToolsConfig = field(default_factory=ToolsConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    metrics: MetricsConfig = field(default_factory=MetricsConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    monitor: MonitorConfig = field(default_factory=MonitorConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    mcp: MCPConfig = field(default_factory=MCPConfig)
    mcp_servers: dict = field(default_factory=dict)  # server name -> URL, from the [mcp] section
    agent_id: str = ""  # set by --agent; "" = the plain [section] settings only
    root: Path = field(default_factory=Path.cwd)
    path: Path | None = None

    def resolve(self, p: str) -> Path:
        path = Path(p).expanduser()
        return path if path.is_absolute() else (self.root / path)


_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def _coerce(raw: str, default, where: str):
    raw = raw.strip()
    try:
        if isinstance(default, bool):
            low = raw.lower()
            if low in _TRUE:
                return True
            if low in _FALSE:
                return False
            raise ValueError("expected true/false")
        if isinstance(default, int):
            return int(raw)
        if isinstance(default, float):
            return float(raw)
    except ValueError as e:
        raise ConfigError(f"Invalid value {raw!r} for {where}: {e}") from None
    return raw


def _load_section(cp: configparser.ConfigParser, name: str, cls, agent: str = ""):
    """Order of precedence: env AGENTFW_<SECTION>_<KEY>, then [<section>:<agent>], then [<section>], then the dataclass default."""
    obj = cls()
    over = f"{name}:{agent}" if agent else ""
    for f in fields(cls):
        where = f"[{over}] {f.name}" if over and cp.has_option(over, f.name) else f"[{name}] {f.name}"
        env = os.environ.get(f"AGENTFW_{name.upper()}_{f.name.upper()}")
        if env is not None:
            raw = env
        elif over and cp.has_option(over, f.name):
            raw = cp.get(over, f.name)
        elif cp.has_option(name, f.name):
            raw = cp.get(name, f.name)
        else:
            continue
        setattr(obj, f.name, _coerce(raw, getattr(obj, f.name), where))
    return obj


def _load_mcp_servers(cp: configparser.ConfigParser, agent: str) -> dict:
    """[mcp] keys that are not MCPConfig settings are servers (name = URL); [mcp:<agent>] may add or change servers;
    env AGENTFW_MCP_<NAME> replaces one URL."""
    reserved = {f.name for f in fields(MCPConfig)}
    servers: dict = {}
    for sec in ("mcp", f"mcp:{agent}" if agent else ""):
        if sec and cp.has_section(sec):
            for k, v in cp.items(sec):
                if k not in reserved and v.strip():
                    servers[k] = v.strip()
    for k in list(servers):
        env = os.environ.get(f"AGENTFW_MCP_{k.upper()}")
        if env:
            servers[k] = env.strip()
    return servers


def _scope_to_agent(cfg: "Config", cp: configparser.ConfigParser, agent: str) -> None:
    """One shared config means shared default paths, so every agent gets its own runtime folder:
    data/x/file.json -> data/x/<agent>/file.json (files) and sessions/ -> sessions/<agent>/ (folders).
    A path set explicitly in [<section>:<agent>] is used as written."""
    def scoped(section, key, value, is_dir):
        if not value or cp.has_option(f"{section}:{agent}", key) or os.environ.get(f"AGENTFW_{section.upper()}_{key.upper()}"):
            return value
        p = Path(value)
        return str(p / agent if is_dir else p.parent / agent / p.name)

    cfg.memory.memory_file = scoped("memory", "memory_file", cfg.memory.memory_file, False)
    cfg.memory.session_dir = scoped("memory", "session_dir", cfg.memory.session_dir, True)
    cfg.planning.status_file = scoped("planning", "status_file", cfg.planning.status_file, False)
    cfg.logging.trace_file = scoped("logging", "trace_file", cfg.logging.trace_file, False)
    cfg.metrics.export_path = scoped("metrics", "export_path", cfg.metrics.export_path, False)


def _apply_agent_conventions(cfg: "Config", cp: configparser.ConfigParser, agent: str, agents_dir: Path) -> None:
    """Folder convention agents/<agent>/ : prompt.md (required) and tools.py (optional custom tools) are found without any config
    (unless [<section>:<agent>] or an env var sets them explicitly)."""
    def explicit(section, key):  # set for THIS agent (override section or env); the shared [section] value is only a default
        return (cp.has_option(f"{section}:{agent}", key)
                or os.environ.get(f"AGENTFW_{section.upper()}_{key.upper()}") is not None)

    def rel(path: Path) -> str:
        return str(path.relative_to(cfg.root)) if path.is_relative_to(cfg.root) else str(path)

    folder = agents_dir / agent
    if not folder.is_dir():
        known = sorted(d.name for d in agents_dir.iterdir() if d.is_dir() and (d / "prompt.md").is_file()) if agents_dir.is_dir() else []
        raise ConfigError(f"agent {agent!r} not found: expected folder {folder} with a prompt.md (known agents: {', '.join(known) or 'none'})")
    if not explicit("agent", "name"):
        cfg.agent.name = agent
    if not explicit("agent", "prompt_file"):
        cfg.agent.prompt_file = rel(folder / "prompt.md")
    if not explicit("tools", "custom_module") and (folder / "tools.py").is_file():
        cfg.tools.custom_module = rel(folder / "tools.py")


def _validate(cfg: Config) -> None:
    if cfg.llm.provider not in {"openai_compatible", "anthropic", "mock"}:
        raise ConfigError(
            f"[llm] provider must be openai_compatible | anthropic | mock, got {cfg.llm.provider!r}"
        )
    if cfg.context.strategy not in {"summarize", "truncate"}:
        raise ConfigError("[context] strategy must be summarize | truncate")
    if cfg.context.token_counter not in {"approx", "tiktoken"}:
        raise ConfigError("[context] token_counter must be approx | tiktoken")
    if not 0.1 <= cfg.context.summarize_trigger <= 1.0:
        raise ConfigError("[context] summarize_trigger must be between 0.1 and 1.0")
    if cfg.context.max_context_tokens <= cfg.llm.max_output_tokens:
        raise ConfigError(
            "[context] max_context_tokens must be larger than [llm] max_output_tokens"
        )
    if cfg.agent.max_steps < 1:
        raise ConfigError("[agent] max_steps must be >= 1")
    fmts = [f.strip() for f in cfg.metrics.format.split(",") if f.strip()]
    if not fmts or any(f not in {"json", "jsonl", "prometheus"} for f in fmts):
        raise ConfigError("[metrics] format must be one or more of json | jsonl | prometheus (comma separated)")
    if cfg.memory.top_k < 0 or cfg.memory.max_items < 1:
        raise ConfigError("[memory] top_k must be >= 0 and max_items >= 1")
    s = cfg.safety
    if min(s.tool_timeout, s.max_run_tokens, s.max_run_seconds, s.loop_limit) < 0 or s.max_run_cost_usd < 0:
        raise ConfigError("[safety] numeric limits must be >= 0 (0 = unlimited)")


def _validate_mcp(cfg: Config) -> None:
    if cfg.mcp.timeout < 1 or cfg.mcp.max_result_chars < 200:
        raise ConfigError("[mcp] timeout must be >= 1 and max_result_chars >= 200")
    for name, url in cfg.mcp_servers.items():
        if not url.startswith(("http://", "https://")):
            raise ConfigError(f"[mcp] {name}: the URL must start with http:// or https://, got {url!r}")
    unknown = [n for n in cfg.agent.mcp_server_list if n not in cfg.mcp_servers]
    if unknown:
        raise ConfigError(f"[agent] mcp_servers names {', '.join(unknown)} but [mcp] has no such server "
                          f"(servers: {', '.join(cfg.mcp_servers) or 'none'})")


def _validate_monitor(m: MonitorConfig) -> None:
    if not 0 <= m.port <= 65535:
        raise ConfigError("[monitor] port must be between 0 and 65535")
    if m.event_buffer < 10 or m.history_size < 1:
        raise ConfigError("[monitor] event_buffer must be >= 10 and history_size >= 1")
    nums = (m.stall_seconds, m.alert_run_seconds, m.alert_consecutive_failures,
            m.alert_context_percent, m.alert_cooldown_seconds, m.alert_cost_usd, m.alert_error_rate)
    if min(nums) < 0 or m.alert_error_rate > 1 or m.alert_context_percent > 100:
        raise ConfigError("[monitor] thresholds must be >= 0 (error_rate <= 1, context_percent <= 100)")
    if m.alert_webhook and not m.alert_webhook.startswith(("http://", "https://")):
        raise ConfigError("[monitor] alert_webhook must start with http:// or https://")
    if m.enabled and m.host not in ("127.0.0.1", "localhost", "::1") and not m.token_env:
        raise ConfigError("[monitor] refusing to listen on a non-loopback host without token_env")


def load_config(path: str | os.PathLike | None = None, agent: str | None = None) -> Config:
    """Load the shared config. `agent` selects the per-agent overrides and folder (agents/<agent>/)."""
    if path:
        p = Path(path).expanduser().resolve()
    else:
        p = DEFAULT_CONFIG if (DEFAULT_CONFIG.is_file() or not _LEGACY_CONFIG.is_file()) else _LEGACY_CONFIG
    if not p.is_file():
        raise ConfigError(f"Config file not found: {p}")
    agent = (agent or "").strip()
    if agent and not _AGENT_ID.match(agent):
        raise ConfigError(f"invalid agent name {agent!r}: use letters, digits, '-' and '_'")
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read(p, encoding="utf-8")
    except configparser.Error as e:
        raise ConfigError(f"Could not parse {p}: {e}") from None
    cfg = Config(
        llm=_load_section(cp, "llm", LLMConfig, agent),
        context=_load_section(cp, "context", ContextConfig, agent),
        agent=_load_section(cp, "agent", AgentConfig, agent),
        planning=_load_section(cp, "planning", PlanningConfig, agent),
        tools=_load_section(cp, "tools", ToolsConfig, agent),
        memory=_load_section(cp, "memory", MemoryConfig, agent),
        metrics=_load_section(cp, "metrics", MetricsConfig, agent),
        safety=_load_section(cp, "safety", SafetyConfig, agent),
        monitor=_load_section(cp, "monitor", MonitorConfig, agent),
        logging=_load_section(cp, "logging", LoggingConfig, agent),
        mcp=_load_section(cp, "mcp", MCPConfig, agent),
        mcp_servers=_load_mcp_servers(cp, agent),
        agent_id=agent,
        root=p.parent.parent,  # parent of /agents = project root
        path=p,
    )
    if agent:
        _apply_agent_conventions(cfg, cp, agent, p.parent)
        _scope_to_agent(cfg, cp, agent)
    _validate(cfg)
    _validate_mcp(cfg)
    _validate_monitor(cfg.monitor)
    return cfg
