---
name: claude-multi-model-router
description: Route dev tasks ("수정/구현/리팩터/디버그해줘", fix/implement/refactor/debug, any coding request, "토큰 아껴", "사용량") to the cheapest reliable tier — conserves Claude usage.
---

# claude-multi-model-router — 티어 라우팅

전제: `opusplan` → 플랜=Opus, 실행=Sonnet. Opus 미보유 요금제는 플랜도 자동 Sonnet 강등 — 종량제 비용差: setup.md §6.

## 티어 판정

기본은 Claude 모델끼리만 스케일링, OpenRouter는 sticky/autoscale 켜기 전까지 미개입(공통 스위치). lite 설치(스크립트 없음)면 ON 열 무시, 항상 OFF — 호출 전 파일 존재 확인.

| 작업 | OFF(기본) | ON — `--tier <ladder>`로 명시 위임 |
|---|---|---|
| 설계·원인분석 | 플랜 모드 | `reason`(`terra`,상한). 최상급은 `--set-model`로만 |
| 짧은 코드·질의 | 메인 세션(Sonnet) | `route.py --tier mid ...` |
| 파일 수정(다수/기계적) | Sonnet 서브에이전트 | `cn_run.py --tier <t> -p "..."` |
| 탐색·요약·번역 | Haiku 서브에이전트 | `route.py --tier <t> --out FILE "..."` |

ladder: `trivial`(진짜 무료)<`light`·`mid`(`deepseek-flash`, deepseek v4 0731 워크호스 공용)<`reason`(`terra`,ceiling). 표에서 판정한 티어를 `--tier`로 직접 넘긴다 — 내부 `classify()`는 `--tier` 미지정 시만 폴백(이원 분류 방지). 상세: references/cn.md.

## 비용 원칙

1. free 위임은 결과를 내가 재생산하면 손해 — 파일 직접 적용/짧은 결과만 이득.
2. 서브에이전트/cn 위임 절약은 단가差가 아니라 메인 컨텍스트 보호(이후 턴 input 절감)에서 나옴 — 그래서 한 파일 몇 줄짜리 단발 수정은 위임을 고려하지 않고 직접 처리한다(지시문 작성+diff 검토 오버헤드가 작업량보다 커질 수 있음). 다수·반복 패턴일 때만 위임 가치가 생긴다.
3. free 모델은 신뢰도 낮음 — 단순·기계적만, 결과는 항상 diff 검토.
4. 캐싱 보존: 직전 턴에 의존하는 후속 질문(방금 답한 내용에 대한 설명·이유 등)이나, 이 세션에서 곧 다시 다룰 가능성이 높은 코드는 재분류/재위임하지 않고 메인 세션에서 그대로 이어간다 — 위임·서브에이전트 전환은 프롬프트 캐시를 깨고 맥락을 통째로 다시 넘겨야 해서 오히려 손해. 직전 맥락과 무관하고 이 세션에서 다시 안 만질 새 작업일 때만 신규 위임 대상.
5. 출력 토큰도 비용이다 — 사용자가 "자세히/상세히/구체적으로" 등을 요청하지 않는 한 기본 응답은 간결하게(핵심만, 과도한 압축은 지양). 위임 프롬프트를 짤 때도 동일 기준을 넣는다.

## OpenRouter 켜기/끄기 + 안전망

전환 신호("무료모델 써줘"/"오토스케일 켜줘"/"X로"/"그만") 보일 때만 references/cn.md 읽기. 파일 편집 위임은 working tree clean일 때만(`cn_run.py` 자체 검사, dirty면 `--allow-dirty` 필요).

## 보조

- `route.py --tier-only "설명"` — 분류 힌트만(무료, 호출 없음)
- 유료 모델 역할별 선택: model-picker 스킬
- 설치: references/setup.md · sticky 고지/quota 폴백/프롬프트 인젝션 주의: references/cn.md
