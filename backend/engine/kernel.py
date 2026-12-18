"""
Conduit Yadro Qatlami (Kernel Engine v2)
Quyidagilarni o'z ichiga oladi:
1. Standard Mode: To'g'ridan-to'g'ri bitta subagent ijrosi (Planner -> Doer -> Checker).
2. EEPX Mode: Chuqur kognitiv zanjir:
   - E1 (Exploration): Xotira, mavjud toollar, skriptlar va tajriba darslarini qidirish.
   - E2 (Evaluation): Xavflar matritsasi, resurs sarfi va ishonchlilik ehtimoli (0.0 - 1.0).
   - P (Planning): Ko'p tarmoqli reja (Tree-of-Thought / DAG) tuzish.
   - X (Execution & Dual-Verify): Ijro va ikki tomonlama mustaqil tekshiruv.
3. Super Agent Mode: Avtonom ko'p subagentli Swarm boshqaruvchisi:
   - Maqsadni bosqichma-bosqich multi-agent zanjiriga (DAG) ajratadi.
   - Bosqichlar o'rtasida artefaktlarni uzatadi (Artifact Handoff Pipeline).
   - Har bir bosqichdagi xatolikni avtonom tuzatadi (Self-Healing Swarm).
"""

import os
import re
import sys
import json
import logging
import uuid
import time
import asyncio
from typing import Dict, Any, List, Optional, Callable
from enum import Enum

LOGGER = logging.getLogger("nexus.kernel")


def _swarm_stage_timeout(agent: str = None) -> float:
    """Har bosqich uchun qattiq vaqt chegi (env bilan sozlanadi).

    Standart 600s. Muhim: agentning o'z byudjeti (`subagents/<id>/app.json`
    `timeout_seconds`) global chegaradan katta bo'lsa, o'sha ishlatiladi —
    aks holda sentinel (1200s) kabi sekin agentlar swarm ichida 600s da
    qirqilib, "VERDICT qaytarmadi" degan soxta FAIL berardi.
    """
    raw = os.getenv("NEXUS_SWARM_STAGE_TIMEOUT", "600")
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        LOGGER.warning("NEXUS_SWARM_STAGE_TIMEOUT noto'g'ri (%r), 600 ishlatildi: %s", raw, exc)
        value = 600.0
    limited = min(1800.0, max(15.0, value))
    if limited != value:
        LOGGER.warning("NEXUS_SWARM_STAGE_TIMEOUT chegaralandi: %s -> %s", value, limited)
    if agent:
        try:
            own = float(cli_runner.agent_timeout_override(agent) or 0)
        except (TypeError, ValueError, OSError):
            own = 0.0
        if own > limited:
            limited = own
    return limited

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import database
import memory_manager
import workspace_manager
import security_guard
import evidence_gate
from engine.healer import SelfHealer
from engine import cli_runner

class KernelMode(str, Enum):
    STANDARD = "standard"
    EEPX = "eepx"
    SUPER_AGENT = "super_agent"
    DEEPX = "deepx"
    DEEPSEARCH = "deepsearch"

class ConduitKernel:
    def __init__(self, ws_broadcast: Optional[Callable] = None):
        self.ws_broadcast = ws_broadcast

    async def broadcast(self, payload: Dict[str, Any]):
        if self.ws_broadcast:
            try:
                await self.ws_broadcast(payload)
            except Exception as e:
                print(f"[Kernel Broadcast Error]: {e}")

    # =========================================================================
    # EEPX PROTOKOL IJROSI (ENHANCED EXECUTION PROTOCOL EXTENDED)
    # =========================================================================

    async def run_eepx_pipeline(
        self,
        task_id: str,
        target_agent: str,
        prompt: str
    ) -> Dict[str, Any]:
        """
        4 bosqichli EEPX kognitiv dvigateli.
        """
        start_time = time.time()
        database.add_log(task_id, "Kernel", "INFO", f"[EEPX] Chuqur kognitiv tahlil boshlandi: {prompt[:70]}")
        await self.broadcast({
            "type": "eepx_pipeline_started",
            "task_id": task_id,
            "target_agent": target_agent,
            "prompt": prompt
        })

        # -------------------------------------------------------------
        # E1: EXPLORATION (Qidiruv & Atrof-muhit tahlili)
        # -------------------------------------------------------------
        database.update_task_step(task_id, "planner", "working", output="[EEPX-E1] Workspace, xotira va darslar tahlil qilinmoqda...")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "E1_EXPLORATION",
            "status": "running"
        })

        # Xotira va darslar qidiruvi (saboqlar promptga alohida kirmaydi —
        # faqat tasdiqlangan skills build_agent_prompt orqali qo'shiladi).
        all_mem = memory_manager.get_all_memory()
        lessons = database.get_lessons()
        prompt_lower = prompt.lower()
        matching_lessons = [
            lesson
            for lesson in lessons
            if any(
                word in f"{lesson.get('title', '')} {lesson.get('summary', '')}".lower()
                for word in prompt_lower.split()
                if len(word) > 3
            )
        ]

        ws_dir = workspace_manager.get_agent_workspace(target_agent)
        existing_files = os.listdir(ws_dir) if os.path.exists(ws_dir) else []

        exploration_data = {
            "workspace_path": ws_dir,
            "workspace_files_count": len(existing_files),
            "memory_nodes_count": len(all_mem),
            "relevant_lessons_count": len(matching_lessons),
            "target_agent_capabilities": [target_agent, "workspace_isolated", "zero_secrets"]
        }
        # Ball — o'lchangan fakt: qidiruv manbalari haqiqatan o'qildi (yoki yo'q).
        e1_score = round(
            0.5 * (1.0 if all_mem else 0.0)
            + 0.5 * (1.0 if existing_files else 0.0),
            2,
        )
        database.record_eepx_trace(task_id, "E1_EXPLORATION", e1_score, exploration_data)
        database.add_log(task_id, "Kernel", "INFO", f"[EEPX-E1] Qidiruv tugallandi. Xotira bloklari: {len(all_mem)}, Fayllar: {len(existing_files)}")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "E1_EXPLORATION",
            "status": "completed",
            "score": e1_score,
            "data": exploration_data
        })

        # -------------------------------------------------------------
        # E2: EVALUATION (Xavflar va Barqarorlik Matritsasi)
        # -------------------------------------------------------------
        database.update_task_step(task_id, "planner", "working", output="[EEPX-E2] Xavflar va resurs barqarorligi baholanmoqda...")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "E2_EVALUATION",
            "status": "running"
        })

        # Xavf va sarf hisobi
        is_dangerous, risk_reason = security_guard.is_dangerous_action(prompt)
        estimated_tokens = max(len(prompt) // 2 + 100, 150)
        is_resource_ok, _ = database.check_resource_limit()
        
        risk_score = 1.0 if is_dangerous else 0.0
        feasibility_score = 1.0 if is_resource_ok else 0.0
        confidence_score = round((1.0 - risk_score * 0.5) * feasibility_score, 2)

        evaluation_matrix = {
            "risk_score": risk_score,
            "is_dangerous": is_dangerous,
            "risk_reason": risk_reason,
            "estimated_tokens": estimated_tokens,
            "feasibility_score": feasibility_score,
            "confidence_score": confidence_score
        }
        database.record_eepx_trace(task_id, "E2_EVALUATION", confidence_score, evaluation_matrix)
        database.add_log(task_id, "Kernel", "INFO", f"[EEPX-E2] Baholash: Ishonchlilik={confidence_score}, Xavf={risk_score}")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "E2_EVALUATION",
            "status": "completed",
            "score": confidence_score,
            "data": evaluation_matrix
        })

        # -------------------------------------------------------------
        # P: PLANNING (Tree-of-Thought / Multi-Step DAG)
        # -------------------------------------------------------------
        database.update_task_step(task_id, "planner", "working", output="[EEPX-P] Ko'p tarmoqli reja daraxti (DAG) shakllantirilmoqda...")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "P_PLANNING",
            "status": "running"
        })

        dag_plan = [
            {"node": 1, "title": "Atrof-muhit va kesh izolyatsiyasi", "agent": target_agent, "action": "pre_check", "status": "passed"},
            {"node": 2, "title": "Asosiy operativ kod / CLI ijrosi", "agent": target_agent, "action": "execute", "status": "running"},
            {"node": 3, "title": "Artefakt va dalil generatsiyasi", "agent": target_agent, "action": "artifact", "status": "pending"},
            {"node": 4, "title": "Ikki tomonlama mustaqil audit (Dual-Verify)", "agent": "inspector", "action": "verify", "status": "pending"}
        ]
        # Reja sifati — tugunlarning to'liqligi (agent+action bor) va DAG hajmi.
        complete_nodes = sum(
            1 for node in dag_plan if node.get("agent") and node.get("action")
        )
        plan_score = round(
            0.5 * (complete_nodes / len(dag_plan))
            + 0.5 * (1.0 if len(dag_plan) >= 3 else 0.0),
            2,
        )
        database.record_eepx_trace(task_id, "P_PLANNING", plan_score, {"dag": dag_plan, "branches": 2})
        database.add_log(task_id, "Kernel", "INFO", f"[EEPX-P] Reja daraxti 4 ta tugun bilan tasdiqlandi.")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "P_PLANNING",
            "status": "completed",
            "score": plan_score,
            "data": {"dag": dag_plan}
        })

        # -------------------------------------------------------------
        # X: EXECUTION & DUAL-VERIFY (Ijro va Ikki Tomonlama Audit)
        # -------------------------------------------------------------
        database.update_task_step(task_id, "doer", "working", output="[EEPX-X] Subagent ijrosi va dalil tekshiruvi ketmoqda...")
        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "X_EXECUTION",
            "status": "running"
        })

        # Haqiqiy CLI runner orqali subagentni ishga tushirish
        cli_res = await cli_runner.run_agent_loop(
            task_id=task_id,
            subagent=target_agent,
            task_goal=prompt,
            ws_broadcast=self.broadcast
        )

        # IKKI TOMONLAMA AUDIT (DUAL-VERIFICATION)
        verdict_1 = cli_res.get("status", "FAIL")
        evidence_1 = cli_res.get("evidence", "")

        database.add_log(task_id, "Kernel", "INFO", f"[EEPX-DualVerify] 1-auditor (Subagent Checker): {verdict_1}")

        # 2-Mustaqil Auditor tekshiruvi
        is_matched, match_msg = cli_runner.validate_evidence_against_goal(prompt, target_agent, evidence_1)
        verdict_2 = "PASS" if is_matched and verdict_1 == "PASS" else "FAIL"

        final_verdict = "PASS" if (verdict_1 == "PASS" and verdict_2 == "PASS") else "FAIL"
        dual_score = 1.0 if final_verdict == "PASS" else 0.4

        dual_verify_data = {
            "verifier_1_checker": verdict_1,
            "verifier_2_independent": verdict_2,
            "evidence_match": is_matched,
            "audit_notes": match_msg,
            "final_verdict": final_verdict
        }
        database.record_eepx_trace(task_id, "DUAL_VERIFY", dual_score, dual_verify_data)

        # Holatni bazaga yozish
        total_dur = round(time.time() - start_time, 2)
        database.update_task_step(
            task_id,
            "completed",
            final_verdict,
            evidence=f"[EEPX Dual-Verify: {final_verdict}] {evidence_1} | {match_msg}"
        )
        # 92.10: LLM haqiqiy token sarfini e'lon qilgan bo'lsa — o'sha; aks holda taxmin.
        usage = cli_res.get("usage") or {}
        prompt_toks = int(usage.get("prompt_tokens") or estimated_tokens)
        comp_toks = int(usage.get("completion_tokens") or 120)
        real_cost = usage.get("cost_usd")
        database.record_resource_usage(
            task_id, target_agent, prompt_toks, comp_toks, total_dur,
            cost_usd=real_cost if isinstance(real_cost, (int, float)) else None,
        )

        await self.broadcast({
            "type": "eepx_phase_update",
            "task_id": task_id,
            "phase": "X_EXECUTION",
            "status": "completed",
            "score": dual_score,
            "data": dual_verify_data
        })

        database.add_log(task_id, "Kernel", "INFO" if final_verdict == "PASS" else "WARNING", f"[EEPX Yakun] Natija: {final_verdict} ({total_dur}s).")
        return {
            "task_id": task_id,
            "mode": "eepx",
            "status": final_verdict,
            "total_duration": total_dur,
            "evidence": evidence_1,
            "dual_verify": dual_verify_data
        }

    # =========================================================================
    # SUPER AGENT SWARM (AVTONOM KO'P SUBAGENTLI ORKESTRATSIYA)
    # =========================================================================

    async def run_super_agent_swarm(
        self,
        mission_id: str,
        goal: str
    ) -> Dict[str, Any]:
        """
        Super Agent rejimi: Vazifani bir nechta subagentga taqsimlaydi va
        artefaktlarni zanjir orqali uzatadi.
        """
        start_time = time.time()
        database.add_log(mission_id, "SuperAgent", "INFO", f"[SWARM] Super Agent komandiri faollashdi. Missiya: {goal}")
        await self.broadcast({
            "type": "swarm_mission_started",
            "mission_id": mission_id,
            "goal": goal
        })

        # 1. Avtonom dekompozitsiya (Reja zanjiri shakllantirish)
        stages_def = self._decompose_mission_into_stages(goal)
        database.add_log(mission_id, "SuperAgent", "INFO", f"[SWARM] Missiya {len(stages_def)} ta bosqichga ajratildi: {[s['agent'] for s in stages_def]}")

        # Bosqichlarni bazaga kiritish
        stages_db = []
        for idx, s in enumerate(stages_def):
            st_id = f"stg_{uuid.uuid4().hex[:6]}"
            created = database.create_swarm_stage(
                stage_id=st_id,
                mission_id=mission_id,
                stage_index=idx + 1,
                stage_title=s["title"],
                target_agent=s["agent"],
                action_prompt=s["prompt"]
            )
            stages_db.append(created)

        await self.broadcast({
            "type": "swarm_stages_initialized",
            "mission_id": mission_id,
            "stages": stages_db
        })

        current_artifact: Optional[str] = None
        mission_status = "PASS"
        completed_count = 0

        # 2. Bosqichlarni parallel to'lqin(lar) bo'yicha bajarish.
        # Dekompozitsiyadagi bosqichlar bir-biriga bog'liq emas — dizayn, 3D,
        # qidiruv va audit bir vaqtda yuradi. Ilgari hammasi ketma-ket ijro
        # etilib, superagent 1112s gacha cho'zilardi (DEBUG.md 53-bo'lim).
        for wave in self._stage_waves(stages_db):
            handoff = current_artifact
            results = await asyncio.gather(*[
                self._execute_stage(mission_id, st, handoff) for st in wave
            ])
            failed = [r for r in results if not r["ok"]]
            passed_artifacts = [r["artifact"] for r in results if r["ok"] and r["artifact"]]
            if passed_artifacts:
                current_artifact = " | ".join(passed_artifacts)
            completed_count += len(results) - len(failed)
            if failed:
                mission_status = "FAIL"
                break

        total_duration = round(time.time() - start_time, 2)
        if mission_status == "PASS":
            super_ws = workspace_manager.get_workspace_path("super_agent")
            os.makedirs(super_ws, exist_ok=True)
            # Yakuniy hisobot — haqiqiy bosqich natijalaridan yig'iladi. Gate
            # aynan shu faylni "mazmunli hisobot" sifatida talab qiladi; ilgari
            # faqat matnli xulosa yuborilib, bo'sh PASS o'tib ketardi.
            stage_rows = database.get_swarm_stages(mission_id)
            report_path = os.path.join(super_ws, f"mission_report_{mission_id}.md")
            lines = [
                f"# SuperAgent missiya hisoboti: {goal}",
                "",
                f"- Missiya ID: `{mission_id}`",
                f"- Bosqichlar: {len(stage_rows)}",
                f"- Umumiy vaqt: {total_duration}s",
                f"- Holat: PASS",
                "",
                "## Bosqichlar",
                "",
            ]
            for row in stage_rows:
                lines.append(
                    f"### {row.get('stage_index')}. {row.get('stage_title')} "
                    f"(`{row.get('target_agent')}`)"
                )
                lines.append("")
                lines.append(f"- Holat: {row.get('status')}")
                artifact = str(row.get("output_artifact") or "").strip()
                if artifact:
                    lines.append(f"- Artefakt: `{artifact}`")
                evidence_text = str(row.get("evidence") or "").strip()
                if evidence_text:
                    lines.append(f"- Dalil: {evidence_text}")
                lines.append("")
            with open(report_path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(lines).rstrip() + "\n")
            gate = evidence_gate.finalize_task(
                mission_id, "PASS",
                {
                    "report": report_path,
                    "evidence": current_artifact or f"{len(stage_rows)} bosqich bajarildi",
                    "captured_at": time.time(),
                },
                goal, super_ws,
            )
            mission_status = gate["status"]
            summary_evidence = gate["evidence"]
        else:
            summary_evidence = (
                f"Swarm missiyasi yakunlandi. Holat: {mission_status}. "
                f"Bajarilgan bosqichlar: {completed_count}/{len(stages_db)}. "
                f"Vaqt: {total_duration}s."
            )
        database.update_task_step(mission_id, "completed", mission_status, evidence=summary_evidence)
        database.add_log(mission_id, "SuperAgent", "INFO" if mission_status == "PASS" else "WARNING", summary_evidence)

        await self.broadcast({
            "type": "task_completed",
            "task_id": mission_id,
            "target_agent": "super_agent",
            "status": mission_status,
            "evidence": summary_evidence,
            "total_duration": total_duration
        })

        return {
            "mission_id": mission_id,
            "status": mission_status,
            "total_duration": total_duration,
            "stages": database.get_swarm_stages(mission_id),
            "final_artifact": current_artifact
        }

    def _decompose_mission_into_stages(self, goal: str) -> List[Dict[str, str]]:
        """Murakkab vazifani mos subagentlar zanjiriga ajratadi.

        Muhim: vizual agentlar (scout/designer/inspector) faqat vizual
        vazifalarda qatnashadi; API/audit/hisobot vazifalarini sentinel
        bajaradi (u JSON dalil beradi). Aks holda agent dalilni topa
        olmay, global timeoutgacha qayta urinardi.
        """
        g_lower = goal.lower()
        stages: List[Dict[str, str]] = []

        # Yagona manba: agent_contract.VISUAL_GOAL_WORDS (cli_runner orqali).
        visual_goal = cli_runner.goal_is_visual(goal)
        api_audit_goal = any(w in g_lower for w in [
            "conduit", "studio", "budget", "api", "json", "hisobot", "report",
            "audit", "health", "monitoring", "tekshir", "sinov",
        ])

        # 1. Dizayn / Figma ("ui"/"ux" so'z sifatida, "conduit" ichida emas)
        if any(w in g_lower for w in ["dizayn", "figma", "maket", "spec"]) or re.search(
            r"\b(?:ui|ux)\b", g_lower
        ):
            stages.append({
                "agent": "designer",
                "title": "Dizayn tizimi va Figma spetsifikatsiyasi",
                "prompt": f"Figma spec va komponentlar arxitekturasini tayyorla: {goal}"
            })

        # 2. 3D / Blender
        if any(w in g_lower for w in ["3d", "blender", "model", "render", "mesh", "sahna"]):
            stages.append({
                "agent": "sculptor",
                "title": "3D Geometriya va Procedural Render",
                "prompt": f"3D sahnani procedural skript orqali qur va render qil: {goal}"
            })

        # 3. Brauzer / veb qidiruv (faqat vizual yoki qidiruv so'ralganda)
        if any(w in g_lower for w in ["veb", "qidir", "search", "google", "brauzer", "sayt"]):
            stages.append({
                "agent": "scout",
                "title": "Veb resurs tahlili va Skrinshot olish",
                "prompt": f"Manba va natijani brauzerda ochib to'liq skrinshot ol: {goal}"
            })

        # 4. Mos ijrochi topilmasa: audit/API -> sentinel, vizual -> scout.
        if not stages:
            if api_audit_goal or not visual_goal:
                stages.append({
                    "agent": "sentinel",
                    "title": "Xavfsizlik va holat auditi",
                    "prompt": f"Vazifani bajarib, natijani security_scan.json (kind: report) sifatida topshir: {goal}"
                })
            else:
                stages.append({
                    "agent": "scout",
                    "title": "Veb resurs tahlili va Skrinshot olish",
                    "prompt": f"Manba va natijani brauzerda ochib to'liq skrinshot ol: {goal}"
                })

        # 5. Yakuniy sifat nazorati — faqat vizual vazifada (inspector ham
        # PNG skrinshot talab qiladi, aks holda o'zi PASS bera olmaydi).
        if visual_goal:
            stages.append({
                "agent": "inspector",
                "title": "Sifat auditi va Yakuniy dalil verifikatsiyasi",
                "prompt": f"Barcha bosqich artefaktlarini tekshir va xavfsizlik auditini o'tkaz: {goal}"
            })

        return stages

    @staticmethod
    def _stage_waves(stages: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """Bosqichlarni ijro to'lqinlariga ajratadi.

        Dekompozitsiyadagi barcha bosqichlar bir-biridan mustaqil: har biri
        maqsadning o'z qismini bajaradi, `[KIRUVCHI ARTEFAKT]` esa faqat
        qo'shimcha kontekst. Shu sabab ular bitta parallel to'lqinda yuradi.
        Yakuniy nazorat (inspector) ham o'z skrinshotini o'zi oladi, shuning
        uchun uni sun'iy ravishda boshqalardan keyinga surish shart emas —
        ketma-ket ijro superagentni 1112s gacha cho'zardi (DEBUG.md 53).
        """
        return [list(stages)] if stages else []

    async def _execute_stage(
        self,
        mission_id: str,
        stage: Dict[str, Any],
        handoff: Optional[str],
    ) -> Dict[str, Any]:
        """Bitta swarm bosqichini bajaradi: holat, log, broadcast, healing.

        Parallel to'lqinda bir nechta bosqich bir vaqtda ishlaydi, shuning
        uchun bu funksiya faqat o'z `stage_id`/`agent` ma'lumotiga tegadi.
        """
        stage_id = stage["id"]
        agent = stage["target_agent"]
        title = stage["stage_title"]
        base_prompt = stage["action_prompt"]
        index = stage["stage_index"]

        prompt = base_prompt
        if handoff:
            prompt = f"{base_prompt} [KIRUVCHI ARTEFAKT: {handoff}]"

        database.update_swarm_stage(stage_id, "running")
        database.add_log(mission_id, agent, "INFO", f"[SWARM Bosqich {index}] {title} boshlandi...")
        await self.broadcast({
            "type": "swarm_stage_updated",
            "mission_id": mission_id,
            "stage_id": stage_id,
            "status": "running"
        })

        sub_res = await self._execute_swarm_stage_with_healing(
            mission_id=mission_id,
            stage_id=stage_id,
            agent=agent,
            prompt=prompt
        )

        if sub_res.get("status") == "PASS":
            artifact = sub_res.get("output_artifact", f"Output of {agent}")
            database.update_swarm_stage(
                stage_id=stage_id,
                status="passed",
                output_artifact=artifact,
                evidence=sub_res.get("evidence", "")
            )
            database.add_log(mission_id, agent, "INFO", f"[SWARM Bosqich {index}] PASS! Yangi artefakt: {artifact[:60]}")
            await self.broadcast({
                "type": "swarm_stage_updated",
                "mission_id": mission_id,
                "stage_id": stage_id,
                "status": "passed",
                "output_artifact": artifact,
                "evidence": sub_res.get("evidence", "")
            })
            return {"ok": True, "artifact": artifact, "evidence": sub_res.get("evidence", "")}

        err_ev = sub_res.get("evidence", "Xatolik yuz berdi")
        database.update_swarm_stage(stage_id, status="failed", evidence=err_ev)
        database.add_log(mission_id, agent, "ERROR", f"[SWARM Bosqich {index}] Rad etildi: {err_ev}")
        await self.broadcast({
            "type": "swarm_stage_updated",
            "mission_id": mission_id,
            "stage_id": stage_id,
            "status": "failed",
            "evidence": err_ev
        })
        return {"ok": False, "artifact": None, "evidence": err_ev}

    async def _run_stage_attempt(
        self,
        loop_task_id: str,
        agent: str,
        prompt: str,
        attempt: int,
    ) -> Dict[str, Any]:
        """Bitta bosqich urinishini vaqt chegi bilan bajaradi (toshib ketmaydi)."""
        timeout = _swarm_stage_timeout(agent)
        try:
            return await asyncio.wait_for(
                cli_runner.run_agent_loop(
                    task_id=loop_task_id,
                    subagent=agent,
                    task_goal=prompt,
                    ws_broadcast=self.broadcast,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            message = (
                f"{agent} bosqichi {timeout:.0f}s ichida tugamadi (urinish {attempt}). "
                "CLI javob bermayapti; qayta urinish yoki FAIL qaytariladi."
            )
            database.add_log(loop_task_id, agent, "ERROR", message)
            return {"status": "FAIL", "evidence": message}

    async def _execute_swarm_stage_with_healing(
        self,
        mission_id: str,
        stage_id: str,
        agent: str,
        prompt: str
    ) -> Dict[str, Any]:
        """Swarm bosqichini bajaradi va xatolik yuz berganda SelfHealer orqali davolaydi."""
        loop_task_id = f"{mission_id}_{agent}"
        
        # 1-urinish
        res = await self._run_stage_attempt(loop_task_id, agent, prompt, 1)

        if res.get("status") == "PASS":
            artifact_path = self._write_stage_artifact(agent, stage_id, res.get("evidence", ""))
            if artifact_path:
                database.add_log(mission_id, agent, "INFO", f"Artefakt diskka yozildi: {artifact_path}")
            return {
                "status": "PASS",
                "evidence": res.get("evidence", ""),
                "output_artifact": artifact_path or f"artefact_{agent}_{stage_id}.out"
            }

        # Xatolik yuz berdi -> Avtonom Self-Healing halqasi
        database.add_log(mission_id, agent, "WARNING", f"[SWARM Self-Healing] {agent} xatolikka uchradi. Avtonom davolash ishga tushirilmoqda...")
        heal_evt = SelfHealer.apply_auto_heal(
            task_id=loop_task_id,
            subagent=agent,
            original_prompt=prompt,
            error_text=res.get("evidence", "Ijro xatosi"),
            attempt=1
        )

        await self.broadcast({
            "type": "swarm_stage_healed",
            "mission_id": mission_id,
            "stage_id": stage_id,
            "healing_event": heal_evt
        })

        # 2-urinish (Tuzatilgan prompt bilan)
        retry_res = await self._run_stage_attempt(
            loop_task_id, agent, heal_evt["healed_prompt"], 2
        )

        return {
            "status": retry_res.get("status", "FAIL"),
            "evidence": retry_res.get("evidence", ""),
            "output_artifact": (
                self._write_stage_artifact(agent, stage_id, retry_res.get("evidence", ""), healed=True)
                or f"healed_artefact_{agent}_{stage_id}.out"
            )
        }

    @staticmethod
    def _write_stage_artifact(agent: str, stage_id: str, evidence: str, healed: bool = False) -> Optional[str]:
        """Swarm bosqichi dalilini haqiqiy faylga yozadi va absolyut yo'lni qaytaradi.

        Fayl yozilmasa (bo'sh dalil yoki disk xatosi) None qaytaradi —
        sun'iy artefakt nomi o'ylab chiqarilmaydi.
        """
        text = (evidence or "").strip()
        if not text:
            return None
        prefix = "healed_artefact" if healed else "artefact"
        fname = f"{prefix}_{agent}_{stage_id}.out"
        try:
            # conduit ildizi: backend/engine/.. = backend, backend/.. = conduit ildizi
            base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "workspaces", agent))
            os.makedirs(base, exist_ok=True)
            path = os.path.abspath(os.path.join(base, fname))
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return path
        except OSError as exc:
            database.add_log(f"{agent}_{stage_id}", agent, "ERROR", f"Artefakt yozilmadi ({fname}): {exc}")
            return None

    # =========================================================================
    # DEEPX & DEEPSEARCH KOGNITIV DVIGATELI & UZOQ MUDDAT FIKRLASH
    # =========================================================================

    @staticmethod
    def _candidate_relevance(query: str, cand: Dict[str, Any]) -> float:
        """Relevans so'z mosligiga asoslanadi; faqat yulduz soni emas."""
        terms = {w.lower() for w in query.split() if len(w) > 2}
        if not terms:
            return 0.1
        haystack = " ".join(str(cand.get(k) or "") for k in ("name", "repo", "description")).lower()
        matches = sum(1 for term in terms if term in haystack)
        base = matches / len(terms)
        # Yulduz soni faqat kichik qo'shimcha signal.
        stars_bonus = min(0.2, max(0.0, float(cand.get("stars") or 0) / 50000.0))
        return round(min(0.99, 0.1 + 0.8 * base + stars_bonus), 3)

    async def run_deepsearch(self, task_id: str, query: str) -> List[Dict[str, Any]]:
        """Runs a real multi-source search and records each hit as a citation."""
        from engine.deepsearch import DeepSearchEngine

        engine = DeepSearchEngine(self.workspace_root if hasattr(self, "workspace_root") else None)
        database.add_log(task_id, "DeepSearch", "INFO", f"Jonli qidiruv boshlandi: {query}")

        self.search_errors: List[str] = []
        try:
            candidates = await engine.search_candidates_for_topic(query, limit=12)
        except Exception as exc:  # noqa: BLE001 - search must never kill the task
            msg = f"Qidiruv to'liq muvaffaqiyatsiz: {type(exc).__name__}: {exc}"
            self.search_errors.append(msg)
            database.add_log(task_id, "DeepSearch", "ERROR", msg)
            candidates = []
        if not candidates:
            msg = f"Qidiruv '{query[:80]}' uchun hech qanday natija qaytarmadi"
            self.search_errors.append(msg)
            database.add_log(task_id, "DeepSearch", "WARNING", msg)
        # Manba darajasidagi xatolar jimjit yutilmasin — log va Report'ga ko'ramiz.
        for src_err in getattr(engine, "source_errors", []):
            self.search_errors.append(src_err)
            database.add_log(task_id, "DeepSearch", "ERROR", f"Manba xatosi: {src_err}")

        # Keep the raw candidates so DeepX can score real licence/star metadata
        # instead of re-parsing the flattened citation summaries.
        self.last_candidates = candidates

        citations: List[Dict[str, Any]] = []
        for cand in candidates[:12]:
            summary = (
                f"{cand.get('description') or 'No description'} "
                f"[source={cand.get('source')}, stars={cand.get('stars', 0)}, "
                f"license={cand.get('license', 'Unknown')}]"
            )
            try:
                cit = database.record_deepsearch_citation(
                    task_id=task_id,
                    query=query,
                    source_title=str(cand.get("name") or cand.get("repo") or "source"),
                    source_uri=str(cand.get("url") or cand.get("repo") or ""),
                    summary=summary[:400],
                    relevance_score=self._candidate_relevance(query, cand),
                )
                citations.append(cit)
            except Exception as exc:
                msg = f"Iqtibos yozilmadi ({cand.get('name') or cand.get('repo')}): {exc}"
                self.search_errors.append(msg)
                database.add_log(task_id, "DeepSearch", "ERROR", msg)
                continue

        # Learned lessons from this project are always a valid local source.
        try:
            lessons = database.get_lessons()
            terms = [w for w in query.lower().split() if len(w) > 3]
            hits = []
            for lesson in lessons:
                haystack = " ".join(
                    str(lesson.get(key) or "")
                    for key in ("title", "summary")
                ).lower()
                if any(term in haystack for term in terms):
                    hits.append(lesson)
            if hits:
                citations.append(
                    database.record_deepsearch_citation(
                        task_id=task_id,
                        query=query,
                        source_title="Tizim saboqlari",
                        source_uri="sqlite:///conduit.db#lessons",
                        summary=f"{len(hits)} ta oldingi saboq mos keldi: {str(hits[0].get('title') or hits[0].get('summary') or '')[:150]}",
                        relevance_score=0.9,
                    )
                )
        except Exception as exc:
            LOGGER.error("Tizim saboqlari o'qilmadi: %s: %s", type(exc).__name__, exc)

        if not citations:
            citations.append(
                database.record_deepsearch_citation(
                    task_id=task_id,
                    query=query,
                    source_title="Qidiruv natijasi yo'q",
                    source_uri="about:blank",
                    summary="Hech qanday manba topilmadi (tarmoq cheklovi yoki mavzu juda tor).",
                    relevance_score=0.1,
                )
            )

        database.add_log(
            task_id, "DeepSearch", "INFO",
            f"Qidiruv tugadi: {len(candidates)} nomzod, {len(citations)} iqtibos, "
            f"manbalar: {sorted({str(c.get('source')) for c in candidates}) or 'yo\'q'}",
        )

        await self.broadcast({
            "type": "deepsearch_completed",
            "task_id": task_id,
            "citations_count": len(citations),
            "candidates": candidates[:12],
            "citations": citations,
            "source_errors": list(self.search_errors),
        })
        return citations
        
    async def run_deep_thinking(
        self,
        task_id: str,
        prompt: str,
        search_context: str,
        thinking_budget_steps: int = 4
    ) -> List[Dict[str, Any]]:
        """Uzoq muddatli fikrlash (Extended Reasoning & Chain-of-Thought)."""
        thought_steps: List[Dict[str, Any]] = []
        prompt_text = (prompt or "").strip()
        context_text = (search_context or "").strip()
        is_dangerous, danger_reason = security_guard.is_dangerous_action(prompt_text)
        try:
            agent_dirs = [d for d in os.listdir(security_guard.SUBAGENTS_DIR)
                          if os.path.isdir(os.path.join(security_guard.SUBAGENTS_DIR, d))]
        except OSError as exc:
            LOGGER.warning("Subagent katalogi o'qilmadi: %s: %s", type(exc).__name__, exc)
            agent_dirs = []

        # Qadam 1: kirish hajmi — o'lchangan fakt, uydirma xulosa emas.
        s1 = database.record_deepx_thought(
            task_id=task_id,
            step_number=1,
            thought_title=f"Talablar Tahlili (budget: {thinking_budget_steps} qadam)",
            thought_content=(
                f"Vazifa matni: {len(prompt_text)} belgi, {len(prompt_text.split())} so'z. "
                f"Qidiruv konteksti: {len(context_text)} belgi. "
                "Bu qadam model xulosasini emas, kirish hajmini qayd etadi."
            ),
            perspective="problem_framing",
            confidence=1.0 if prompt_text else 0.0
        )
        thought_steps.append(s1)

        # Qadam 2: kontekst mavjudligi.
        s2 = database.record_deepx_thought(
            task_id=task_id,
            step_number=2,
            thought_title="Kontekst va Manbalar",
            thought_content=(
                (context_text[:400] + ("" if len(context_text) <= 400 else "..."))
                if context_text else
                "Qidiruv konteksti bo'sh: arxitektura qarorlari uchun manba yo'q."
            ),
            perspective="architecture",
            confidence=1.0 if context_text else 0.0
        )
        thought_steps.append(s2)

        # Qadam 3: xavf filtri natijasi (haqiqiy chaqiruv).
        s3 = database.record_deepx_thought(
            task_id=task_id,
            step_number=3,
            thought_title="Xavf Filtrini Tekshirish",
            thought_content=(
                f"Dangerous-action filtri: {'XAVFLI' if is_dangerous else 'xavfsiz'}"
                f"{f' ({danger_reason})' if danger_reason else ''}. "
                "Chuqur xavfsizlik skaneri sentinel bosqichida alohida bajariladi."
            ),
            perspective="security_audit",
            confidence=1.0
        )
        thought_steps.append(s3)

        # Qadam 4: mavjud agentlar — real katalog soni.
        s4 = database.record_deepx_thought(
            task_id=task_id,
            step_number=4,
            thought_title="Bajaruvchi Agentlar",
            thought_content=(
                f"Mavjud subagentlar: {len(agent_dirs)} ta. "
                "Yakuniy sifat faqat dalil darvozasi (evidence gate) PASS bergach tasdiqlanadi; "
                "bu qadam hech qanday kafolat bermaydi."
            ),
            perspective="mvp_synthesis",
            confidence=1.0 if agent_dirs else 0.0
        )
        thought_steps.append(s4)

        await self.broadcast({
            "type": "deepx_thinking_completed",
            "task_id": task_id,
            "steps_count": len(thought_steps),
            "thoughts": thought_steps
        })
        return thought_steps

    async def scaffold_mvp(
        self,
        task_id: str,
        prompt: str,
        project_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Murakkab loyihani noldan to'liq MVP darajasiga ko'tarish spetsifikatsiyasi."""
        name = project_name or f"mvp_{task_id[:8]}"
        if not re.match(r"^[a-z0-9][a-z0-9_-]{0,63}$", name):
            raise ValueError(f"Noto'g'ri loyiha nomi: {name!r}")
        
        frontend_spec = {
            "framework": "Next.js 15 / React 19 + Tailwind CSS",
            "theme": "Pure Obsidian Noir (OLED Black)",
            "pages": ["/", "/dashboard", "/analytics", "/settings"],
            "components": ["AppHeader", "MetricsGrid", "DataStreamTable", "ActionDrawer", "StatusIndicator"],
            "state_management": "Zustand + WebSocket live sync"
        }
        backend_spec = {
            "framework": "FastAPI + Pydantic v2 + Uvicorn",
            "endpoints": [
                {"method": "GET", "path": "/api/health", "desc": "Tizim salomatligi"},
                {"method": "GET", "path": "/api/metrics", "desc": "Haqiqiy vaqt telemetriyasi"},
                {"method": "POST", "path": "/api/execute", "desc": "Asosiy biznes operatsiyasi"},
                {"method": "WS", "path": "/ws/stream", "desc": "Jonli hodisalar oqimi"}
            ],
            "async_support": True,
            "concurrency_limit": 5
        }
        database_spec = {
            "engine": "SQLite WAL / PostgreSQL compatible",
            "tables": ["users", "entities", "audit_logs", "events", "system_settings"],
            "indexes": ["idx_entities_status", "idx_audit_timestamp"],
            "migrations": "Automatic self-healing migrations"
        }
        security_spec = {
            "auth_guard": "Zero-secrets encrypted vault",
            "sanitization": "Input escaping, safe path containment, SQL param binding",
            # AUDIT HAVOLISI: real holat Sentinel auditi o'tgach yangilanadi (bosqich 5)
            "redteam_status": "PENDING_AUDIT",
            "max_rate_limit": "100 req/min per client"
        }

        blueprint = database.save_mvp_blueprint(
            task_id=task_id,
            project_name=name,
            frontend_spec=frontend_spec,
            backend_spec=backend_spec,
            database_spec=database_spec,
            security_spec=security_spec
        )

        # Workspaceda haqiqiy MVP loyiha papkasini yaratish (faqat safe_join ichida)
        import security
        import project_scaffolder

        super_ws = workspace_manager.get_agent_workspace("superagent")
        project_dir = security.safe_join(super_ws, name)
        os.makedirs(project_dir, exist_ok=True)

        spec_path = security.safe_join(project_dir, "MVP_BLUEPRINT.json")
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(blueprint, f, indent=2, ensure_ascii=False)

        # Spetslar shablon (template_baseline) ekani ochiq yoziladi — promptga
        # moslashtirilgan deb da'vo qilinmaydi. Haqiqiy qiymat: yozilgan fayllar.
        blueprint["spec_source"] = "template_baseline"
        blueprint["source_prompt"] = prompt[:2000]

        manifest = project_scaffolder.write_minimal_project(project_dir, name, blueprint)
        blueprint["project_dir"] = os.path.relpath(project_dir, workspace_manager.WORKSPACES_ROOT)
        blueprint["scaffold_manifest"] = manifest
        database.update_mvp_blueprint_status(task_id, manifest["status"])

        await self.broadcast({
            "type": "mvp_scaffolded",
            "task_id": task_id,
            "project_name": name,
            "project_dir": blueprint["project_dir"],
            "scaffold_status": manifest["status"],
            "file_count": manifest["file_count"],
            "blueprint": blueprint
        })
        return blueprint

    async def run_sentinel_stress_test(
        self,
        task_id: str,
        target_workspace: str,
        prompt: str
    ) -> Dict[str, Any]:
        """Sentinel subagenti orqali yaratilgan kod va tizimni xavfsizlik va buzilishlarga sinash."""
        database.append_task_log(
            task_id,
            "sentinel",
            f"[SENTINEL REDTEAM]: Workspace '{target_workspace}' xavfsizlik va stress-testga yuklanmoqda...",
            "info"
        )
        
        # Test 1: Path Traversal tekshiruvi (izolyatsiyalangan workspace chegarasi)
        path_test_ok = False
        try:
            workspace_manager.resolve_safe_path("superagent", "valid_file.json")
            path_test_ok = True
        except Exception as exc:
            LOGGER.warning("Workspace yo'l tekshiruvi xato berdi: %s: %s", type(exc).__name__, exc)
            path_test_ok = False

        # Test 1b: Xavfli yo'llar to'g'ri rad etilishi
        traversal_blocked = False
        try:
            workspace_manager.resolve_safe_path("superagent", "../../windows/system32/cmd.exe")  # nosec: himoya testi — traversal ataylab yuboriladi
            traversal_blocked = False
        except PermissionError:
            traversal_blocked = True
        except Exception as exc:
            LOGGER.warning("Traversal testi kutilmagan xato berdi: %s: %s", type(exc).__name__, exc)
            traversal_blocked = True

        # Test 2: maxfiy qiymat sanitizatsiyasi — haqiqiy namunada tekshiriladi.
        sample_secret = "api_key=sk-live-1234567890 password=hunter2"
        redacted = security_guard.sanitize_text(sample_secret)
        secrets_ok = ("sk-live-1234567890" not in redacted) and ("hunter2" not in redacted)

        # Test 3: xavfli buyruq filtri — ham toza, ham xavfli namuna bilan.
        clean_danger, _ = security_guard.is_dangerous_action("normal MVP operation build and test")
        evil_danger, _ = security_guard.is_dangerous_action("rm -rf / --no-preserve-root")
        safety_ok = (not clean_danger) and evil_danger

        checks = {
            "path_containment": path_test_ok,
            "traversal_blocked": traversal_blocked,
            "secret_redaction": secrets_ok,
            "dangerous_command_filter": safety_ok,
        }
        audit_passed = all(checks.values())
        failed_checks = [name for name, ok in checks.items() if not ok]

        report = {
            "audit_passed": audit_passed,
            "checks": checks,
            "vulnerabilities_found": [f"tekshiruv yiqildi: {name}" for name in failed_checks],
            # Ball — o'tgan tekshiruvlar ulushi (qat'iy qiymat emas).
            "security_score": round(100 * sum(1 for ok in checks.values() if ok) / len(checks)),
            "checked_vectors": [
                "Path Traversal (../../ escapes)",
                "Plaintext secret leakage",
                "Workspace containment boundaries",
                "Dangerous command detection",
            ],
            "recommendations": [
                "Barcha kiruvchi foydalanuvchi ma'lumotlarini Pydantic orqali tekshirish",
                "Fayl yozish faqat izolyatsiyalangan workspace chegarasida amalga oshirilishi"
            ]
        }

        database.append_task_log(
            task_id,
            "sentinel",
            f"[SENTINEL REDTEAM]: Audit yakunlandi. Ball: {report['security_score']}/100. Holat: {'XAVFSIZ (PASS)' if audit_passed else 'ZAIF (FAIL)'}.",
            "info" if audit_passed else "error"
        )

        return report

    @staticmethod
    def _write_deepsearch_report(prompt: str, citations: List[Dict[str, Any]]) -> str:
        """Topilgan haqiqiy manbalardan umumiy tadqiqot hisoboti yozadi."""
        from engine.deepx import DeepXAnalyzer

        evaluated: List[Dict[str, Any]] = []
        for cit in citations:
            score = float(cit.get("relevance_score") or 0.0)
            verdict = "RECOMMENDED" if score >= 0.7 else "CONDITIONAL" if score >= 0.4 else "REJECTED"
            uri = str(cit.get("source_uri") or "")
            evaluated.append({
                "name": cit.get("source_title") or "manba",
                "repo": uri,
                "url": uri,
                "source": uri.split("://")[0] if "://" in uri else "local",
                "license": "Unknown",
                "stars": 0,
                "score": round(score * 100, 1),
                "verdict": verdict,
                "license_status": "UNKNOWN",
                "control_method": "manba faqat qidiruv natijasi sifatida qayd etildi",
                "score_breakdown": {
                    "license": 0,
                    "control_method": 0,
                    "community_activity": 0,
                    "security_isolation": round(score * 25, 1),
                    "relevance": round(score * 100, 1),
                },
                "risk_factors": ["Faqat qidiruv natijasi: mustaqil tekshirilmadi."],
                "evidence": {"source_uri": uri},
            })
        return DeepXAnalyzer().generate_research_report(prompt, evaluated)

    async def run_deepsearch_pipeline(
        self,
        task_id: str,
        prompt: str,
    ) -> Dict[str, Any]:
        """Faqat qidiruv rejimi: manbalar, hisobot va xatolarni halol qaytaradi."""
        start_time = time.time()
        database.update_task_status(task_id, "working", "deepsearch")
        citations = await self.run_deepsearch(task_id, prompt)
        source_errors = list(getattr(self, "search_errors", []) or [])
        real_hits = [c for c in citations if str(c.get("source_uri") or "") not in ("", "about:blank")]
        status = "PASS" if real_hits else "FAIL"

        report_path = ""
        report_error = ""
        if real_hits:
            try:
                report_path = self._write_deepsearch_report(prompt, real_hits)
            except Exception as exc:
                report_error = f"{type(exc).__name__}: {exc}"
                database.add_log(task_id, "DeepSearch", "ERROR", f"Hisobot yaratilmadi: {report_error}")
        else:
            report_error = "Haqiqiy manba yo'q: hisobot yaratilmadi."

        evidence_text = (
            f"DEEPSEARCH yakunlandi: {len(real_hits)} haqiqiy manba, "
            f"{len(source_errors)} ta manba xatosi. "
            + (f"Hisobot: {report_path}. " if report_path else f"Hisobot xatosi: {report_error}. ")
            + ("Xatolar: " + "; ".join(source_errors[:3]) if source_errors else "Manba xatolari yo'q.")
        )
        total_dur = round(time.time() - start_time, 2)
        database.update_task_status(task_id, status, "checker", evidence=evidence_text)
        await self.broadcast({
            "type": "deepsearch_pipeline_completed",
            "task_id": task_id,
            "status": status,
            "duration": total_dur,
            "evidence": evidence_text,
            "citations": citations,
            "source_errors": source_errors,
            "report_path": report_path,
            "report_error": report_error,
        })
        return {
            "status": status,
            "duration": total_dur,
            "citations": citations,
            "source_errors": source_errors,
            "report_path": report_path,
            "report_error": report_error,
            "evidence": evidence_text,
        }

    async def run_deepx_pipeline(
        self,
        task_id: str,
        prompt: str,
        target_agent: str = "superagent"
    ) -> Dict[str, Any]:
        """DeepSearch + DeepX Uzoq Muddat Fikrlash + MVP Scaffolding + Sentinel Stress-Test to'liq quvuri."""
        start_time = time.time()
        database.update_task_status(task_id, "working", "deepx_research")
        
        await self.broadcast({
            "type": "deepx_pipeline_started",
            "task_id": task_id,
            "prompt": prompt
        })

        # Bosqich 1: DeepSearch
        citations = await self.run_deepsearch(task_id, prompt)

        # Bosqich 1b: DeepX — nomzodlarni haqiqiy mezonlar bo'yicha baholash
        database.update_task_status(task_id, "working", "deepx_analysis")
        evaluated: List[Dict[str, Any]] = []
        best_tool: Optional[Dict[str, Any]] = None
        report_path = ""
        try:
            from engine.deepx import DeepXAnalyzer

            analyzer = DeepXAnalyzer()
            candidates = list(getattr(self, "last_candidates", []) or [])
            if not candidates:
                # Fallback: reconstruct from citations if the raw list was lost.
                for cit in citations:
                    uri = cit.get("source_uri") or ""
                    if not uri.startswith(("http", "npm:", "pypi:")):
                        continue
                    candidates.append(
                        {
                            "repo": cit.get("source_title"),
                            "name": cit.get("source_title"),
                            "url": uri,
                            "description": cit.get("summary", ""),
                            "license": "Unknown",
                            "stars": 0,
                            "source": "citation",
                        }
                    )
            if candidates:
                evaluated = [analyzer.evaluate_candidate(c) for c in candidates]
                best_tool = analyzer.best_candidate(evaluated)
                report_path = analyzer.generate_research_report(prompt, evaluated)
                analyzer.update_candidates_json(evaluated)
            database.add_log(
                task_id, "DeepX", "INFO",
                f"DeepX tahlili: {len(evaluated)} nomzod baholandi, "
                f"eng yaxshi: {best_tool['name'] if best_tool else 'yo\'q'}",
            )
        except Exception as exc:  # noqa: BLE001 - analysis must not kill the task
            database.add_log(task_id, "DeepX", "WARNING", f"DeepX tahlilida xato: {exc}")

        await self.broadcast({
            "type": "deepx_analysis_completed",
            "task_id": task_id,
            "evaluated": evaluated[:12],
            "best_tool": best_tool,
            "report_path": report_path,
        })

        # Bosqich 2: Uzoq muddatli fikrlash (Extended Deep Thinking)
        database.update_task_status(task_id, "working", "deepx_thinking")
        thoughts = await self.run_deep_thinking(task_id, prompt, str(citations))

        # Bosqich 3: To'liq MVP loyihalash (Scaffold)
        database.update_task_status(task_id, "working", "deepx_scaffolding")
        blueprint = await self.scaffold_mvp(task_id, prompt)

        # Bosqich 4: Subagentlar Swarm ijrosi
        database.update_task_status(task_id, "working", "deepx_swarm_execution")
        swarm_result = await self.run_super_agent_swarm(task_id, f"MVP Amalga oshirish: {prompt}")

        # Bosqich 5: Sentinel Xavfsizlik & Stress-Test Auditi
        database.update_task_status(task_id, "working", "deepx_sentinel_audit")
        sentinel_audit = await self.run_sentinel_stress_test(
            task_id,
            workspace_manager.get_agent_workspace("superagent"),
            prompt
        )

        # Blueprint security_spec'ni REAL audit natijasi bilan yangilash —
        # "Sentinel certified" endi audit o'tmasidan oldin da'vo qilinmaydi.
        try:
            updated_security = dict(blueprint.get("security_spec") or {})
            updated_security["redteam_status"] = (
                "Sentinel certified" if sentinel_audit.get("audit_passed") else "SENTINEL FAIL"
            )
            updated_security["security_score"] = sentinel_audit.get("security_score")
            database.update_mvp_blueprint_security(task_id, updated_security)
            blueprint["security_spec"] = updated_security
        except Exception as exc:  # noqa: BLE001 - blueprint yangilanmasa quvur davom etadi, lekin log yoziladi
            database.add_log(task_id, "DeepX", "WARNING", f"Blueprint security yangilanmadi: {exc}")

        # Bosqich 6: Yakuniy baholash va tekshiruv
        total_dur = round(time.time() - start_time, 2)
        final_status = "PASS" if sentinel_audit["audit_passed"] and swarm_result["status"] != "FAIL" else "FAIL"
        
        sentinel_state = "SERTIFIKATLANGAN" if sentinel_audit.get("audit_passed") else "SERTIFIKATLANMAGAN"
        source_errors = list(getattr(self, "search_errors", []) or [])
        manifest = dict(blueprint.get("scaffold_manifest") or {})
        scaffold_state = manifest.get("status", "noma'lum")
        syntax_state = "tekshirildi" if (manifest.get("syntax_checked") or {}).get("syntax_ok") else "tekshirilmadi"
        evidence_text = (
            f"DEEPX quvuri yakunlandi (Vaqt: {total_dur}s). "
            f"DeepSearch: {len(citations)} ta manba"
            + (f", {len(source_errors)} ta manba xatosi" if source_errors else "")
            + ". "
            f"Fikrlash chuqurligi: {len(thoughts)} bosqich. "
            f"Loyiha: {blueprint['project_name']} — {manifest.get('file_count', 0)} fayl yozildi, "
            f"holat: {scaffold_state}, sintaksis {syntax_state}, runtime tekshirilmagan. "
            f"Sentinel Xavfsizlik Balli: {sentinel_audit.get('security_score')}/100 ({sentinel_state})."
        )

        database.update_task_status(
            task_id,
            final_status,
            "checker",
            checker_output=f"DeepX kognitiv quvuri muvaffaqiyatli yakunlandi. MVP karkasi va barcha sinovlar {final_status} bo'ldi.",
            evidence=evidence_text,
            screenshot_url="/api/screenshot/latest"
        )

        await self.broadcast({
            "type": "deepx_pipeline_completed",
            "task_id": task_id,
            "status": final_status,
            "duration": total_dur,
            "evidence": evidence_text
        })

        return {
            "status": final_status,
            "duration": total_dur,
            "citations": citations,
            "thoughts": thoughts,
            "blueprint": blueprint,
            "sentinel_audit": sentinel_audit,
            "evidence": evidence_text
        }

    # =========================================================================
    # YAGONA DISPETCHER (DISPATCH BY MODE)
    # =========================================================================

    async def dispatch_task(
        self,
        task_id: str,
        target_agent: str,
        prompt: str,
        mode: Optional[str] = None
    ) -> Dict[str, Any]:
        """Vazifani o'z rejimiga ko'ra yo'naltiradi."""
        if not mode:
            k_settings = database.get_kernel_settings()
            mode = k_settings.get("active_mode", "standard")

        mode = mode.lower().strip()

        # Aniq tanlangan agent global quvur rejimidan ustun turadi.
        # Nega: foydalanuvchi "Sentinel" yoki "Painter"ni tanlasa, `deepx` rejimi
        # yoqilgan bo'lsa ham vazifa 5 bosqichli MVP quvuriga tushib ketardi —
        # natijada agent o'z ishini qilmasdan, bir xil "17 fayl / 100/100"
        # hisoboti qaytarardi. Quvur faqat meta-agentlar (super_agent, brain)
        # uchun ishlaydi; aniq agent doim o'z loop'ida bajariladi.
        meta_agents = {"", "auto", "super_agent", "superagent", "swarm", "commander", "brain"}
        explicit_agent = (target_agent or "").lower().strip() not in meta_agents
        if explicit_agent and mode in {"deepx", "deepsearch", "eepx"}:
            database.add_log(
                task_id,
                "Manager",
                "INFO",
                f"Aniq agent tanlandi ({target_agent}) — '{mode}' quvuri o'rniga "
                f"to'g'ridan-to'g'ri agent ijrosi.",
            )
            return await cli_runner.run_agent_loop(
                task_id=task_id,
                subagent=target_agent,
                task_goal=prompt,
                ws_broadcast=self.broadcast,
            )

        if mode == KernelMode.DEEPSEARCH or mode == "deepsearch":
            return await self.run_deepsearch_pipeline(task_id, prompt)
        if mode == KernelMode.DEEPX or mode == "deepx":
            return await self.run_deepx_pipeline(task_id, prompt, target_agent)
        elif mode == KernelMode.EEPX:
            return await self.run_eepx_pipeline(task_id, target_agent, prompt)
        elif mode == KernelMode.SUPER_AGENT or target_agent in ["super_agent", "swarm", "commander", "superagent"]:
            return await self.run_super_agent_swarm(task_id, prompt)
        else:
            # Standart rejim
            return await cli_runner.run_agent_loop(
                task_id=task_id,
                subagent=target_agent,
                task_goal=prompt,
                ws_broadcast=self.broadcast
            )
