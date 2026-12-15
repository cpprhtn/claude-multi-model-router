#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cn_run.py — cn CLI 위임 래퍼 (free 기본, 유료 모델 온디맨드 전환)

역할:
  1) 기본은 free 모델로 `cn` 헤드리스 실행 (스킬 폴더의 base.config.yaml 사용)
  2) 사용자가 명시적으로 특정 모델을 요청하면 그 1회만 유료 slug로 전환
  3) --set-model / --reset-model 로 유료 모델을 다음 호출부터 지속(sticky) 가능
  4) 유료 경로는 base config를 복제해 `model:` 줄만 교체한 임시 config로 실행
     (헤드리스에서 로컬 config의 named 모델을 선택하는 공식 플래그가 없음 —
      --model은 Continue Hub slug 전용, /model은 대화형 전용)

키 처리: 이 스크립트는 OpenRouter 키를 전혀 다루지 않는다. base.config.yaml의
  apiKey는 `${{ secrets.OPENROUTER_API_KEY }}`이고, cn이 실행 시점에
  프로세스 환경변수(기본 — 사용자 전역 OPENROUTER_API_KEY) 또는 워크스페이스
  루트 `.env`(cwd 기준)에서 직접 해석한다. 기본은 전역 환경변수 방식이라
  프로젝트 `.env`가 필요 없다(setup.md §5). 복제되는 임시 config에도 같은
  `${{ secrets... }}` 문구만 들어가므로 평문 키가 디스크 어디에도 새로 생기지 않는다.

사용 (프로젝트 루트에서):
  python cn_run.py -p "<자립형 지시>"                 # active 모델(기본 free)로 실행
  python cn_run.py --tier mid -p "..."                # Claude가 이미 정한 ladder 티어로 직접 위임
                                                       #   (trivial|light|mid|reason, classify() 건너뜀)
  python cn_run.py --model <alias|slug> -p "..."      # 이번 1회만 지정 모델
  python cn_run.py --set-model <alias|slug>           # 이후 호출 전부 그 모델로 고정
  python cn_run.py --reset-model                      # sticky 해제(autoscale도 없으면 cn 위임 자체가 비활성화)
  python cn_run.py --list-models                      # 사용 가능 모델 + 현재 active 출력
  python cn_run.py --autoscale on|off|status          # 유료 오토스케일 켜기/끄기/상태
  python cn_run.py --explain -p "..."                 # 오토스케일이 고를 모델만 미리보기(호출 없음)
  python cn_run.py --allow-dirty -p "..."             # working tree가 dirty해도 강행(기본은 차단, B-6)
  python cn_run.py --readonly -p "..."                # 코드 리뷰/교차검증처럼 파일 수정이 필요 없는 요청 전용.
                                                       #   --auto 대신 --readonly(읽기 전용 도구만 허용)로 호출
                                                       #   — --auto(전체 도구 허용)는 에이전트가 프롬프트에
                                                       #   붙여넣은 코드보다 "직접 파일을 열어 확인"하려는 쪽으로
                                                       #   편향되어, 도구 호출이 애매해지면 모델 무관(opus 포함
                                                       #   재현됨)하게 "코드가 제공되지 않았다"고 오응답하는 사례가
                                                       #   관찰됨. dirty 검사도 건너뜀(파일을 안 건드리므로).
  python cn_run.py --allow-fast --model <fast slug> -p "..."  # Claude fast 변형(예: claude-opus-5-fast)은
                                                       #   --model/--set-model에 기본 차단(FastModelBlocked,
                                                       #   exit 4) — 성능 동일에 비용만 2배라서. 사용자가
                                                       #   명시적으로 fast를 요구했고 그 사실을 먼저 되물어
                                                       #   확인받은 경우에만 --allow-fast를 붙여 재실행한다.

오토스케일(opt-in, 기본 off): 켜면 sticky 모델이 없는 위임은 cn_models.json의
  autoscale ladder(trivial/light/mid/reason)에서 모델을 고른다 — v5부터 이 사다리
  4칸은 전부 같은 저가 워크호스(ling)를 가리키도록 통일돼 있어 route.py의
  classify() 판정 결과와 무관하게 항상 같은 모델로 위임된다(세분화 폐지, 유료).
  opus/fable/astra/terra처럼 manual_only인 고가 모델은 오토스케일이 절대 자동
  선택하지 않는다 — sol도 manual_only지만 Plan Mode 자동 교차검증 훅이 --model로
  명시 호출하는 별도 경로로만 쓰인다.
  --model/--set-model이 항상 우선한다.

cn 위임 자체는 opt-in이다: 이 스크립트를 직접 호출하면(사람이 CLI로 치거나 Claude가
  호출하기로 결정한 경우) 항상 실행되고 기본은 free다 — 이 스크립트는 "위임할지
  말지" 자체는 판단하지 않는다. 그 판단(단순·기계적 편집을 cn으로 보낼지, Claude가
  직접/서브에이전트로 처리할지)은 SKILL.md 규칙에 따라 호출하는 Claude의 몫이며,
  기본값은 "sticky도 autoscale도 없으면 cn을 아예 호출하지 않음"이다.

주의:
  - 유료 slug 호출은 OpenRouter 크레딧을 실제로 차감한다.
  - 이 세션에서 처음 유료 모델을 호출하기 직전에는 사용자에게 한 줄 확인을 받는다
    (스크립트가 아니라 이 스크립트를 호출하는 Claude의 책임 — references/cn.md 참고).
  - base config는 references/cn.md에 문서화된 단일 모델 템플릿을 전제로
    `model:` 첫 줄만 치환한다. config.yaml을 템플릿과 다르게 크게 손댔다면
    임시 config 결과를 diff로 확인할 것.
  - Python이 없는 환경에서는 이 스크립트 대신 references/cn.md의 "네이티브 폴백"
    절차(Claude가 Read/Write/Bash로 직접 수행)를 따른다.
"""

import sys
import os
import re
import shutil
import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))

if HERE not in sys.path:
    sys.path.insert(0, HERE)
# route.py가 sticky/autoscale 상태 관리와 로스터 로딩의 원본이다(순환참조를 피하려고
# 이 방향으로만 import — route.py는 cn_run.py를 몰라도 된다). route.py를 직접 호출해도
# (사람이 CLI로, 혹은 Claude가 free 텍스트 생성에) 여기서 설정한 sticky/autoscale을
# 그대로 반영해서 같은 모델을 쓴다 — 두 스크립트가 상태를 공유하는 이유.
from route import (  # noqa: E402 — route.py의 __main__ 블록은 실행 안 됨
    classify, FREE_KW, LADDER_TIERS, load_roster, read_sticky, write_sticky, clear_sticky,
    read_autoscale, write_autoscale, resolve, autoscale_pick, FastModelBlocked,
    cwd_inside_skill_dir,
)


def default_base_config():
    return os.path.join(HERE, "base.config.yaml")


def oneoff_config_path():
    return os.path.join(HERE, "_oneoff.config.yaml")


def active_model(roster, override=None, autoscale_prompt=None, forced_ladder_tier=None, allow_fast=False):
    """우선순위 — override(--model 1회성 지정) > sticky >
    forced_ladder_tier(Claude가 SKILL.md 표에서 이미 정한 --tier, classify() 건너뜀) >
    autoscale(classify() 폴백) > free_slug.
    override(사람/Claude가 직접 지정한 slug)에만 allow_fast를 전달한다 — sticky·ladder·
    autoscale 경로는 로스터 기반이라 애초에 fast 슬러그가 나올 일이 없다(resolve()가
    그래도 한 번 더 검증)."""
    if override:
        return resolve(override, roster, allow_fast=allow_fast)
    sticky = read_sticky()
    if sticky:
        return resolve(sticky, roster)
    if forced_ladder_tier:
        ladder = roster["autoscale"]
        alias = ladder[forced_ladder_tier]
        slug, entry_tier, note = resolve(alias, roster)
        return slug, entry_tier, f"{note} [명시 지정: {forced_ladder_tier}→{alias}]"
    if autoscale_prompt is not None and read_autoscale():
        alias, tier, reason = autoscale_pick(autoscale_prompt, roster)
        slug, entry_tier, note = resolve(alias, roster)
        return slug, entry_tier, f"{note} [오토스케일 폴백: {tier}→{alias}, 사유: {reason}]"
    free_slug = roster["free_slug"]
    return resolve(free_slug, roster)


def is_git_dirty():
    """working tree가 clean한지 확인(B-6 안전망). git repo가 아니면 검사 자체를 건너뛴다
    (None 반환) — cn 위임이 git 없는 프로젝트에서도 동작해야 하므로."""
    try:
        check = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=10,
        )
        if check.returncode != 0:
            return None
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, timeout=10,
        )
        return bool(status.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        return None


def build_paid_config(base_config_path, slug):
    if not os.path.exists(base_config_path):
        print(f"[오류] base config 없음: {base_config_path}", file=sys.stderr)
        sys.exit(1)
    with open(base_config_path, "r", encoding="utf-8") as f:
        text = f.read()
    new_text, n = re.subn(r"(\n\s*model:\s*)\S+", r"\g<1>" + slug, text, count=1)
    if n == 0:
        print("[오류] base config에서 'model:' 줄을 찾지 못함 — 템플릿과 다른 구조인지 확인",
              file=sys.stderr)
        sys.exit(1)
    out_path = oneoff_config_path()
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(new_text)
    return out_path


def cmd_list_models(roster):
    sticky = read_sticky()
    current = sticky if sticky else roster["free_slug"]
    autoscale_on = read_autoscale()
    print("alias        tier   slug                                   note")
    for alias, entry in roster["models"].items():
        mark = " *" if entry["slug"] == current else ""
        manual = " (manual only)" if entry.get("manual_only") else ""
        print(f"{alias:<12} {entry['tier']:<6} {entry['slug']:<38} {entry.get('note',''):<20}{mark}{manual}")
    print(f"\ncn_run.py가 호출되면 사용할 모델: {current}{' (sticky)' if sticky else ' (free, sticky 없음)'}")
    ladder = roster.get("autoscale", {})
    scale_line = f"오토스케일: {'on' if autoscale_on else 'off'}"
    if autoscale_on:
        scale_line += (f"  (trivial={ladder.get('trivial')} / light={ladder.get('light')} / "
                        f"mid={ladder.get('mid')} / reason={ladder.get('reason')}, 상한={ladder.get('ceiling')})")
    print(scale_line)
    if not sticky and not autoscale_on:
        print("cn 위임 자체는 비활성(기본값) — sticky 또는 autoscale이 없으면 단순·기계적 편집도 "
              "Claude가 Sonnet 서브에이전트로 직접 처리하고 cn_run.py를 호출하지 않는다.")


def cmd_autoscale(action, roster):
    ladder = roster.get("autoscale", {})
    if action == "status":
        on = read_autoscale()
        print(f"오토스케일: {'on' if on else 'off'}")
        if on:
            print(f"  trivial={ladder.get('trivial')} light={ladder.get('light')} mid={ladder.get('mid')} "
                  f"reason={ladder.get('reason')} ceiling={ladder.get('ceiling')}")
        return
    if action == "on":
        write_autoscale(True)
        rungs = [ladder.get(k) for k in ("trivial", "light", "mid", "reason")]
        if len(set(rungs)) == 1:
            print(f"[설정 완료] 오토스케일 on — cn 위임이 활성화됩니다. sticky 모델이 없으면 항상 "
                  f"'{rungs[0]}'로 위임합니다(난이도 세분화 없음, manual_only 모델은 자동 선택 대상 아님). "
                  f"OpenRouter 크레딧이 차감될 수 있습니다. 끄려면: python cn_run.py --autoscale off")
        else:
            print(f"[설정 완료] 오토스케일 on — cn 위임이 활성화됩니다. sticky 모델이 없으면 프롬프트 "
                  f"난이도에 따라 trivial={ladder.get('trivial')} / light={ladder.get('light')} / "
                  f"mid={ladder.get('mid')} / reason={ladder.get('reason')} 중 하나로 자동 전환합니다"
                  f"(상한={ladder.get('ceiling')}, manual_only 모델은 자동 선택 대상 아님). "
                  f"OpenRouter 크레딧이 차감될 수 있습니다. 끄려면: python cn_run.py --autoscale off")
        return
    if action == "off":
        write_autoscale(False)
        print("[설정 완료] 오토스케일 off. sticky 모델이 설정돼 있으면 그게 여전히 우선(cn 위임 유지), "
              "없으면 cn 위임 자체가 비활성 상태(기본값)로 돌아갑니다.")
        return


def cmd_explain(prompt, roster, override, forced_ladder_tier=None, allow_fast=False):
    slug, tier, note = active_model(roster, override, autoscale_prompt=prompt,
                                     forced_ladder_tier=forced_ladder_tier, allow_fast=allow_fast)
    sticky = read_sticky()
    print(f"[설명] override={override!r} sticky={sticky!r} tier={forced_ladder_tier!r} "
          f"오토스케일={'on' if read_autoscale() else 'off'}")
    print(f"→ 선택된 모델: {slug} (tier={tier}) {note}")
    print("(--explain은 실제 cn 호출을 하지 않습니다 — 크레딧 소비 없음)")


def cmd_set_model(alias_or_slug, roster, allow_fast=False):
    """alias 'free'를 포함해 항상 sticky를 기록한다 — 'free로 고정'도 명시적 결정이므로
    (cn 위임 자체가 opt-in인 기본 상태에서) 이 호출 자체가 cn 위임을 활성화하는 신호다."""
    slug, tier, note = resolve(alias_or_slug, roster, allow_fast=allow_fast)
    write_sticky(slug)
    if tier == "free":
        print(f"[설정 완료] cn 위임을 활성화하고 '{slug}'(무료, 등급 없이 항상 고정)로 설정했습니다. "
              f"완전히 끄려면: python cn_run.py --reset-model (autoscale도 켜져 있다면 --autoscale off도)")
        return
    print(f"[설정 완료] 이후 모든 cn 위임을 '{slug}'(유료)로 고정합니다. "
          f"무료로 되돌리려면: python cn_run.py --set-model free / 완전히 끄려면 --reset-model")


def cmd_reset_model():
    clear_sticky()
    print("[설정 완료] sticky 모델 고정을 해제했습니다. autoscale이 꺼져 있다면 cn 위임 자체가 "
          "비활성 상태(기본값 — 단순 편집도 Claude가 직접/서브에이전트로 처리)로 돌아갑니다. "
          "autoscale이 켜져 있다면 오토스케일 기본값(Plan Mode 외엔 ling)으로 돌아갑니다.")


def _est_tokens(byte_len):
    """대략적인 토큰 추정치 — 정밀 계산이 아니라 KPI 오더 감(4바이트/토큰) 참고용."""
    return max(1, round(byte_len / 4))


def _run_cn_captured(cmd):
    """cn을 출력 캡처 모드로 실행하고 (returncode, stdout, stderr)를 반환한다.
    Windows npm 배치 스텁 우회(node 직접 호출) 경로는 기존 로직 그대로 유지."""
    if os.name == "nt":
        node_cmd = _resolve_node_direct_invocation(cmd[0])
        argv = (node_cmd + cmd[1:]) if node_cmd else None
        if argv is not None:
            result = subprocess.run(argv, capture_output=True, text=True,
                                     encoding="utf-8", errors="replace")
        else:
            # cn.js를 못 찾으면 기존 cmd.exe 경로로 폴백(따옴표 없는 프롬프트에서만 안전).
            result = subprocess.run(subprocess.list2cmdline(cmd), shell=True,
                                     capture_output=True, text=True,
                                     encoding="utf-8", errors="replace")
    else:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
    return result.returncode, result.stdout or "", result.stderr or ""


def cmd_run(prompt, roster, override, base_config_arg, extra_format,
            forced_ladder_tier=None, allow_dirty=False, readonly=False, allow_fast=False):
    # --auto(모든 도구 허용)는 에이전트가 프롬프트에 붙여넣은 코드보다 "직접 파일을 열어
    # 확인해야 한다"는 쪽으로 편향되어, 리뷰/분석처럼 파일 수정이 필요 없는 요청에서
    # 도구 호출이 애매해지면 "코드가 없다"고 응답하는 사례가 관찰됨(모델 무관, opus 포함
    # 재현됨). readonly=True면 --readonly(읽기 전용 도구만 허용)로 전환해 이 문제를 피한다.
    # 파일을 건드리지 않으므로 dirty working tree 검사도 적용하지 않는다.
    if not readonly:
        dirty = is_git_dirty()
        if dirty and not allow_dirty:
            print("[중단] working tree가 clean하지 않습니다(커밋되지 않은 변경 있음). cn 위임(--auto)은 "
                  "기존 변경과 뒤섞일 수 있어 기본적으로 막혀 있습니다 — 변경분을 커밋/스태시하거나, "
                  "위험을 인지하고 진행하려면 --allow-dirty를 추가하세요.", file=sys.stderr)
            sys.exit(3)

    slug, tier, note = active_model(roster, override, autoscale_prompt=prompt,
                                     forced_ladder_tier=forced_ladder_tier, allow_fast=allow_fast)

    base_config = base_config_arg or default_base_config()
    if not os.path.exists(base_config):
        print(f"[오류] base config 없음: {base_config} (--base-config로 잘못된 경로를 지정했는지 확인)",
              file=sys.stderr)
        sys.exit(1)

    if tier == "paid":
        config_path = build_paid_config(base_config, slug)
        print(f"[유료 호출] model={slug} note={note!r} config={config_path} "
              f"— OpenRouter 크레딧이 차감됩니다.", file=sys.stderr)
    else:
        config_path = base_config
        print(f"[무료 호출] model={slug}", file=sys.stderr)

    cn_path = shutil.which("cn")
    if not cn_path:
        print("[오류] 'cn' 실행 파일을 PATH에서 찾지 못함. "
              "npm install -g @continuedev/cli 로 설치했는지, PATH에 잡히는지 확인.",
              file=sys.stderr)
        sys.exit(1)

    cmd = [cn_path, "--config", config_path, "--readonly" if readonly else "--auto", "-p", prompt]
    if extra_format:
        cmd += ["--format", extra_format]

    # 캡처 모드로 실행 — stdout 크기를 알아야 [parent-return] KPI를 찍을 수 있다.
    # Windows 경로(node 직접 호출/폴백)는 기존 커맨드 그대로, 캡처만 추가.
    returncode, cn_stdout, cn_stderr = _run_cn_captured(cmd)
    if cn_stderr:
        sys.stderr.write(cn_stderr)
    sys.stdout.write(cn_stdout)
    parent_return_bytes = len(cn_stdout.encode("utf-8"))

    # git diff stat — --auto(파일 편집)에서만, best-effort(git 없거나 실패해도 조용히 스킵).
    # readonly는 파일을 안 건드리므로 대상 없음.
    if not readonly:
        try:
            diffstat = subprocess.run(
                ["git", "diff", "--stat"], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=10, check=False,
            )
            if diffstat.returncode == 0 and diffstat.stdout.strip():
                print(f"[diff] {diffstat.stdout.strip()}", file=sys.stderr)
        except (OSError, subprocess.SubprocessError):
            pass

    print(f"[parent-return] {parent_return_bytes}B (~{_est_tokens(parent_return_bytes)}tok 추정, "
          f"4B/tok 근사)", file=sys.stderr)

    sys.exit(returncode)


def _resolve_node_direct_invocation(cn_cmd_path):
    """cn.cmd(npm 배치 스텁)가 감싸는 실제 node 진입점을 찾아 [node.exe, cn.js]를 반환한다.
    못 찾으면 None(호출부가 기존 cmd.exe 폴백을 쓰게 함)."""
    base_dir = os.path.dirname(cn_cmd_path)
    cn_js = os.path.join(base_dir, "node_modules", "@continuedev", "cli", "dist", "cn.js")
    if not os.path.exists(cn_js):
        return None
    node_exe = shutil.which("node")
    if not node_exe:
        return None
    return [node_exe, cn_js]


def main():
    args = sys.argv[1:]
    roster = load_roster()
    if cwd_inside_skill_dir():
        print(f"[경고] cwd({os.getcwd()})가 스킬 폴더 자체로 보입니다 — 프로젝트 루트가 아닌 "
              f"여기서 실행하면 .env/상태 파일(.cmr-state.json)을 못 찾거나 엉뚱한 곳에 만들어 "
              f"위임이 조용히 실패할 수 있습니다(실측된 사례). 프로젝트 루트(.env가 있는 "
              f"디렉터리)에서 실행하세요.", file=sys.stderr)

    override = None
    prompt = None
    base_config_arg = None
    extra_format = "json"
    explain_mode = False
    forced_ladder_tier = None
    allow_dirty = False
    readonly = False
    allow_fast = False
    set_model_target = None
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-p", "--print"):
            i += 1
            prompt = args[i] if i < len(args) else ""
        elif a == "--model":
            i += 1
            override = args[i] if i < len(args) else None
        elif a == "--tier":
            i += 1
            forced_ladder_tier = args[i] if i < len(args) else None
            if forced_ladder_tier not in LADDER_TIERS:
                print(f"[오류] --tier 값은 {'/'.join(LADDER_TIERS)} 중 하나: '{forced_ladder_tier}'",
                      file=sys.stderr)
                sys.exit(2)
        elif a == "--allow-dirty":
            allow_dirty = True
        elif a == "--readonly":
            readonly = True
        elif a == "--allow-fast":
            allow_fast = True
        elif a == "--set-model":
            i += 1
            set_model_target = args[i] if i < len(args) else None
            if not set_model_target:
                print("사용법: python cn_run.py --set-model <alias|slug>", file=sys.stderr)
                sys.exit(2)
        elif a == "--reset-model":
            cmd_reset_model()
            return
        elif a == "--list-models":
            cmd_list_models(roster)
            return
        elif a == "--autoscale":
            i += 1
            action = args[i] if i < len(args) else None
            if action not in ("on", "off", "status"):
                print("사용법: python cn_run.py --autoscale on|off|status", file=sys.stderr)
                sys.exit(2)
            cmd_autoscale(action, roster)
            return
        elif a == "--explain":
            explain_mode = True
        elif a == "--base-config":
            i += 1
            base_config_arg = args[i] if i < len(args) else None
        elif a == "--format":
            i += 1
            extra_format = args[i] if i < len(args) else "json"
        elif a == "--auto":
            pass  # cn의 --auto는 기본 동작(readonly가 아니면 항상 --auto) — 습관적으로 붙여도 오류 내지 않는다
        else:
            print(f"[오류] 알 수 없는 옵션: {a}", file=sys.stderr)
            sys.exit(2)
        i += 1

    if set_model_target is not None:
        try:
            cmd_set_model(set_model_target, roster, allow_fast=allow_fast)
        except FastModelBlocked as e:
            print(f"[차단] {e}", file=sys.stderr)
            sys.exit(4)
        return

    if prompt is None:
        print("사용법: python cn_run.py -p \"<지시>\" [--model <alias|slug>] [--tier <ladder>] "
              "[--allow-dirty] [--readonly] [--allow-fast] "
              "| --set-model <alias|slug> [--allow-fast] "
              "| --reset-model | --list-models | --autoscale on|off|status | --explain -p \"...\"",
              file=sys.stderr)
        sys.exit(2)

    try:
        if explain_mode:
            cmd_explain(prompt, roster, override, forced_ladder_tier=forced_ladder_tier,
                        allow_fast=allow_fast)
            return

        cmd_run(prompt, roster, override, base_config_arg, extra_format,
                forced_ladder_tier=forced_ladder_tier, allow_dirty=allow_dirty, readonly=readonly,
                allow_fast=allow_fast)
    except FastModelBlocked as e:
        print(f"[차단] {e}", file=sys.stderr)
        sys.exit(4)


if __name__ == "__main__":
    main()
