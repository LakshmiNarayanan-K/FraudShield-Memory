"""Meko MCP client (live, verified against Meko 1.20261126.1 on this machine).

Protocol: JSON-RPC 2.0 over HTTP POST to {MEKO_MCP_URL} with Bearer token.
This server replies with application/json; we also tolerate text/event-stream framing.

Honesty contract:
- mode == "live"  -> all calls go to the real Meko server; failures raise MekoUnavailable.
- mode == "fallback" -> in-process stand-in with identical interface. Everything it
  returns carries provenance 'meko:fallback' so callers can label results as fallback.
  It exists for offline tests only, and is never silent.
"""
import hashlib
import json
import uuid

import httpx

from src.common.config import settings

class MekoError(Exception):
    """A Meko call failed semantically (bad params, server-side error)."""

class MekoUnavailable(MekoError):
    """The Meko server could not be reached at all."""

def _parse_result(resp: httpx.Response) -> dict:
    ctype = resp.headers.get("content-type", "")
    text = resp.text
    if "text/event-stream" in ctype:
        payload_lines = [l[5:].strip() for l in text.splitlines() if l.startswith("data:")]
        if not payload_lines:
            return {}
        text = payload_lines[-1]
    try:
        body = json.loads(text)
    except json.JSONDecodeError as e:
        raise MekoError(f"unparseable Meko reply (HTTP {resp.status_code}): {text[:300]}") from e
    if "error" in body and body["error"]:
        raise MekoError(f"Meko RPC error: {body['error']}")
    return body.get("result", body)

def _unwrap_content(result, _depth=0):
    """MCP tools/call returns {content:[{type:text,text:<json>}], structuredContent?...}.
    This local build additionally double-wraps some payloads as {"result": "<json string>"}.
    Unwrap recursively until we reach plain data."""
    if _depth > 5:
        return {"text": str(result)[:500]}
    if isinstance(result, str):
        try:
            return _unwrap_content(json.loads(result), _depth + 1)
        except json.JSONDecodeError:
            return {"text": result}
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        if result.get("isError"):
            raise MekoError(f"Meko tool error: {json.dumps(result)[:400]}")
        if result.get("structuredContent") is not None:
            return _unwrap_content(result["structuredContent"], _depth + 1)
        content = result.get("content")
        if isinstance(content, list) and content:
            joined = "".join(c.get("text", "") for c in content if c.get("type") == "text")
            if joined:
                return _unwrap_content(joined, _depth + 1)
        if set(result.keys()) == {"result"}:
            return _unwrap_content(result["result"], _depth + 1)
        return result
    return result

class MekoClient:
    mode = "live"

    def __init__(self, base_url=None, token=None, risk_datapack_id=None, confirmed_datapack_id=None):
        self.base_url = base_url or settings.meko_mcp_url
        self.token = token if token is not None else settings.meko_token
        self.risk_datapack_id = risk_datapack_id or settings.risk_datapack_id
        self.confirmed_datapack_id = confirmed_datapack_id or settings.confirmed_datapack_id
        self._conversation_id = None
        self._client = httpx.Client(timeout=httpx.Timeout(30.0, connect=10.0))

    # ---------- transport ----------
    def _rpc(self, method: str, params: dict):
        try:
            resp = self._client.post(
                self.base_url,
                headers={"Authorization": f"Bearer {self.token}",
                         "Content-Type": "application/json",
                         "Accept": "application/json, text/event-stream"},
                json={"jsonrpc": "2.0", "id": uuid.uuid4().hex[:8], "method": method, "params": params},
            )
        except httpx.HTTPError as e:
            raise MekoUnavailable(f"Meko unreachable at {self.base_url}: {e}") from e
        if resp.status_code == 401:
            raise MekoUnavailable("Meko rejected the agent token (401). Run `meko token` locally or set MEKO_TOKEN.")
        return _parse_result(resp)

    def _call(self, tool: str, arguments: dict):
        result = self._rpc("tools/call", {"name": tool, "arguments": arguments})
        return _unwrap_content(result)

    # ---------- health / meta ----------
    def health(self) -> dict:
        try:
            r = self._rpc("tools/list", {})
            tools = r.get("tools", [])
            return {"ok": True, "mode": self.mode, "tool_count": len(tools), "url": self.base_url}
        except MekoError as e:
            return {"ok": False, "mode": self.mode, "error": str(e), "url": self.base_url}

    def datapacks(self):
        return self._call("datapack_list", {})

    def ensure_conversation(self) -> str:
        if self._conversation_id:
            return self._conversation_id
        r = self._call("conversation_create", {
            "session_id": "fraudshield-investigation",
            "title": "FraudShield Memory investigation",
            "agent_id": "fraudshield:investiga",
        })
        cid = (r or {}).get("conversation_id") or (r or {}).get("id")
        if not cid:
            raise MekoError(f"conversation_create returned no id: {json.dumps(r)[:200]}")
        self._conversation_id = cid
        return cid

    # ---------- memory ops (agent-facing surface) ----------
    def memory_add(self, text: str, datapack_id: str, agent_id: str, metadata: dict | None = None):
        conv = self.ensure_conversation()
        args = {"text": text, "conversation_id": conv, "datapack_id": datapack_id,
                "agent_id": agent_id}
        if metadata is not None:
            args["metadata"] = json.dumps(metadata)
        r = self._call("memory_add", args)
        return r or {}

    def memory_search(self, query: str, datapack_id: str, agent_id: str, limit: int = 5):
        conv = self.ensure_conversation()
        r = self._call("memory_search", {"query": query, "conversation_id": conv,
                                         "datapack_id": datapack_id, "agent_id": agent_id, "limit": limit})
        return self._normalize_hits(r)

    def context_search(self, query: str, datapack_id: str, agent_id: str, limit: int = 5):
        conv = self.ensure_conversation()
        r = self._call("context_search", {"query": query, "conversation_id": conv,
                                          "datapack_id": datapack_id, "agent_id": agent_id,
                                          "limit": limit, "force_source": "auto"})
        return r or {}

    def memory_promote(self, memory_ids: list[str], datapack_id: str, agent_id: str = "fraudshield:analyst"):
        conv = self.ensure_conversation()
        return self._call("memory_promote", {"memory_ids": memory_ids, "conversation_id": conv,
                                             "datapack_id": datapack_id, "agent_id": agent_id})

    def list_memories(self, datapack_id: str, promoted: bool = False):
        conv = self.ensure_conversation()
        return self._call("memory_get_all", {"conversation_id": conv, "datapack_id": datapack_id, "promoted": promoted})

    # ---------- helpers ----------
    @staticmethod
    def _normalize_hits(r):
        if isinstance(r, list):
            return r
        if not isinstance(r, dict):
            return []
        for key in ("memories", "results", "items", "hits"):
            if isinstance(r.get(key), list):
                return r[key]
        for v in r.values():
            if isinstance(v, list):
                return v
        return []

    @staticmethod
    def hit_id(hit) -> str | None:
        return (hit or {}).get("memory_id") or (hit or {}).get("id") or (hit or {}).get("memoryId")

    @staticmethod
    def hit_text(hit) -> str:
        return (hit or {}).get("text") or (hit or {}).get("memory") or (hit or {}).get("content") or json.dumps(hit)[:200]

    def close(self):
        try:
            self._client.close()
        except Exception:
            pass

class FallbackMekoClient(MekoClient):
    """Offline stand-in. EXPLICITLY labeled fallback memory; never silent."""
    mode = "fallback"

    def __init__(self):
        self.base_url = "fallback://in-process"
        self.token = ""
        self.risk_datapack_id = "fallback-risk"
        self.confirmed_datapack_id = "fallback-confirmed"
        self._store = []
        self._promoted = []
        self._conversation_id = "fallback-conv"

    def _rpc(self, method, params):
        raise MekoUnavailable("fallback mode does not perform RPC")

    def _call(self, tool, arguments):
        raise MekoUnavailable("fallback mode does not call tools; use class methods")

    def health(self):
        return {"ok": True, "mode": "fallback", "note": "DETERMINISTIC LOCAL FALLBACK — not live Meko memory"}

    def ensure_conversation(self):
        return self._conversation_id

    def memory_add(self, text, datapack_id, agent_id, metadata=None):
        mid = "fb-" + hashlib.sha256((text + datapack_id).encode()).hexdigest()[:16]
        self._store.append({"id": mid, "text": text, "datapack_id": datapack_id, "agent_id": agent_id,
                            "metadata": metadata or {}, "provenance": "meko:fallback"})
        return {"id": mid, "provenance": "meko:fallback"}

    def memory_search(self, query, datapack_id, agent_id, limit=5):
        ql = query.lower()
        hits = [m for m in self._store if m["datapack_id"] == datapack_id
                and any(w in m["text"].lower() for w in ql.split() if len(w) > 3)]
        return [{"id": h["id"], "text": h["text"], "provenance": "meko:fallback"} for h in hits[:limit]]

    def context_search(self, query, datapack_id, agent_id, limit=5):
        return {"memory": self.memory_search(query, datapack_id, agent_id, limit),
                "knowledge_base": [], "conversations": [], "provenance": "meko:fallback"}

    def memory_promote(self, memory_ids, datapack_id, agent_id="fraudshield:analyst"):
        self._promoted.extend(memory_ids)
        return {"promoted": memory_ids, "provenance": "meko:fallback"}

    def list_memories(self, datapack_id, promoted=False):
        ids = self._promoted if promoted else [m["id"] for m in self._store if m["datapack_id"] == datapack_id]
        return {"ids": ids, "provenance": "meko:fallback", "promoted": promoted}

def get_memory_client() -> MekoClient:
    if settings.meko_mode == "fallback":
        return FallbackMekoClient()
    return MekoClient()
