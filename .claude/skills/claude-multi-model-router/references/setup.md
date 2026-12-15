# 설치 / 설정 (1회)

## 0. 사용자가 "세팅해줘"/"설치해줘"라고 하면 — 이 문서를 그대로 실행한다

사용자가 클론/설치 명령만 실행하고 나머지는 Claude에게 맡기는 경우가 기본 시나리오다. 아래 표 순서대로, 이미 있으면 건드리지 않고 없으면 만든다 — **기존 파일 내용을 통째로 덮어쓰지 않는다** (특히 CLAUDE.md·settings.json은 이미 진행 중인 다른 프로젝트의 파일일 수 있다).

| 순서 | 확인 | 없으면 |
|---|---|---|
| 1 | `.claude/skills/claude-multi-model-router/`, `.claude/skills/model-picker/` 존재? | 이미 클론/설치된 상태가 전제 — 없으면 README 설치 명령부터 안내 |
| 2 | `cn --version` 성공하는지 | `npm install -g @continuedev/cli` — **전역 설치이니 먼저 사용자에게 한 줄 확인** 받고 실행. 이 스킬의 핵심 가치(파일 편집 위임 시 로컬 코드가 Claude 컨텍스트를 왕복하지 않음)는 `cn` 없이는 안 나오므로, **기본은 설치를 진행하는 쪽으로 확인을 구한다** — "설치할까요, 건너뛸까요"처럼 대등한 양자택일로 묻지 않는다 |
| 3 | 사용자 전역 환경변수 `OPENROUTER_API_KEY`가 있는지 (`[Environment]::GetEnvironmentVariable('OPENROUTER_API_KEY','User')` — 값은 출력하지 말고 유무만) | **있으면 통과 — 프로젝트 `.env`를 만들지 않는다**(2026-11-17부터 전역 환경변수 방식이 기본). 없으면 §5 절차로 사용자 환경변수 등록을 안내. 프로젝트마다 다른 키가 꼭 필요할 때만 루트 `.env` 방식(§5) |
| 4 | (프로젝트 `.env`를 쓰는 경우만) 루트 `.gitignore`에 `.env` 줄이 있는지 | 없으면 파일 끝에 `.env` 한 줄만 추가 — 기존 내용은 보존. 전역 환경변수만 쓰면 이 단계는 건너뜀 |
| 5 | 프로젝트 CLAUDE.md에 "## 라우팅 (필수)" 헤더가 이미 있는지 | 있으면 건드리지 않음(중복 삽입 금지). 없으면 CLAUDE.md 맨 끝에 §2의 앵커 블록만 추가(파일 자체가 없으면 새로 생성) — 이미 진행 중이던 프로젝트의 기존 CLAUDE.md 내용은 절대 지우거나 다시 쓰지 않는다 |
| 6 | `~/.claude/settings.json`에 `model`/`permissions.defaultMode`가 §1과 같은지 | Read로 기존 JSON을 먼저 읽고, 없는 키만 채워 넣는 형태로 병합 — 이미 있는 `permissions.allow` 배열이나 다른 커스텀 키(`theme`, `tui` 등)는 절대 지우지 않는다. `effortLevel`은 의도적으로 건드리지 않는다(§1 참고). **이것도 전역 파일이라 고치기 전에 한 줄 확인** |

3~5번(프로젝트 로컬 파일)은 가역적이고 이 프로젝트 스코프라 확인 없이 바로 진행해도 된다. 2번(전역 npm)과 6번(전역 settings.json)은 이 프로젝트 밖에도 영향을 주므로 진행 전 한 줄 확인을 받는다 — 단, **"확인이 필요하다"가 "그러니 안 하는 쪽(lite)이 더 쉬운 기본값"이라는 뜻은 아니다.** 2번 확인 문구에 "설치 안 하면 lite로 계속 진행 가능", "답 안 주셔도 lite로 넘어갈게요" 같은, lite를 저항 없는 무응답 기본값처럼 들리게 하는 표현을 넣지 않는다 — 설치 여부를 묻고 답을 기다린다.

### full vs lite

**기본값은 full이다.** lite는 사용자가 **먼저** OpenRouter 키 발급 부담이나 회사 정책상 외부 API 호출 금지를 언급했을 때만 대안으로 안내하는 경로이지, Claude가 먼저 권하거나 설치 확인의 대칭적 대안으로 나란히 제시하는 옵션이 아니다. 신호가 없으면 2번(cn 설치) 확인 후 3번(OPENROUTER_API_KEY)까지 이어서 진행한다.

lite 자체는 별도 설치 절차나 플래그 없이, 위 표에서 **2·3번(cn 설치, OPENROUTER_API_KEY)을 건너뛰면 그 자체로 lite**가 되는 구성이다. SKILL.md 티어 판정표는 `route.py`/`cn_run.py`가 없으면 항상 OFF 열(Claude 모델끼리만 스케일링)로 처리하도록 이미 짜여 있으므로, 두 스크립트나 `.env`가 없어도 에러 없이 동작한다 — Claude가 호출 전에 파일 존재를 먼저 확인하기 때문이다. 나중에 마음이 바뀌면 2·3번을 그때 채워 넣기만 하면 full로 전환된다(역방향도 마찬가지 — 단순히 안 쓰면 됨). 사용자가 2번 설치를 명시적으로 거절한 경우에만 "그러면 lite로 진행하겠습니다"라고 결과를 알리고 넘어간다.

## 1. ~/.claude/settings.json

```json
{
  "model": "opusplan",
  "permissions": { "defaultMode": "auto" }
}
```

- `opusplan`: 플랜 모드 = Opus, 실행 = Sonnet. 플랜 모드 밖에서는 항상 Sonnet(자잘한 작업의 기본 절약 경로).
- `auto`: 애매한 지점에서 매번 멈춰 확인받기보다, 합리적으로 판단해서 계속 진행하는 쪽으로 기울인다(단, 진짜 막히는 지점 — 방향이 불분명하거나 사용자만 결정할 수 있는 지점 — 에서는 여전히 멈춘다). `acceptEdits`보다 넓은 범위의 자율성.
- `effortLevel`은 **일부러 지정하지 않는다** — Sonnet/Opus 각각 모델 자체에 이미 적절한 기본 effort가 잡혀있어서, 하나의 값(예: medium)을 전역으로 강제하면 오히려 손해였다(실사용 확인). 특정 턴만 깊게 보고 싶으면 그 턴 프롬프트에 `ultrathink`를 넣는다.
- **Opus 접근이 없는 요금제(Pro 등)**: `opusplan`을 설정해도 Opus 미보유 요금제에서는 플랜 모드가 자연히 Sonnet으로 강등된다 — 별도 조치 불요, SKILL.md 티어 판정표의 "설계·원인분석" 행도 그대로 적용하면 된다.
- **API 종량제(Max 구독이 아닌 API 키 직접 과금) 사용자**: 서브에이전트·모델 선택의 경제성 계산이 달라진다. Max 구독은 정액이라 "메인 컨텍스트 보호"가 절약의 핵심이지만(SKILL.md 비용 원칙 #2), 종량제는 Haiku 서브에이전트로 내리는 것 자체가 토큰 단가 차이만큼 실비 절감이 된다 — 더 적극적으로 하위 티어를 선택해도 손해가 아니다.

## 2. CLAUDE.md 라우팅 앵커 (필수, 최대 2줄)

**전역 `~/.claude/CLAUDE.md`**에 추가한다(전역 설치 기준 — 프로젝트 CLAUDE.md에는 넣지 않는다). 덮어쓰지 말고 끝에 추가할 것(§0 참고). 앵커는 매 턴 상주 비용이므로 아래 2줄을 넘기지 않는다. 앵커는 SessionStart 훅(`~/.claude/hooks/router_state.py`)이 주입하는 "라우터: ON/OFF" 한 줄을 전제로 한다 — 위임(autoscale/sticky)이 꺼진 프로젝트에서는 스킬 자체를 로드하지 않아 SKILL.md 상주 비용이 사라진다:

```markdown
## 라우팅 (필수)
세션 시작 컨텍스트의 "라우터: ON"일 때만 개발 작업에 claude-multi-model-router 스킬 티어 판정 적용. "라우터: OFF"(또는 표시 없음)면 스킬을 호출하지 말고 메인 세션에서 바로 처리 — 단, 사용자가 오토스케일/모델 고정/OpenRouter를 켜 달라고 하면 그때 스킬(model-picker) 사용. 굵직한 요청은 플랜 모드로.
```

구버전 앵커("모든 개발 작업은 … 티어 판정을 먼저 적용")가 프로젝트 CLAUDE.md에 남아 있으면 훅의 OFF 판정과 충돌하므로 그 2줄은 제거한다(다른 내용은 건드리지 않음).

## 3. VS Code 확장 주의

- `/model`, `/effort` 슬래시 명령이 막혀 있음 → 반드시 settings.json으로 설정.
- 적용 후 확장의 모델 드롭다운을 건드리지 말 것(설정을 덮어씀).
- 세션 도중 CLAUDE.md·스킬 파일을 수정하면 프롬프트 캐시가 깨져 그 턴 비용이 커진다. 설정 변경은 세션 밖에서.

## 4. `cn` CLI 설치 (파일 편집 위임에 필수)

```bash
npm install -g @continuedev/cli
cn --version
```

- MCP의 openrouter 도구는 Read 전용이라 파일 편집 위임에 쓸 수 없음 — `cn`이 그 역할을 대신한다.
- 모델 전환은 Continue 확장의 `/model`이 아니라 이 스킬의 `cn_run.py --set-model` / `--model`로 한다(헤드리스에는 `/model`이 없음). references/cn.md 참고.
- 이 스킬은 **Claude Code 사용자 전용**으로 배포된다. Continue GUI만 쓰는 별도 그룹은 이 스킬의 대상이 아니다(그런 사용자는 스킬 없이 Continue 확장을 직접 씀).

## 5. config는 스킬 폴더, 키는 전역 환경변수 (기본)

`.continue/` 폴더는 쓰지 않는다. cn의 config 파일 자체 위치는 어디든 상관없고(항상 `--config <경로>`로 명시), 시크릿(`${{ secrets.X }}`)은 **프로세스 환경변수**로도 해석된다 — 실측(2026-11-17, cn 1.5.47): `.env`가 없는 FALIS 루트에서 사용자 환경변수 `OPENROUTER_API_KEY`만으로 free 호출 성공, 같은 호출에서 환경변수를 제거하면 `401 Missing Authentication header`. 그래서 **기본은 사용자 전역 환경변수 하나로 모든 프로젝트를 커버하고, 프로젝트 `.env`는 만들지 않는다**(등록 방법은 아래 "환경변수" 절). 루트 `.env`도 여전히 조회되므로(워크스페이스 루트 `.env`가 `.continue/.env`보다 먼저), 프로젝트마다 다른 키가 꼭 필요할 때만 아래 구조를 쓴다.

```
<프로젝트 루트>/
  .env                                   # OPENROUTER_API_KEY=... (실제 키, 루트 .gitignore로 커밋 금지)
  .gitignore                             # .env
  .claude/skills/claude-multi-model-router/
    .env.example                         # 루트 .env가 없을 때 이걸 복사해서 만든다(플레이스홀더 sk-xxxxxxxxxx)
    base.config.yaml                     # apiKey: ${{ secrets.OPENROUTER_API_KEY }} 만 사용, 평문 키 금지
    _oneoff.config.yaml                  # 유료 1회 위임 시 생성 (스킬 .gitignore로 커밋 금지)
```

- `cn`/`cn_run.py`는 프로젝트 루트(cwd)에서 실행한다 — 전역 환경변수 방식이면 키 해석은 cwd와 무관하지만, sticky/autoscale 상태 파일(`.claude/.cmr-state.json`)과 cn 에이전트의 작업 디렉터리가 cwd 기준이다.
- 키를 교체할 땐 루트 `.env` 한 줄만 갱신하면 됨. base.config.yaml·스킬 파일은 손댈 필요 없음.
- 키가 이미 평문으로 config에 들어가 있었다면, `.env`로 옮긴 뒤 그 자리를 `${{ secrets.OPENROUTER_API_KEY }}`로 바꾸고, 노출됐던 원래 키는 가능하면 [openrouter.ai/keys](https://openrouter.ai/keys)에서 로테이션 권장.
- `.env.example`은 스킬과 함께 커밋되는 템플릿(플레이스홀더 값만 있음, 실키 없음) — 루트 `.env`를 처음 만들 때만 참고하고, 그 뒤로는 루트 `.env`가 진짜 상태다.

### 대안 — 여러 프로젝트에서 같은 키를 쓸 때는 환경변수

스킬을 프로젝트별이 아니라 **전역**(`~/.claude/skills/`)에 설치해서 여러 프로젝트를 오가며 쓴다면, 매 프로젝트마다 `.env`를 따로 만드는 대신 OS 환경변수로 한 번만 등록하는 게 낫다. `route.py`의 `load_api_key()`는 **환경변수를 프로젝트 루트 `.env`보다 먼저** 확인하므로(우선순위 1순위), 환경변수를 등록해두면 그 뒤로는 `.env`가 없는 프로젝트에서도 바로 위임이 동작한다.

- **Windows(영구, 값이 로그에 안 남게)**:
  ```powershell
  $envLine = Get-Content ".env" | Where-Object { $_ -match "^OPENROUTER_API_KEY=" } | Select-Object -First 1
  $key = ($envLine -split "=", 2)[1].Trim()
  [System.Environment]::SetEnvironmentVariable("OPENROUTER_API_KEY", $key, "User")
  ```
  프로젝트 루트의 기존 `.env`에서 값을 읽어와 등록하는 방식 — 명령어 자체에 키 값이 노출되지 않는다. **레지스트리에 영구 저장되지만, 이미 열려있는 터미널/Claude Code 세션에는 즉시 반영되지 않는다** — 새 세션부터 적용된다.
- **macOS/Linux(영구)**: `~/.zshrc`(또는 `~/.bashrc`)에 `export OPENROUTER_API_KEY=sk-...` 한 줄 추가 후 새 셸 세션에서 적용.
- **키 로테이션**: 환경변수로 등록해뒀다면, 새 키 발급 후 **환경변수만** 다시 설정하면 된다(프로젝트별 `.env`를 일일이 찾아다닐 필요 없음). 반대로 프로젝트별 `.env`를 쓰고 있었다면 각 프로젝트의 `.env` 한 줄씩 갱신.
- **주의**: 환경변수가 설정돼 있으면 프로젝트별 `.env`보다 **항상 우선**한다 — 특정 프로젝트만 다른 키를 쓰고 싶어도 환경변수가 그걸 덮어쓰므로, 프로젝트마다 다른 키가 필요하면 환경변수 대신 프로젝트별 `.env` 방식을 유지할 것.

## 6. OpenRouter 위임 판단 기준 (canonical — README.md/cn.md는 이 표를 링크)

OpenRouter 위임은 기본 꺼짐이고, `route.py`(텍스트 생성)와 `cn_run.py`(파일 편집) 둘 다 같은 스위치(sticky/autoscale 상태 파일, route.py가 관리하고 cn_run.py가 그대로 가져다 씀)로 게이팅된다 — 한쪽만 켜지는 게 아니다. 아래 기준으로 먼저 분류한다.

| 작업 유형 | 처리 방식 |
|---|---|
| 설계/원인분석/최적화 방안 도출 (판단력 필요) | Claude가 직접 처리 — free 모델은 신뢰도가 낮아 위임 부적합 |
| 범위가 명확한 기계적 코드 수정 (헬퍼 추출, 타입 힌트 추가, 포맷팅 등) | OpenRouter 위임이 켜져 있으면(sticky 또는 autoscale) `cn_run.py`로 위임 → diff로 검증. 꺼져 있으면(기본값) Sonnet 서브에이전트가 직접 처리 |
| 단순 텍스트 생성/요약/설명 (파일 편집 아님) | OpenRouter 위임이 켜져 있으면 `route.py` 위임(cn보다 가벼움). 꺼져 있으면(기본값) Haiku 서브에이전트가 직접 처리 |

두 행 모두 "OpenRouter 켜짐"이면 sticky로 고정한 게 아닌 한 오토스케일로 모델을 고른다 — v5부터는 Plan Mode(설계·원인분석)가 아닌 이상 항상 `glm-flash` 하나로 위임된다(세분화 폐지, 상세: cn.md). `route.py`가 이 상태 판단의 원본이고 `cn_run.py`는 그 함수를 그대로 가져다 쓴다(중복 구현 없음).

## 7. 기타

- sticky/autoscale 상태는 프로젝트 루트 `.claude/.cmr-state.json`에 저장된다(스킬 폴더가 아니라 **프로젝트 루트** — degit 재설치로 유실되지 않도록). 루트 `.gitignore`에 `.claude/.cmr-state.json` 포함 확인(§0/§4와 같은 흐름으로 추가). 구버전(스킬 폴더 내부 `cn_active_model.txt`/`cn_autoscale.txt`)이 있으면 route.py가 첫 실행 시 이 파일로 1회 자동 마이그레이션하고 구파일은 지운다.
- `_oneoff.config.yaml` — 스킬 디렉터리의 `.gitignore`에 포함됨(유료 1회 임시 config, 커밋 금지).
- cn_models.json은 cn 위임용 로스터(free/paid) — `autoscale`/`roles` 블록도 여기 있음.
- 유료 모델을 역할별로 쉽게 고르고 싶으면 `model-picker` 스킬(별도 스킬 폴더)을 쓴다. cn_run.py의 `--autoscale on|off`/`--set-model`을 대화형으로 감싼 것.
