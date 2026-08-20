# Changelog

## v3 — 로스터 개편: deepseek v4 0731 워크호스 + terra 절감

### Breaking / 마이그레이션 필요

- **로스터 정리**: `glm`, `deepseek`(v4-pro), `luna`, `flash-lite` alias 제거. sticky로 이 alias를 고정해뒀던 경우 `cn_run.py --list-models`에서 사라진 것을 확인하고 `--set-model`로 재설정 필요.
- **`deepseek-flash` slug 재지정**: `deepseek/deepseek-v4-flash`(0420) → `deepseek/deepseek-v4-flash-0731`. 오토스케일 `light`뿐 아니라 `mid`·`general`·`coding_mid`까지 이 alias로 통합(성능은 기존 `glm`과 동급인데 가격은 ~1/12).
- **`opus` slug 업그레이드**: `anthropic/claude-opus-4.8` → `anthropic/claude-opus-5`(동일 가격대에서 성능 상승). `fable`(`anthropic/claude-fable-5`) alias 신규 추가, `manual_only`.
- **`OPUS_KW` → `SONNET_KW` 재배치**(`route.py`): `설계`(단독)·`design a`·`trade-off`·`트레이드오프`·`왜 이렇게`·`최적화 알고리즘`·`optimize the algorithm`을 `OPUS_KW`(reason=terra)에서 제거해 1차로 `SONNET_KW`로 옮기려다, 자체 검토 중 `FREE_KW`("설명해"/"explain")와 우연히 겹쳐 free로 새는 경계 케이스를 발견 → 최종적으로 `SONNET_KW`(mid=deepseek-flash)에 정착. 일상적 설계/트레이드오프 질문이 terra로 과승급되지도, free로 과소평가되지도 않게. `tests/tier_cases.json` 2건 기대값이 `opus`→`sonnet`으로 변경, 신규 2건 추가.

### 추가

- **Claude fast 변형 차단**(`route.py`/`cn_run.py`): `resolve()`가 결과 slug에서 `claude-*-fast` 패턴을 감지하면 `FastModelBlocked`(exit 4)로 자동 차단 — fast 변형은 동일 성능에 가격만(대개 2배) 높기 때문. `--model`/`--set-model`에 `--allow-fast`를 명시해야만 우회 가능(alias 경유·raw slug 직접 지정 둘 다 적용). SKILL.md 계열 문서에는 "사용자가 fast를 명시해도 곧바로 우회하지 말고 먼저 되물어 확인받은 뒤에만 `--allow-fast`" 규칙을 명문화. 로스터 alias(`sonnet`/`opus`/`fable`)는 애초에 전부 non-fast라 이 가드는 raw slug 직접 지정을 노린 최후 방어선.
- **비용 원칙 #4·#5**(`SKILL.md`): (4) 직전 턴에 의존하는 후속 질문은 재분류/재위임하지 않고 메인 세션에서 이어간다 — 위임은 프롬프트 캐시를 깨고 맥락을 통째로 재전달해야 해서 오히려 손해. (5) "자세히/상세히" 요청이 없으면 출력은 기본적으로 간결하게(과도한 압축은 지양) — 위임 프롬프트 작성 시에도 동일 기준 적용(`references/cn.md`에 반영).
- **비용 원칙 #2·#4 보강 + cn 라이트터치 지시문**(`SKILL.md`/`references/cn.md`): 실측 단가(Sonnet 5 출력 $10/M vs deepseek-flash-0731 출력 $0.18/M, ~55배差) 기준으로 재검토 — cn 위임의 진짜 손익은 deepseek 단가가 아니라 "지시문 작성(Claude 출력)+diff 검토(Claude 입력)" 오버헤드에서 갈린다. 그래서 (a) 한 파일 몇 줄짜리 단발 수정은 애초에 위임을 고려하지 않고 직접 처리, (b) 이 세션에서 같은 코드를 곧 다시 다룰 가능성이 높으면 로컬 유지(캐시 연속성), (c) 지시문은 "자립형"이되 Claude가 미리 관련 파일을 다 grep/read해서 욱여넣지 않고 — `cn --auto`가 도구 접근권을 가진 에이전트라는 점을 활용해 탐색은 cn 자신에게 맡긴다(라이트터치). 이 계산은 파일 편집 위임(`cn_run.py`)에만 유리하게 적용되고 텍스트 생성 위임(`route.py`)은 결과를 그대로 relay해야 해서 여전히 약함 — 비용 원칙 #1이 이미 그 구분을 담고 있음.

### 배경

유저 피드백상 OpenRouter 위임 시 대부분의 작업이 `terra`로 흘러갔다. 저가 모델(DeepSeek V4 Flash 0731)의
성능이 크게 올라 기존 `mid` 모델(GLM-5.2)과 코딩 성능이 사실상 동일해진 것을 확인, 사다리를
`free → deepseek-flash(light·mid) → terra(reason)` 3단으로 단순화하고 분류기 민감도도 낮췄다.
Kimi K3는 검토했으나 가성비(코딩/달러)가 terra보다 낮아 로스터에 포함하지 않음. slug들은 MCP
재연결 후 `get-model`로 실재 확인했고, 그 과정에서 `claude-opus-5-fast`가 Fast mode(2배 가격) 변형임을
발견해 base 모델로 정정 — 이 발견을 계기로 fast 변형 차단 가드를 추가했다.

## v2 — 스킬 풋프린트 다이어트 + 안전망 (Fable 리뷰 반영)

### Breaking / 마이그레이션 필요

- **sticky/autoscale 상태 파일 이동**: 스킬 폴더 내부 `cn_active_model.txt`/`cn_autoscale.txt` → 프로젝트 루트 `.claude/.cmr-state.json`(단일 JSON). `route.py`가 첫 실행 시 구 파일을 감지하면 자동으로 새 위치로 옮기고 구 파일을 삭제한다 — 수동 조치 불필요. 프로젝트 루트 `.gitignore`에 `.claude/.cmr-state.json`을 추가해야 커밋되지 않는다(`references/setup.md` §7 참고, 기존 설치는 세팅 재실행 시 자동 반영).
- **`models.json` → `escalate_labels.json` 개명**: sonnet/opus ESCALATE 안내 라벨 전용 파일(배포 파일, 사용자 상태 아님). 실제 모델 로스터는 원래도 `cn_models.json`이었다 — README의 "이건 로스터가 아니다" 해명 문구는 이름 자체가 명확해져 삭제.

### 추가

- `route.py`/`cn_run.py`에 `--tier {trivial|light|mid|reason}` — Claude가 SKILL.md 표에서 이미 판정한 티어를 직접 전달하는 기본 경로. 미지정 시에만 내부 `classify()`가 폴백으로 재분류(이원 분류 충돌 방지).
- `cn_run.py`의 git-clean 안전망: working tree가 dirty하면 위임을 기본 차단(`--allow-dirty`로 강제 가능).
- `route.py`의 free quota 소진(429 반복) 감지 시 `suggestion` 필드로 Sonnet 서브에이전트 폴백 제안.
- `tests/tier_cases.json` + `tests/run_tier_cases.py` + `.github/workflows/tier-classification.yml` — 분류 회귀 테스트 CI(API 키/크레딧 불필요, PR마다 실행).
- lite 프로필: OpenRouter 키 발급 없이 Claude 모델끼리만 스케일링하는 설치 경로(별도 절차 없음 — `references/setup.md` §0 "full vs lite" 참고).

### 변경

- SKILL.md 본문 5.1KB → 2KB 이하로 압축, description 40%+ 축소(트리거 키워드는 전부 보존). 세부 설명은 `references/`로 이동.
- CLAUDE.md 라우팅 앵커 최대 2줄로 축소.
- README의 티어 판정표를 SKILL.md로 단일화(README는 요약 + 링크만 유지) — 두 문서가 서로 다른 말을 하는 드리프트 방지.
- 비용 서술에서 근거 없는 "서브에이전트 손익분기 ≈ 350토큰" 수치를 제거하고 원리(메인 컨텍스트 보호) 중심으로 교정.
- opusplan 전제를 Opus 미보유 요금제(Pro 등)에서도 자연 강등되도록 조건화, API 종량제 사용자를 위한 비용 계산 차이 안내 추가.
