---
name: claude-multi-model-router
description: Route dev tasks ("수정/구현/리팩터/디버그해줘", fix/implement/refactor/debug, any coding request, "토큰 아껴", "사용량") to the cheapest reliable tier — conserves Claude usage.
---

# claude-multi-model-router — 티어 라우팅

전제: `opusplan` → 플랜=Opus, 실행=Sonnet. Opus 미보유 요금제는 플랜도 자동 Sonnet 강등 — 종량제 비용差: setup.md §6.

## 스크립트 호출 (전역 설치 기준)

`route.py`/`cn_run.py`는 `~/.claude/skills/claude-multi-model-router/`에 있다 — 아래 표의 이름은 줄임말이라, 실제로는 항상 전체 경로로, 프로젝트 루트(cwd)에서 호출한다: `python ~/.claude/skills/claude-multi-model-router/cn_run.py -p "..."` (이름만 치면 "No such file"). 특정 모델 지정은 `cn_run.py --model <alias> -p "..."` — `--auto` 옵션은 필요 없다(기본이 파일 편집, 읽기 전용만 `--readonly`). Python이 있으면 `cn --auto ...`를 직접 치지 않는다 — 모델 지정·sticky·오토스케일이 전부 무시된다(그건 Python 없을 때의 폴백, references/cn.md).

## 티어 판정

기본은 Claude 모델끼리만 스케일링, OpenRouter는 sticky/autoscale 켜기 전까지 미개입(공통 스위치). lite 설치(스크립트 없음)면 ON 열 무시, 항상 OFF — 호출 전 파일 존재 확인.

| 작업 | OFF(기본) | ON |
|---|---|---|
| 설계·원인분석 | 플랜 모드 | 플랜 모드(Opus, `opusplan` 자동) + 위임 켜져있으면 sol 자동 교차검증 → 반영 후 확정. 최상급(fable/astra/opus)은 `--set-model`로만 |
| 짧은 코드·질의 | 메인 세션(Sonnet) | `route.py "..."` |
| 파일 수정(다수/기계적) | Sonnet 서브에이전트 | `cn_run.py -p "..."` |
| 탐색·요약·번역 | Haiku 서브에이전트 | `route.py --out FILE "..."` |

오토스케일 on이면 Plan Mode 외 모든 위임은 `ling`(Ling 3.2 Flash) 하나로 통일된다(세분화 없음 — `--tier` 지정 불필요, 사다리 4칸이 전부 같은 곳을 가리키게 `cn_models.json`에서 데이터로 맞춰뒀다). 최상급 모델은 `--set-model`로만 수동 접근. 상세: references/cn.md.

## 비용 원칙

1. free 위임은 결과를 내가 재생산하면 손해 — 파일 직접 적용/짧은 결과만 이득.
2. 서브에이전트/cn 위임 절약은 단가差가 아니라 메인 컨텍스트 보호(이후 턴 input 절감)에서 나옴 — 그래서 한 파일 몇 줄짜리 단발 수정은 위임을 고려하지 않고 직접 처리한다(지시문 작성+diff 검토 오버헤드가 작업량보다 커질 수 있음). 다수·반복 패턴일 때만 위임 가치가 생긴다. **단, 오토스케일이 켜져 있으면 이 손익분기를 적용하지 않는다** — 단발 수정도 적극적으로 위임(ling 원가가 낮아 오버헤드를 감수할 가치가 있음).
3. free 모델은 신뢰도 낮음 — 단순·기계적만, 결과는 항상 diff 검토.
4. 캐싱 보존: 직전 턴에 의존하는 후속 질문(방금 답한 내용에 대한 설명·이유 등)이나, 이 세션에서 곧 다시 다룰 가능성이 높은 코드는 재분류/재위임하지 않고 메인 세션에서 그대로 이어간다 — 위임·서브에이전트 전환은 프롬프트 캐시를 깨고 맥락을 통째로 다시 넘겨야 해서 오히려 손해. 직전 맥락과 무관하고 이 세션에서 다시 안 만질 새 작업일 때만 신규 위임 대상.
5. 출력 토큰도 비용이다 — 사용자가 "자세히/상세히/구체적으로" 등을 요청하지 않는 한 기본 응답은 간결하게(핵심만, 과도한 압축은 지양). 위임 프롬프트를 짤 때도 동일 기준을 넣는다.
6. Worker(cn/route.py) 결과를 내 컨텍스트로 역류시키지 않는다 — 원칙 #5대로 위임 지시문 자체를 간결하게 짜는 게 유일한 레버다(대부분 이걸로 끝남, 실측 369B). "다른 모델에 교차검증 위임 → 내가 취합해서 종합 답변"(이 스킬의 주 사용례)은 정의상 결과를 전부 다시 읽어야 하므로 저장-후-재독해 같은 우회는 시도하지 않는다 — `cn_run.py --readonly -p "..."`로 바로 받는다. `--auto` 파일 편집은 원래도 짧다. 상세: references/cn.md.
7. Plan Mode 자동 sol 교차검증 — 굵직한 설계 작업으로 Plan Mode에 들어가 플랜 파일 초안을 다 쓴 뒤, `ExitPlanMode` 호출 전에 위임(sticky 또는 autoscale)이 켜져 있으면 `cn_run.py --model sol --readonly -p "<plan 파일 경로>를 읽고 교차검증해줘..."`를 1회 실행하고 지적사항을 반영한다. 위임이 꺼져 있으면 생략(지금처럼 단독 플랜). sol 호출이 실패해도(레이트리밋 등) 블로킹하지 않고 그대로 진행 — best-effort.
8. 오토스케일 on일 땐 위임 대상 모델이 항상 `ling` 하나이므로, 매 요청마다 trivial~reason 중 뭔지 스스로 판단할 필요가 없다 — 그 판단 자체가 로컬 토큰(thinking)이고, 어떤 값이 나와도 라우팅 결과가 똑같아 판단 비용을 쓸 이유가 없다. 위임 여부만 판단하고(원칙 #2) 세부 등급은 신경 쓰지 않는다.

## OpenRouter 켜기/끄기 + 안전망

전환 신호("무료모델 써줘"/"오토스케일 켜줘"/"X로"/"그만") 보일 때만 references/cn.md 읽기. 파일 편집 위임은 working tree clean일 때만(`cn_run.py` 자체 검사, dirty면 `--allow-dirty` 필요).

## 보조

- `route.py --tier-only "설명"` — 분류 힌트만(무료, 호출 없음)
- 유료 모델 역할별 선택: model-picker 스킬
- 설치: references/setup.md · sticky 고지/quota 폴백/프롬프트 인젝션 주의: references/cn.md
