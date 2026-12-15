# Changelog

## v6 — 워크호스 ling 교체, 로스터 갱신, 전역 설치 기준 정리 (2026-12)

### 변경

- **오토스케일 워크호스 `glm-flash` → `ling`**(`inclusionai/ling-3.2-flash`, $0.30/$0.90 per M). 사다리 5칸과 `roles`(coding_simple/coding_mid/general)가 모두 `ling`. 같은 파일 생성 테스트에서 `ling`은 도구 호출로 실제 파일을 만들었고(실행 `ok` 확인), 후보였던 `ember`(`meta/muse-ember-1.1:free`)는 파일을 만들지 않고 JSON 텍스트만 출력해 탈락(수동용 별칭으로만 유지). `glm-flash`는 폴백/수동용으로 남김.
- **로스터 버전 갱신**(OpenRouter `/models` 실재 확인): `sonnet`→5.5, `opus`→5.5, `fable`→5.2, `astra`→`gpt-6.3-astra`, `terra`→`gpt-6.1-terra`, `sol`→`gpt-6.2-sol`. 신규 `neon`(`google/gemini-4-neon`, manual_only), `ember`(수동용).
- **전역 설치 기준 문서화**: 키는 사용자 환경변수 `OPENROUTER_API_KEY`가 기본(프로젝트 `.env` 불필요, 등록 후 Claude Code 재시작 필요). `SKILL.md`에 "스크립트 호출" 절 추가 — 스크립트는 전체 경로로 프로젝트 루트에서 호출, 특정 모델은 `cn_run.py --model`, Python이 있으면 `cn --auto` 직접 호출 금지.

### 버그 수정

- **`cn_run.py --auto`가 "알 수 없는 옵션"으로 거부되던 문제** — 기본 동작이 이미 `--auto`이므로 아무 일도 하지 않는 옵션으로 허용.
- **`tests/run_tier_cases.py`가 한글 Windows(cp949)에서 `UnicodeDecodeError`로 죽던 문제** — 서브프로세스 출력을 UTF-8로 디코딩.
- 컴파일 캐시(`__pycache__/*.pyc`)를 저장소 추적에서 제거.

## v5 — Plan Mode 이분기 라우팅 (세분화 폐지, glm-flash 통일)

### 배경

라우팅 방식을 어떻게 바꿀지 세 번 뒤집힌 논의 끝에 정리됐다: (1) 티어 판정을 `classify()`(Python 키워드) 대신 Claude가 직접 판단하자는 제안 → (2) 그런데 Claude가 직접 판단하면 그 판단 자체에 로컬 토큰(thinking)이 들어 오토스케일의 목적(로컬 토큰 절감)과 모순 → (3) 그럼 `classify()`를 쓰자니 키워드 기반이라 품질이 아쉬움 → (4) 최종 결론: "얼마나 세분화해서 판정하느냐" 자체가 문제였다. Plan Mode 진입 여부는 Claude가 요청을 이해하는 과정에서 거의 공짜로 나오는 판단이라 그대로 쓰고, **Plan Mode가 아닌 나머지는 trivial/light/mid/reason으로 세분화하지 않고 전부 하나의 모델로 통일**한다 — 세분화가 사라지면 `classify()`의 판정 품질도, 그 판정에 드는 로컬 토큰도 더 이상 문제가 되지 않는다(어떤 값이 나와도 목적지가 같아지므로).

### Breaking / 마이그레이션 필요

- **`deepseek-flash` 별칭이 `glm-flash`로 개명**(slug도 `deepseek/deepseek-v4-flash-0731` → `z-ai/glm-5.3-flash`로 교체). sticky로 `deepseek-flash`를 고정해뒀던 세션은 `--list-models`에서 사라진 것을 확인하고 `--set-model glm-flash`로 재설정.
- **오토스케일 사다리의 light/mid/reason 세분화가 사라졌다** — `cn_models.json`의 `autoscale` 블록 5칸(trivial/light/mid/reason/ceiling)이 전부 `glm-flash`를 가리키도록 통일됐다. 기존에 `reason`(terra)이 담당하던 고난도 위임도 이제 `glm-flash`가 받는다 — 품질이 안 맞으면 `--set-model`로 상급 모델을 수동 지정.
- **`terra`가 `manual_only`로 강등** — 오토스케일이 더 이상 자동 선택하지 않는다(별칭·slug 자체는 유지, `--set-model terra`로 계속 접근 가능).

### 추가

- **`glm-flash`**(`z-ai/glm-5.3-flash`) — 신규 오토스케일 기본 워크호스. $0.07125/M in, $0.2375/M out.
- **`fable` 5.1로 업그레이드**(`anthropic/claude-fable-5` → `anthropic/claude-fable-5.1`).
- **`astra`**(`openai/gpt-6-astra`) 신규 추가, `manual_only` — 사용자가 명시적으로 요청할 때만.
- **Plan Mode 자동 sol 교차검증**(SKILL.md 원칙 #7): 굵직한 설계 작업으로 Plan Mode에 들어가 플랜 파일 초안을 다 쓴 뒤, `ExitPlanMode` 호출 전에 위임이 켜져 있으면 `cn_run.py --model sol --readonly`로 플랜을 1회 교차검증하고 지적사항을 반영한다. 위임이 꺼져 있으면 생략. `sol`은 승격시키지 않고 `manual_only`를 유지한 채 이 훅에서만 `--model`로 명시 호출한다(manual_only는 오토스케일 자동 선택만 막을 뿐 명시 지정은 막지 않음 — 실측 확인됨).
- 비용 원칙 #2("단발 수정은 위임 안 함")에 완화 조건 추가 — 오토스케일이 켜져 있으면 이 손익분기를 적용하지 않고 단발 수정도 적극적으로 위임.
- `cn_run.py --autoscale on`의 안내 메시지가 사다리 4칸이 전부 같은 모델을 가리킬 때 이를 감지해 단순화된 문구를 출력하도록 수정(기존엔 `trivial=...(진짜 무료)`를 하드코딩해서, trivial이 유료 모델을 가리키게 된 v5 로스터에서 사실과 다른 문구를 출력하는 버그가 있었음).

### 버그 수정 — 스킬 폴더에서 실행하면 위임이 조용히 실패하던 문제

전역(`~/.claude/skills/`)에 설치해두고 여러 프로젝트를 오가며 쓰다가, "오토스케일이 켜져 있는데도 light/mid급 작업의 90% 이상이 로컬 Claude가 처리한 것 같다"는 체감 문제가 실제로 재현됐다. 원인 조사 결과 스킬 폴더 안에 `.claude/.cmr-state.json`이 잘못 생성돼 있는 게 발견됐다 — 과거에 `cn_run.py`/`route.py`를 프로젝트 루트가 아니라 **스킬 폴더 자체를 cwd로 두고** 실행한 적이 있었다는 증거다. 그 위치엔 진짜 `.env`가 없어(`.env.example`만 있음) `OPENROUTER_API_KEY`를 못 찾았고, 위임 호출이 실패할 때마다 Claude가 조용히 로컬 처리로 되돌아간 것으로 추정된다.

- **`route.py`에 `cwd_inside_skill_dir()` 추가** — cwd가 스킬 폴더 자체이거나 그 하위인지 검사. `cn_run.py`도 import해서 `main()` 시작 시 매번 검사(모든 서브커맨드 공통).
- cwd가 스킬 폴더로 보이면: `cn_run.py`는 즉시 stderr에 경고, `route.py`는 `OPENROUTER_API_KEY 없음` 에러 메시지에 "지금 cwd가 스킬 폴더 자체로 보인다"는 힌트를 추가.
- 잘못 생성됐던 `.claude/.cmr-state.json`을 전역 스킬 폴더에서 삭제, v5 로스터를 전역에 재배포.
- **설치 문서에 환경변수 대안 추가**(`references/setup.md` §5): 스킬을 전역 설치해 여러 프로젝트에서 쓸 경우, 프로젝트마다 `.env`를 만드는 대신 `OPENROUTER_API_KEY`를 OS 환경변수로 한 번만 등록하는 방법(Windows/macOS·Linux 각각)과 우선순위(환경변수가 프로젝트별 `.env`보다 항상 우선), 키 로테이션 시 참고사항을 기록. 이번에 실제로 이 방식으로 전환함.

## v4 — Worker→Parent 컨텍스트 역류 방지 (`cn_run.py --out`)

### 배경

`skill-feedback.md`(외부 피드백) + `sol`(openai/gpt-5.6-sol, readonly 교차검증) 두 경로로 "Worker 결과가 Claude 컨텍스트로 역류하는 게 CMR의 진짜 비용 축"이라는 지적을 받아 실측 검증. 가설과 달리 `cn_run.py --auto`(파일 편집) 경로는 이미 안전했다 — cn이 `--format json --auto`에서 최종 요약만 찍어 실측 300~650B(≈150tok 미만) 수준. 실제 위험은 `--readonly`(리뷰/분석) 경로였다: 모델 응답 전문이 그대로 stdout으로 나가 실측 7,964B(≈1,991tok)까지 커졌고, 세션 중 sol 교차검증 호출 결과가 커서 실제로 `tail`로 잘라내야 했던 사례로 재현됨. `route.py`는 이미 `--out FILE`로 이 문제를 해결해뒀는데 `cn_run.py --readonly`엔 대응 옵션이 없던 게 원인.

### 추가

- **`cn_run.py --out FILE`**(`--readonly`와 함께 사용): 응답 본문을 파일에 저장하고 stdout엔 `{status, tier, model, saved_to, bytes}` 메타만 반환(`route.py --out`과 동일 패턴). 실측: 8,201B 리뷰 응답 → stdout 262B로 감소(약 96.7%↓).
- **`[parent-return]`/`[diff]` KPI 로그**(stderr): 모든 `cn_run.py` 호출 후 실제로 호출측(Claude) 컨텍스트에 반환된 바이트/추정 토큰을 출력. `--auto`는 실행 전후 `git diff --stat`도 함께 찍어(cn 자체 출력 신뢰 여부와 무관하게) 변경 범위를 바로 확인 가능.
- 내부적으로 `subprocess.run(cmd)`(stdout 상속)를 캡처 모드(`capture_output=True`)로 전환 — 기존 프로그램적 소비자(stdout JSON 파싱)와의 호환은 `--out` 미지정 시 캡처한 내용을 그대로 재출력해 유지.
- `SKILL.md` 비용 원칙 #6, `references/cn.md`에 "Worker 결과를 Parent로 역류시키지 않는다" 절 추가.

### 채택하지 않은 제안 (실측 근거로 보류)

외부 피드백의 나머지 제안은 교차검증 결과 이번 범위에서 제외: (a) 빌드/테스트 통과 시 Claude 재검증 자동 생략 — 현재 검증 계약(scope/test 확인)이 없어 무조건 accept는 위험, 후속 과제로 보류. (b) trivial/light 규칙 기반 즉시 라우팅 — `route.py classify()`가 이미 대부분 구현, 증분 효과 낮음. (c) Claude Code bypass fast path — 스킬 내부 개선만으로는 불가(별도 CLI 진입점 필요), 사용 빈도 미검증.

### 실험 — `cn` 세션 체이닝(`--resume`/`--fork`)으로 cross-call 캐시 히트 (코드 미반영, 기록만)

skill-feedback.md가 3순위로 제안한 "OpenRouter cache hit 강화"를 실측. `cn`은 `--resume`(마지막 세션 이어가기)/`--fork <sessionId>`(특정 세션에서 분기)를 지원하고, 별도 프로세스로 다시 호출해도 대화가 이어지며 실제로 강한 캐시 히트가 확인됐다(연속 턴에서 prompt 1,872tok 중 1,792tok=95.7% 캐시 히트, deepseek-flash 기준).

다만 코드로 옮기기엔 근거가 아직 불충분해서 보류한다:
- **`--resume`은 위험하다** — cwd가 아니라 **전역으로 가장 최근 세션**을 이어받는다. 실측: 다른 스크래치 디렉터리에서 무관한 세션을 하나 만든 뒤 원래 작업 디렉터리로 돌아와 `--resume`을 쓰니 그 무관한 세션을 이어받았다 — 다른 작업의 맥락이 새 위임에 섞여 들어갈 수 있는 정확성 리스크.
- **`--fork <명시 세션ID>`는 cwd와 무관하게 정확한 세션을 안전하게 이어받지만**, 실측 1회에서는 이어받은 새 턴의 캐시 히트가 0이었다 — TTL 만료인지 fork 자체의 구조적 한계인지 이번 표본으로는 구분 불가.
- 세션을 이어붙이면 프롬프트가 매 턴 누적 성장한다 — SKILL.md 비용 원칙 1·2(Claude가 불필요한 일을 하지 않게 하고, raw token을 먼저 줄인다)와 정면으로 긴장 관계이고, 캐시는 skill-feedback.md 자신도 3순위로 명시했다.

결론: 재현성 검증(지연 없는 연속 `--fork` 2~3회, TTL 경계 확인) 없이는 구현하지 않는다. 안전하게 하려면 세션ID를 CMR이 직접 추적해 명시적 `--fork`로만 이어야 하고(암묵적 `--resume` 금지), 이 안전장치의 복잡도 대비 이득이 재현되는지가 먼저다.

### 정정 — `--out` 가이드 우선순위 오류

v4 발표 당시 "readonly 응답이 길 것으로 예상되면 `--out`을 기본으로 쓴다"고 안내했는데, 두 가지가 빠져 있었다:

1. **원칙 #5(간결한 출력)를 먼저 적용했어야 한다.** v4 실측에 쓴 리뷰 프롬프트가 "최소 8개 이상 지적사항을 상세히 작성해"였다 — 이미 원칙 #5(위임 지시문도 간결 기준 적용)를 어긴 프롬프트로 "응답이 크다"를 실증한 셈. 같은 파일을 "핵심 문제 2~3개만 한 줄씩"으로 다시 요청하니 `--out` 없이도 369B(≈92tok)로 끝났다 — 대부분의 readonly 위임은 지시문만 간결하게 짜면 `--out` 자체가 불필요하다.
2. **`--out`은 "결국 내가 전체를 다시 Read할 거면" 이득이 없다.** stdout 메타(≈260B)는 작지만, 그 뒤에 Claude가 저장된 파일을 Read로 전부 읽어 사용자에게 그대로 전달한다면 `메타 + 전체 재독해` ≈ `원래 stdout으로 바로 받기`와 총량이 같거나(왕복 1회 추가로) 더 나쁘다. v4의 벤치마크 시나리오(리뷰 결과를 사용자에게 relay)가 정확히 이 경우였다 — 측정한 stdout 축소율(92~94%)은 정확했지만 "그래서 이득"이라는 결론은 후속 Read 비용을 빼놓아 과장이었다.

`SKILL.md` 비용 원칙 #6, `references/cn.md`를 "① 먼저 지시문을 간결하게 → ② 그래도 항목 수 자체가 많아 길 수밖에 없고 + 내가 전체를 다시 읽을 필요가 없는 경우에만 `--out`" 순서로 재작성. `--out`은 부분 확인(grep/일부만 Read)이나 참고용 로그 저장처럼 **Claude가 전체를 소비하지 않는** 경우에만 실제 이득이 있다.

**후속 — 이 스킬의 주 사용 패턴에 대입하면 `--out`은 사실상 거의 안 쓴다.** 사용자가 CMR을 실제로 쓰는 방식은 "위임을 켜고 다른 모델(sol 등)에 교차검증을 시킨 뒤 Claude(나)가 결과를 취합해서 종합 답변"이 기본이다 — 이건 정의상 ②의 "결국 내가 전체를 다시 읽어야 하는" 경우 그 자체다. 즉 이 스킬의 주력 워크플로에서는 `--out`을 쓸 이유가 거의 없고, `--readonly -p "..."`로 바로 stdout에서 받는 게 항상 더 낫다.

### 제거 — `--out` 엔드포인트 자체를 삭제

위 정정에서 "`--out`은 좁은 예외 상황에만 남겨둔다"고 했으나, 그 예외 상황 자체도 이 프로젝트에서는 실재하지 않는다는 지적을 받았다: (a) 사람이 파일을 직접 읽는 경우조차 보통 "다시 Claude에게 읽혀서 알려달라"고 시키므로 "Claude가 안 읽는" 케이스가 사실상 없고, (b) 옵션 설명 자체가 `SKILL.md`/`references/cn.md`에 계속 남아있으면 그 문서가 로드될 때마다 거의 안 쓰는 분기를 위한 텍스트를 매번 컨텍스트에 태우는 셈이라 손해다. 코드(`cn_run.py`의 `--out` 플래그·`out_file` 인자·`_extract_response_text()`)와 문서 양쪽에서 완전히 제거 — 부분적으로 죽은 기능을 "혹시 몰라서" 남겨두지 않는다. `[parent-return]`/`[diff]` KPI 로그는 관측성 목적으로 그대로 유지(코드 크기·문서 부담이 거의 없고 회귀 감지에 유용).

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
