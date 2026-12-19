#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""制度基线公开投影生成器（BASELINEOBS-001 · 只读派生 · ⛔ 第二权威源）。

从唯一权威源与在册基线文件只读派生公开投影 JSON：
  - 权威源：NCA-REGISTRY.yaml（登记索引）＋ 现行性登记台账（Currentness Ledger）
  - 基线事实源：已签批的最新基线换柱件／换柱落地件、其签批落地件、现行柱签批落地件、
    对表周期追加件（均以文件解析与登记记录交叉核对，⛔ 写死具体版本或日期值）

安全与边界：
  - 只写派生投影文件（供网关经既有只读挂载 OPS_FILES_DIR 读取），⛔ 改任何台账或册内件；
  - 公开字段白名单：件名／版本／生效日／状态／清单／周期＋来源 sha256 前 16 摘要；
    ⛔ 输出 GSEQ 链号、NCA 内部编号、会话框号（L1SI*）、过程件内号、本机路径或判据细节；
  - 计数与读数凡权威台账未跟踪者一律 None（⛔ 以 0 冒充未建立），由网关运行时按今日日期
    实时计算状态（today > next_review → 红；缺 next_review → 红；柱不一致 → 红；缺核心数据 → 未建立／未对表）。

用法：
  python tools/ops/build_governance_baseline_projection.py \
      --nca-registry <NCA-REGISTRY.yaml 路径> \
      --governance-root <治理册 governance 目录> \
      --currentness-ledger <现行性登记台账 md 路径> \
      --public-docs-dir <仓内 docs 公开目录，可选> \
      --out <输出 JSON 路径>
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

import yaml

# 公开面禁出模式（内部链号／会话框号／内部件内号／凭据与内网路径形态）
PUBLIC_FORBIDDEN = re.compile(
    r"(GSEQ-\d+|L1SI\d+(?:-[A-Z0-9]+)*|L1-SI-\d+|TDCA-REASONIX-\d+-\d+|"
    r"TDCA-E-[A-Z0-9-]+|TDCA-SES-[A-Za-z0-9]|TDCA-CRT-[A-Za-z0-9]|Bearer\s|"
    r"10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|/home/|/root/|[A-Za-z]:\\)"
)

_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
_VER_RE = re.compile(r"V\d+\.\d+(?:\.[0-9]+)?(?:-[A-Z0-9]+)*")


def sha256_16(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest().upper()[:16]


def _clean_md(s: str) -> str:
    s = (s or "").replace("⭐", "").replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", s).strip(" —-·｜|")


def _split_row(line: str) -> list[str]:
    return [_clean_md(c) for c in line.strip().strip("|").split("|")]


def _is_sep_row(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells if c) and bool(cells)


def _valid_date(s: str | None) -> str | None:
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s).isoformat()
    except ValueError:
        return None


def _dates_in(s: str) -> list[str]:
    out = []
    for m in _DATE_RE.findall(s or ""):
        d = _valid_date(m)
        if d:
            out.append(d)
    return out


def _header_date(text: str) -> str | None:
    m = re.search(r"日期\s*[:：]\s*\*{0,2}`?(\d{4}-\d{2}-\d{2})", text)
    if m:
        return _valid_date(m.group(1))
    # 兼容表头行「日期：**2026-12-05**」等加粗变体
    head = "\n".join(text.splitlines()[:8])
    ds = _dates_in(head)
    return ds[0] if ds else None


def _header_version(text: str) -> str | None:
    m = re.search(r"版本\s*[:：]\s*\*{0,2}`?(V[0-9A-Za-z.\-]+)", text)
    return m.group(1).rstrip("`*") if m else None


def _load_nca(nca_path: Path) -> tuple[dict, list]:
    data = yaml.safe_load(nca_path.read_text(encoding="utf-8")) or {}
    meta = data.get("registry_meta") or {}
    records = data.get("records") or []
    return meta, records


def _nca_match_file(records: list, sub_dir: str, filename: str, op_type: str | None = None):
    """在 NCA 登记索引中找登记了指定治理册文件的记录（排除 _archived 路径）。"""
    suffix = f"governance/{sub_dir}/{filename}".replace("\\", "/")
    out = []
    for r in records:
        if str(r.get("status", "")).lower() != "ok":
            continue
        if op_type and r.get("operation_type") != op_type:
            continue
        for f in r.get("files") or []:
            fp = str(f).replace("\\", "/")
            if "/_archived" in fp:
                continue
            if fp.endswith(suffix) or fp == filename:
                out.append(r)
                break
    out.sort(key=lambda r: str(r.get("timestamp", "")))
    return out


def _section_body(text: str, prefix: str) -> str:
    """取 `## <prefix>` 节正文（至下一个 `## ` 或文末）。"""
    m = re.search(rf"^##\s+{re.escape(prefix)}.*$", text, flags=re.M)
    if not m:
        return ""
    start = m.end()
    m2 = re.search(r"^##\s+", text[start:], flags=re.M)
    end = start + m2.start() if m2 else len(text)
    return text[start:end]


def _table_rows(section_md: str) -> tuple[list[str], list[list[str]]]:
    lines = [l for l in section_md.splitlines() if l.strip().startswith("|")]
    if not lines:
        return [], []
    header = _split_row(lines[0])
    rows = []
    for l in lines[1:]:
        cells = _split_row(l)
        if _is_sep_row(cells):
            continue
        rows.append(cells)
    return header, rows


class GovernanceReader:
    def __init__(self, governance_root: Path, nca_meta: dict, nca_records: list, public_docs_dir: Path | None):
        self.root = governance_root
        self.nca_meta = nca_meta
        self.records = nca_records
        self.public_docs_dir = public_docs_dir
        self.sources: list[dict] = []
        self._source_keys: set[str] = set()

    def read_file(self, sub: str, filename: str) -> str:
        return (self.root / sub / filename).read_text(encoding="utf-8")

    def nca_info(self, sub: str, filename: str, op_type: str | None = None) -> dict:
        ms = _nca_match_file(self.records, sub, filename, op_type)
        return {
            "nca_registered": bool(ms),
            "nca_registered_at": str(ms[-1].get("timestamp")) if ms else None,
        }

    def add_source(self, key: str, label: str, sub: str, filename: str, op_type: str | None = None, as_of: str | None = None):
        if key in self._source_keys:
            return
        self._source_keys.add(key)
        p = self.root / sub / filename
        raw = p.read_bytes() if p.exists() else b""
        info = self.nca_info(sub, filename, op_type)
        self.sources.append({
            "key": key,
            "label": label,  # 公开中文标签（⛔ 内部编号）
            "sha256_16": sha256_16(raw) if raw else None,
            "as_of": as_of or info["nca_registered_at"] or None,
            "nca_registered": info["nca_registered"],
            "nca_registered_at": info["nca_registered_at"],
            "ledger_ref": f"{sub}/ 在册原件行（摘要 sha256_16 可核）",
        })

    # -------------------------------------------------- 签批与基线发现
    def _signoff_for_baseline(self, base_stem_no_ext: str, base_text: str) -> list[dict]:
        """找引用了基线件号且宣告 Signed 生效的签批落地件。"""
        m = re.search(r"(TDCA-BASELINE-[A-Z0-9-]+)", base_text[:800])
        base_code = m.group(1) if m else base_stem_no_ext.split("-")[0]
        # 取件号主干（含版本段，不含中文后缀）：从文件名首段 TDCA-BASELINE-... 提取
        m2 = re.match(r"(TDCA-BASELINE-(?:L1SI\d+-)?[A-Z0-9]+(?:-[A-Z0-9]+)*?)(?:-|\.|$)", base_stem_no_ext)
        # 更稳：从文件头「件号：」取
        m3 = re.search(r"件号[：:]\s*\*{0,2}`?(TDCA-BASELINE-[A-Za-z0-9-]+)`?", base_text[:600])
        if m3:
            base_code = m3.group(1)
        out = []
        dec = self.root / "decisions"
        if not dec.is_dir():
            return out
        for f in sorted(dec.glob("TDCA-SIGNOFF-*.md")):
            t = self.read_file("decisions", f.name)
            if base_code not in t:
                continue
            if "Signed" not in t or "生效" not in t:
                continue
            info = self.nca_info("decisions", f.name, "SignOff")
            d = _header_date(t) or (info["nca_registered_at"] or "")[:10] or None
            out.append({
                "filename": f.name,
                "code": base_code,
                "date": d,
                "text": t,
                "nca": info,
            })
        out.sort(key=lambda x: (x["date"] or "", x["nca"]["nca_registered_at"] or ""))
        return out

    def discover_signed_baselines(self) -> list[dict]:
        dec = self.root / "decisions"
        found = []
        if not dec.is_dir():
            return found
        for f in sorted(dec.glob("TDCA-BASELINE-*.md")):
            t = self.read_file("decisions", f.name)
            if "Baseline" not in t and "基线" not in t:
                continue
            # 排除追加件以外的见证/验收/清单类（件头操作类型为 Baseline 者）
            m_op = re.search(r"操作类型[：:]\s*\*{0,2}`?([A-Za-z]+)", t[:800])
            if m_op and m_op.group(1) != "Baseline":
                continue
            s = self._signoff_for_baseline(f.name, t)
            if not s:
                continue
            latest_s = s[-1]
            found.append({
                "filename": f.name,
                "text": t,
                "signoff_filename": latest_s["filename"],
                "effective_at": latest_s["date"],
                "signoff_nca": latest_s["nca"],
                "sha256_16": sha256_16(f.read_bytes()),
            })
        found.sort(key=lambda x: (x["effective_at"] or "", x["filename"]))
        return found

    # -------------------------------------------------- 成员表解析
    def parse_composition(self, base_text: str) -> list[dict]:
        sec2 = _section_body(base_text, "二、")
        _, rows = _table_rows(sec2)
        members = []
        for cells in rows:
            if len(cells) < 4:
                continue
            idx_s, doc_s, ver_s, st_s = cells[0], cells[1], cells[2], cells[3]
            if idx_s.isdigit():
                m_code = re.search(r"(TDCA-[A-Z]+(?:-[A-Z0-9]+)+)", doc_s)
                code_full = m_code.group(1) if m_code else None
                # 稳定族号：去掉 -COMPILED 尾缀，并剥掉末尾版本段（如 -V2.1 不在 code 内则无需）
                fam = code_full
                if fam and fam.endswith("-COMPILED"):
                    fam = fam[: -len("-COMPILED")]
                m_name = re.search(r"[A-Za-z0-9\-]+\s+([^（(·]+)", doc_s)
                name = _clean_md(m_name.group(1)) if m_name else (fam or doc_s)
                ver_m = _VER_RE.search(ver_s)
                if ver_m:
                    version = ver_m.group(0)
                elif "COMPILED" in ver_s:
                    version = "COMPILED"
                else:
                    version = None
                st_clean = st_s.split("（")[0].split("⟵")[0].strip()
                status = "现行" if "现行" in st_clean else (st_clean or None)
                members.append({
                    "id": fam,
                    "name": name,
                    "role": "柱" if ("柱" in doc_s or idx_s == "1") else "成员",
                    "version": version,
                    "status": status or None,
                    "table_code": code_full,
                })
            elif "第六类" in idx_s or "解释" in doc_s:
                # 第六类解释文件之逐件 id 稍后由前件明细补齐
                members.append({
                    "id": "REG-INTERP-CLASS",
                    "name": "官方正式规范解释文件",
                    "role": "第六类",
                    "version": None,
                    "status": st_s.split("（")[0].strip() or None,
                    "table_code": None,
                })
        return members

    def expand_sixth_class(self, signed_list: list, comp: list[dict]) -> tuple[list[dict], list[str]]:
        """第六类逐件码：优先最新基线件明列者，不足则向更早基线件取其明列者（追加维持）。"""
        codes: list[str] = []
        pat = re.compile(r"TDCA-REG-INTERP-[A-Z]+(?:-[A-Z]+)*-\d+")
        for b in reversed(signed_list):  # 最新在前
            for c in pat.findall(b["text"]):
                if c not in codes:
                    codes.append(c)
            if len(codes) >= 2:
                break
        has_class_row = any(m["role"] == "第六类" for m in comp)
        rest = [m for m in comp if m["role"] != "第六类"]
        out = list(rest)
        if has_class_row or codes:
            st_cls = next((m["status"] for m in comp if m["role"] == "第六类"), None) or "维持"
            for c in codes:
                p = self.find_member_file("decisions", c)
                ver = _header_version(p.read_text(encoding="utf-8")) if p else None
                eff = _header_date(p.read_text(encoding="utf-8")) if p else None
                nca_i = self.nca_info("decisions", p.name) if p else {"nca_registered": None}
                out.append({
                    "id": c,
                    "name": c,  # 下方统一补中文短名
                    "role": "第六类",
                    "version": ver,
                    "file_version": ver,
                    "effective": eff,
                    "status": st_cls if p else "未建立",
                    "public": False,
                    "nca_registered": nca_i["nca_registered"],
                    "_doc_file": ("decisions", p.name) if p else None,
                })
        return out, codes

    def find_member_file(self, sub: str, code: str, version_hint: str | None = None) -> Path | None:
        d = self.root / sub
        if not d.is_dir():
            return None
        cands = [p for p in d.glob("*.md") if p.name.startswith(code + "-")]
        if not cands:
            return None
        # 排除追加/签批/解读派生件（主件名含长中文括号说明属正常；优先与版本相符者）
        if version_hint:
            v_short = re.match(r"V\d+\.\d+", version_hint)
            if v_short:
                exact = [p for p in cands if f"-{v_short.group(0)}-" in p.name or p.name.startswith(f"{code}-{v_short.group(0)}-")]
                if exact:
                    cands = exact
        # 取 NCA 最近登记且非 _archived 者；并列取文件名较长（含完整题名）者
        def _key(p: Path):
            info = self.nca_info(sub, p.name)
            return (info["nca_registered_at"] or "", p.stat().st_size)

        return sorted(cands, key=_key)[-1]

    # -------------------------------------------------- 柱现行版与成员明细补全
    def current_pillar(self) -> dict:
        doc_dir = self.root / "documents"
        dec_dir = self.root / "decisions"
        best = None
        if doc_dir.is_dir() and dec_dir.is_dir():
            signoffs = []
            for sf in dec_dir.glob("TDCA-SIGNOFF-*.md"):
                st = self.read_file("decisions", sf.name)
                if "TDCA-STD-INSTITUTION-GOVERNANCE-001" not in st:
                    continue
                if "唯一现行版" not in st or "生效" not in st:
                    continue
                info = self.nca_info("decisions", sf.name, "SignOff")
                signoffs.append((sf.name, st, _header_date(st), info))
            # 解析柱候选版本号（按 Vx.y 数值排序）
            def _vkey(v: str):
                m = re.match(r"V(\d+)\.(\d+)", v)
                return (int(m.group(1)), int(m.group(2))) if m else (0, 0)

            cands: dict[str, Path] = {}
            for pf in doc_dir.glob("TDCA-STD-INSTITUTION-GOVERNANCE-001-*.md"):
                m = re.match(r"TDCA-STD-INSTITUTION-GOVERNANCE-001-(V\d+\.\d+)", pf.name)
                if m:
                    cands[m.group(1)] = pf
            for ver, pf in cands.items():
                matched = [s for s in signoffs if ver in s[1]]
                if not matched:
                    continue
                s = sorted(matched, key=lambda x: (x[2] or "", x[3]["nca_registered_at"] or ""))[-1]
                eff = _header_date(pf.read_text(encoding="utf-8")) or s[2]
                rec = {
                    "id": "TDCA-STD-INSTITUTION-GOVERNANCE-001",
                    "version": ver,
                    "effective_at": eff,
                    "signed": s[3]["nca_registered"],
                    "signoff_filename": s[0],
                    "doc_filename": pf.name,
                    "signoff_sha256_16": sha256_16(s[1].encode("utf-8")),
                    "_doc_sha256_16": sha256_16(pf.read_bytes()),
                    "_sort": (_vkey(ver), s[2] or ""),
                }
                if best is None or rec["_sort"] > best["_sort"]:
                    best = rec
        if best is None:
            return {"id": "TDCA-STD-INSTITUTION-GOVERNANCE-001", "version": None, "effective_at": None, "signed": False}
        best.pop("_sort", None)
        return best

    def fill_member_details(self, m: dict) -> dict:
        fam = m.get("id")
        if not fam or m.get("role") == "第六类":
            return m
        # 柱用现行签批版文件；其余按族号找 documents 主件
        p = None
        if m["role"] == "柱":
            cp = self.current_pillar()
            if cp.get("doc_filename"):
                cand = self.root / "documents" / cp["doc_filename"]
                if cand.exists() and m.get("version") and m["version"] in cand.name:
                    p = cand
        if p is None:
            p = self.find_member_file("documents", fam, m.get("version"))
        if p is None:
            m.update({"effective": None, "status": "未建立", "public": False})
            return m
        txt = p.read_text(encoding="utf-8")
        sub = p.parent.name
        m["effective"] = _header_date(txt)
        m["file_version"] = _header_version(txt)
        head = "\n".join(txt.splitlines()[:12])
        is_nonpub = any(k in head for k in ("⛔ 非对外", "⛔ 零对外", "⛔ 不发布", "⛔ 非对外", "⛔ 外发", "⛔ 不对外", "零对外动作", "非对外"))
        m["public"] = False if is_nonpub else self._in_public_docs(fam)
        info = self.nca_info(sub, p.name)
        m["nca_registered"] = info["nca_registered"]
        if m.get("effective") is None:
            m["effective"] = (info["nca_registered_at"] or "")[:10] or None
        # 柱状态由签批与生效标记判；其余成员保留基线表「态」栏口径（维持）
        if m["role"] == "柱":
            cp = self.current_pillar()
            m["status"] = "现行" if (cp.get("signed") and cp.get("version") == m.get("version")) else "未建立"
        m["_doc_file"] = (sub, p.name)
        return m

    def _in_public_docs(self, fam: str) -> bool:
        if not self.public_docs_dir or not self.public_docs_dir.is_dir():
            return False
        return any(fam in p.name for p in self.public_docs_dir.rglob("*") if p.is_file())

    # -------------------------------------------------- 现行性台账计数
    def parse_currentness_ledger(self, ledger_path: Path | None) -> dict:
        if ledger_path is None or not ledger_path.exists():
            return {
                "ok": False, "current": None, "pending": None, "rows_total": None,
                "ledger_version": None, "ledger_as_of": None, "retired": None, "name_conflicts": None,
            }
        raw = ledger_path.read_bytes()
        text = raw.decode("utf-8")
        mv = re.search(r"版本\s*[：:]\s*\*{0,2}`?(V[0-9A-Za-z.\-]+)", text[:400])
        ledger_version = mv.group(1).rstrip("`*") if mv else None
        all_dates = _dates_in(text)
        ledger_as_of = max(all_dates) if all_dates else None
        # 解析含「版本」或「现值」栏的明细表（排除「栏位说明」「指针栏」）
        current = 0
        pending = 0
        rows_total = 0
        for sec in re.split(r"^##\s+", text, flags=re.M)[1:]:
            header, rows = _table_rows(sec)
            h_join = " ".join(header)
            if ("版本" not in h_join and "现值" not in h_join) or ("件" not in h_join):
                continue
            if "站上净版" in h_join or "内容" in h_join:
                continue
            for cells in rows:
                if len(cells) < 2:
                    continue
                item_s, ver_s = cells[0], cells[1]
                if not item_s or item_s in ("件（族／件名）", "件"):
                    continue
                rows_total += 1
                joined = " ".join(cells)
                is_noncur = ("非现行" in joined) or ("DRAFT" in ver_s.upper()) or ("PENDING" in ver_s.upper()) or ("待签" in ver_s)
                if is_noncur:
                    pending += 1
                else:
                    current += 1
        return {
            "ok": rows_total > 0,
            "current": current if rows_total else None,
            "pending": pending if rows_total else None,
            "rows_total": rows_total if rows_total else None,
            "ledger_version": ledger_version,
            "ledger_as_of": ledger_as_of,
            # 台账未立项跟踪之维度：⛔ 以 0 冒充 → None（前端显示「未建立」）
            "retired": None,
            "name_conflicts": None,
            "sha256_16": sha256_16(raw),
        }

    # -------------------------------------------------- 汇总投影
    def build(self, ledger_path: Path | None) -> dict:
        signed = self.discover_signed_baselines()
        cp = self.current_pillar()
        # 现行柱来源登记（公开标签去内部编号）
        if cp.get("signoff_filename") and (self.root / "decisions" / cp["signoff_filename"]).exists():
            self.add_source("pillar_signoff", "制度治理规范现行版签批落地件", "decisions", cp["signoff_filename"], "SignOff", cp.get("effective_at"))
            self.add_source("pillar_doc", "制度治理规范（现行人读版）", "documents", cp["doc_filename"], None, cp.get("effective_at"))

        ledger = self.parse_currentness_ledger(ledger_path)

        if not signed:
            return {
                "schema": "governance-baseline-projection/1",
                "projection_built_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
                "nca_registry_as_of": self.nca_meta.get("generated_at"),
                "data_complete": False,
                "missing_reasons": ["未见具签批生效记录的基线换柱件"],
                "baseline": None,
                "pillar": {"id": cp.get("id"), "version": cp.get("version"), "effective_at": cp.get("effective_at"), "signed": cp.get("signed", False)},
                "members": [],
                "ledger": ledger,
                "last_check_base": None,
                "cycle_rule": None,
                "sources": self.sources,
                "extra_interp_unlisted": None,
            }

        latest = signed[-1]
        b_text = latest["text"]
        comp = self.parse_composition(b_text)
        comp = [self.fill_member_details(m) for m in comp]
        members, interp_codes = self.expand_sixth_class(signed, comp)
        # 补第六类中文短名（从文件题头 # ... · **中文名** 提取）
        for m in members:
            if m["role"] == "第六类" and m.get("_doc_file"):
                t = self.read_file(*m["_doc_file"])
                title_line = t.splitlines()[0] if t.splitlines() else ""
                mt = re.search(r"·\s*\*{2}([^*·]+)\*{2}", title_line)
                if mt:
                    m["name"] = _clean_md(mt.group(1))
                elif m["id"] == "TDCA-REG-INTERP-ANCHOR-TOKEN-001":
                    m["name"] = "身份锚点与令牌层级对应解释文件"
                elif m["id"] == "TDCA-REG-INTERP-EXEC-ASSET-001":
                    m["name"] = "制度执行与资产使用分野解释文件"
                self.add_source(f"member_{m['id']}", f"基线第六类成员：{m['name']}", m["_doc_file"][0], m["_doc_file"][1], None, m.get("effective"))
            elif m.get("_doc_file"):
                self.add_source(f"member_{m['id']}", f"基线成员件：{m['name']}", m["_doc_file"][0], m["_doc_file"][1], None, m.get("effective"))

        # 登记本基线源与签批源（来源时间取文件数据时点／登记时点）
        b_asof_sec = _section_body(b_text, "三、")
        _, b_meta_rows = _table_rows(b_asof_sec)
        as_of_val = None
        next_review = None
        for cells in b_meta_rows:
            if len(cells) < 2:
                continue
            k, v = _clean_md(cells[0]), _clean_md(cells[1])
            if k == "as_of":
                ds = _dates_in(v)
                as_of_val = ds[0] if ds else None
            elif k.lower() == "next_review":
                ds = _dates_in(v)
                next_review = _valid_date(ds[0]) if ds else None

        self.add_source("baseline_doc", "制度新基线换柱追加件（已签批）", "decisions", latest["filename"], "Baseline", as_of_val)
        self.add_source("baseline_signoff", "制度新基线换柱签批落地件", "decisions", latest["signoff_filename"], "SignOff", latest["effective_at"])
        if ledger_path is not None and ledger_path.exists():
            self.sources.append({
                "key": "currentness_ledger",
                "label": "现行性登记台账（在登行口径）",
                "sha256_16": ledger.get("sha256_16"),
                "as_of": ledger.get("ledger_as_of"),
                "nca_registered": None,
                "nca_registered_at": None,
                "ledger_ref": "governance/registers/ 现行性登记台账 明细表行",
            })

        # 成员原件公开性质汇总（判据细节与过程件内号不下放）
        for m in members:
            m.pop("_doc_file", None)
            m.pop("table_code", None)
            # 公开 member 白名单字段：id（族码，无会话号）、name、role、version、effective、status、public
            m.setdefault("effective", None)
            m.setdefault("public", False)
            m.setdefault("file_version", None)
            m.setdefault("nca_registered", None)

        # 第六类在册未逐件入基明列计数（实算）
        dec = self.root / "decisions"
        all_interp_fams = set()
        if dec.is_dir():
            fam_pat = re.compile(r"(TDCA-REG-INTERP-[A-Z]+(?:-[A-Z]+)*-\d+)")
            for p in dec.glob("TDCA-REG-INTERP-*.md"):
                fm = fam_pat.search(p.name)
                if fm:
                    all_interp_fams.add(fm.group(1))
        extra_interp = len(all_interp_fams - set(interp_codes))

        # 基线展示版本：由柱版本派生（如 V2.1-FROZEN → V2.1；无柱版本则 None）
        b_ver = None
        if comp and comp[0].get("version"):
            vm = re.match(r"V\d+\.\d+", comp[0]["version"])
            b_ver = vm.group(0) if vm else comp[0]["version"]

        pillar_block = {
            "id": cp.get("id"),
            "version": cp.get("version"),
            "effective_at": cp.get("effective_at"),
            "signed": bool(cp.get("signed")),
            "current": None,
            # 注意：current 由网关按「基线载柱版本 vs 现行柱版本」实时比对计算；
            # 此处先给基线所载柱版本，网关覆写为 bool 结果
            "baseline_pillar_version": comp[0].get("version") if comp else None,
        }

        cycle_rule = self.parse_cycle_rule()

        missing_reasons = []
        if cp.get("version") is None:
            missing_reasons.append("未解析到现行柱签批版本")

        data_complete = bool(latest.get("signoff_nca", {}).get("nca_registered")) and not missing_reasons

        return {
            "schema": "governance-baseline-projection/1",
            "projection_built_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat(timespec="seconds"),
            "nca_registry_as_of": self.nca_meta.get("generated_at"),
            "data_complete": data_complete,
            "missing_reasons": missing_reasons,
            "baseline": {
                "id": "TDCA-BASELINE",
                "name": "制度新基线",
                "version": b_ver,
                "effective_at": latest.get("effective_at"),
                "next_review": next_review,
                "signed": bool(latest.get("signoff_nca", {}).get("nca_registered")),
                "digest": "sha256:" + latest["sha256_16"],
                "as_of": as_of_val or latest.get("effective_at"),
            },
            "pillar": pillar_block,
            "members": members,
            "counts": {
                "current": ledger.get("current"),
                "retired": None,
                "pending": ledger.get("pending"),
                "name_conflicts": None,
            },
            "counts_meta": {
                "ledger_version": ledger.get("ledger_version"),
                "ledger_as_of": ledger.get("ledger_as_of"),
                "ledger_rows": ledger.get("rows_total"),
                "scope": "现行性登记台账在登行（非制度本体全量分母）",
                "retired_note": "现行性台账未设退役状态栏，退役计数未建立（不以 0 冒充）",
                "name_conflicts_note": "现行性台账未设同名冲突栏，计数未建立（不以 0 冒充）",
                "pending_note": "待定计数含台账内自标 DRAFT／非现行行；台账另载三族待登未给件数",
            },
            "last_check_base": {
                "at": as_of_val or latest.get("effective_at"),
                "ledger_as_of": ledger.get("ledger_as_of"),
            },
            "cycle_rule": cycle_rule,
            "extra_interp_unlisted": extra_interp,
            "sources": self.sources,
        }

    def parse_cycle_rule(self) -> dict | None:
        am = self.root / "amendments"
        if not am.is_dir():
            return None
        for p in sorted(am.glob("TDCA-AMEND-*BASELINECHK-*.md")):
            t = p.read_text(encoding="utf-8")
            if "TR-1" in t and "TR-2" in t and "TR-3" in t and "月度" in t:
                d = _header_date(t) or (_dates_in(t[:600]) or [None])[0]
                self.add_source("cycle_amend", "对表周期与触发线落定追加件", "amendments", p.name, "Amendment", d)
                return {
                    "mode": "月度＋三触发",
                    "workday_limit": 3 if "3" in t else None,
                    "trigger_defs": {
                        "TR-1": "制度本体清单新增或移除合计达阈值",
                        "TR-2": "任一制度族换版且已生效",
                        "TR-3": "对外可见面增／删／改",
                    },
                    "as_of": d,
                }
        return None


def assert_public_clean(obj) -> None:
    blob = json.dumps(obj, ensure_ascii=False)
    hits = PUBLIC_FORBIDDEN.findall(blob)
    if hits:
        raise ValueError(f"公开投影命中内部编号/禁出模式: {sorted(set(hits))[:5]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--nca-registry", required=True, type=Path)
    ap.add_argument("--governance-root", required=True, type=Path)
    ap.add_argument("--currentness-ledger", type=Path, default=None)
    ap.add_argument("--public-docs-dir", type=Path, default=None)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()

    meta, records = _load_nca(args.nca_registry)
    reader = GovernanceReader(args.governance_root, meta, records, args.public_docs_dir)
    proj = reader.build(args.currentness_ledger)
    assert_public_clean(proj)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(proj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"OK wrote {args.out} ({args.out.stat().st_size} B), sources={len(proj.get('sources', []))}, data_complete={proj.get('data_complete')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
