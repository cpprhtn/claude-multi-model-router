# PLAN 동기화 아키텍처 — 적용 가이드

> **이 문서의 사용법**
> 이 파일을 프로젝트 루트에 두고 코딩 에이전트에게 이렇게 요청하세요:
> `PLAN-SYNC-SETUP.md 읽고 이 프로젝트에 적용해줘`
>
> 에이전트는 **§1 사전 확인**부터 순서대로 수행하고, 각 단계 완료 후 사람에게 확인을 받습니다.
> §1에서 프로젝트 정보를 먼저 물어보지 않고 파일을 생성하면 안 됩니다.

---

## 0. 무엇을 하는 것인가

### 문제

AI 코딩 에이전트로 작업할 때, PRD/TRD 같은 의도 문서는 사람이 관리하므로 유지됩니다.
그런데 **진행 상태(`PLAN.md`)** 는 매 작업마다 갱신되어야 하는데 이게 안 됩니다.

- CLAUDE.md에 "작업 끝나면 PLAN.md 갱신해줘"라고 써도 확률적으로만 지켜집니다
- 특히 컨텍스트가 길어진 후반부 — 즉 가장 필요한 시점 — 에 가장 잘 무시됩니다
- 한 번 놓치면 이후 전부 틀어지고, 놓쳤는지 알 방법도 없습니다

### 해결 방향

**동기화를 잘 되게 만들려 하지 않습니다.** 대신 **동기화가 실패해도 다음 한 번이 전부 복구하는 구조**를 만듭니다.

### 설계 원칙 4개

| # | 원칙 | 의미 |
|---|---|---|
| ① | 상태는 문서가 아니라 git에 있다 | `PLAN.md`는 원장이 아니라 **파생물** |
| ② | 동기화는 증분이 아니라 재생성이다 | **멱등** — 몇 번을 놓쳐도 다음 한 번이 복구 |
| ③ | 완료 판정은 테스트가 한다 | 사람도 모델도 아님 |
| ④ | 모델 의존 부품은 전부 선택사항이다 | 환경이 바뀌면 위에서부터 잘려나갈 뿐, 붕괴하지 않음 |

### 계층 구조

```
┌─ 사람이 관리 ──────────────────────────────────┐
│  PRD.md / TRD.md         의도 (동결)            │
│  PLAN.md 사람 구역        태스크 분해 · 순서 · 변경 │
│  커밋 메시지 규약          T-ID + 트레일러         │
└────────────────────────────────────────────────┘
                     ↓
┌─ 원장 (source of truth) ───────────────────────┐
│  git commits             무엇이 됐는가           │
│  테스트 / 빌드            진짜로 됐는가           │
└────────────────────────────────────────────────┘
                     ↓  sync-plan.sh  (셸 — 모델 무관)
┌─ 파생물 ───────────────────────────────────────┐
│  PLAN.md 생성 구역        상태 · Deviations      │
└────────────────────────────────────────────────┘
```

### 자동화되는 것 / 사람에게 남는 것

| | 자동 | 사람 |
|---|:---:|:---:|
| 체크박스 상태 | ● | |
| 커밋 ↔ 태스크 연결 | ● | |
| 이탈(Deviation) 수집 | ● | |
| 미분류 커밋 감지 | ● | |
| 태스크 분해 · 순서 | | ● |
| 방향 전환 (Revisions) | | ● |
| 게이트 판단 | | ● |
| 커밋 메시지 규약 준수 | | ● (템플릿+훅으로 반자동) |

**결과적으로 `PLAN.md`는 독립된 관리 대상에서 벗어나 PRD/TRD 관리에 흡수됩니다.**
문서 3개를 관리하다가 2개를 관리하게 됩니다.

---

## 1. 사전 확인 — 에이전트는 여기서 반드시 멈추고 물어볼 것

파일을 생성하기 전에 아래를 확인하고, 모르는 항목은 **사람에게 질문**하세요.
추측해서 채우지 마세요.

### 1-1. 자동으로 조사할 것

```bash
# 프로젝트 스택 파악
ls package.json go.mod Cargo.toml pyproject.toml build.gradle pom.xml 2>/dev/null
# 기존 문서 확인
ls -d docs/ PLAN.md CLAUDE.md AGENTS.md .claude/ 2>/dev/null
# git 상태
git log --oneline -20
git config --get commit.template
ls .git/hooks/commit-msg 2>/dev/null
```

### 1-2. 사람에게 물어볼 것

| 항목 | 예시 | 기본값 |
|---|---|---|
| 테스트 커맨드 | `npm test`, `go test ./...`, `pytest -q` | 조사 결과에서 추론 후 **확인 요청** |
| 타입체크/빌드 커맨드 (선택) | `npm run typecheck`, `go build ./...` | 없으면 생략 |
| 태스크 ID 형식 | `T-01` / `TASK-01` / `#123` (이슈 연동) | `T-01` |
| 적용 시작점 | 태그·커밋 해시 (이 지점 이후 커밋만 스캔) | `HEAD` 기준 최근 커밋 |
| 훅 사용 여부 | Claude Code 사용 시에만 유효 | 사용 |
| 기존 PLAN.md 유무 | 있으면 사람 구역으로 이관 필요 | — |

> **적용 시작점이 중요합니다.** 기존 커밋에는 T-ID가 없습니다.
> 소급 적용하지 말고 "여기부터" 선을 긋고 이후 커밋만 규약을 따르게 하세요.

### 1-3. 적용 범위 경고

- **진행 중인 프로젝트 하나에만** 먼저 적용하세요. 여러 프로젝트에 동시 적용 금지.
- Claude Code가 아닌 환경(Cowork, 일반 채팅, 외부 API 게이트웨이)에서는 **훅이 동작하지 않을 수 있습니다.**
  그 경우 §5의 훅 부분만 건너뛰고 나머지는 그대로 유효합니다. (§7 참조)

---

## 2. 생성할 파일 목록

```
project/
├── PLAN.md                      # 신규 또는 기존 이관
├── scripts/sync-plan.sh         # 재생성기 (핵심)
├── .gitmessage                  # 커밋 템플릿
├── .githooks/commit-msg         # 규약 강제
├── .claude/settings.json        # 훅 (Claude Code 전용, 선택)
└── CLAUDE.md                    # 규약 섹션 추가 (기존 파일에 append)
```

---

## 3. 커밋 메시지 규약

**이 설계에서 유일하게 파싱되는 사람 입력입니다.** 여기가 흔들리면 전부 헛돕니다.

### 형식

```
<type>(<T-ID>): <제목>

<본문 — 자유롭게>

Task-Status: done
Deviation: 계획과 다르게 구현한 내용
Deviation-Impact: 영향받는 문서 · 미해결 사항
```

### 실제 예시

```
feat(T-02): 세션 토큰 발급 구현

JWT 대신 opaque token + 서버 세션 스토어로 구현.
리프레시 로테이션은 T-03에서 처리.

Task-Status: done
Deviation: Redis 대신 in-memory LRU 사용
Deviation-Impact: TRD 3.2 캐시 무효화 전략 재검토 필요
```

### 파싱되는 것 / 사람용

| 요소 | 파싱 | 비고 |
|---|:---:|---|
| `(T-02)` 스코프 | ● | **없으면 이 커밋은 존재하지 않는 것과 같음** |
| `Task-Status:` | ● | `done` / `wip` / `blocked`. 생략 시 `wip` |
| `Deviation:` | ● | git 트레일러로 파싱 |
| `Deviation-Impact:` | ● | 미해결 부채 목록 생성 |
| `<type>` (`feat`/`fix`/…) | ✕ | 사람용. Conventional Commits 관행 |
| 제목 · 본문 | ✕ | 사람용 |

### 설계 노트

- **트레일러 형식을 쓰는 이유:** git이 네이티브로 파싱하므로 정규식을 직접 짤 필요가 없고,
  본문에 자유롭게 쓴 내용과 섞이지 않습니다.
- **`Task-Status`가 필요한 이유:** 한 태스크가 커밋 여러 개에 걸치는 게 정상입니다.
  커밋 존재만으로 `[x]`를 치면 중간 커밋에서 완료로 오판합니다.
- **필드를 더 늘리지 마세요.** 필드가 늘수록 준수율이 떨어지고 → 파생물이 부정확해지고 →
  안 보게 되고 → 설계 전체가 무너집니다. 실질 부담은 **T-ID 하나**뿐이도록 유지하세요.
- **재생성기는 diff를 읽지 않습니다.** 셸 스크립트는 커밋 *메시지만* 봅니다.
  메시지에 안 담긴 정보는 `PLAN.md`에 절대 나타나지 않습니다. diff 검토는 사람의 리뷰 영역입니다.

---

## 4. 파일별 내용

### 4-1. `PLAN.md`

```markdown
# 실행 계획

<!-- ════════ 사람 구역: 자유롭게 편집 ════════ -->

## 마일스톤
- [ ] M1 <이름>          <!-- 현재 -->
- [ ] M2 <이름>
- [ ] M3 <이름>          <!-- 아직 태스크 분해 안 함 -->

## 태스크
<!-- 현재 + 다음 마일스톤까지만 분해할 것. 그 뒤는 마일스톤 제목만. -->
- T-01 <태스크 이름>
- T-02 <태스크 이름>
- T-03 <태스크 이름>

## Gate
<!-- 되돌리기 비싼 지점에만. 예: 스키마 확정, 외부 연동, 아키텍처 분기 -->
- M1 완료 시 사람 확인 — 진행 중단

## Revisions
<!-- 방향 전환 로그. 손으로 한 줄씩. -->
- 2026-01-01: 최초 작성

<!-- ════════ 생성 구역: 손대지 마세요 ════════ -->
<!-- BEGIN GENERATED -->
<!-- END GENERATED -->
```

> `<!-- BEGIN GENERATED -->` 와 `<!-- END GENERATED -->` 마커는 **반드시 있어야 합니다.**
> 스크립트가 이 사이만 덮어씁니다.

### 4-2. `scripts/sync-plan.sh`

```bash
#!/usr/bin/env bash
# PLAN.md 생성 구역 재생성기.
# 원장(git)에서 상태를 읽어 PLAN.md의 GENERATED 블록을 다시 만든다. 멱등.
set -euo pipefail

# ─── 설정 (§1에서 확인한 값으로 교체) ────────────────────────────
TASK_PATTERN='T-[0-9]+'          # 태스크 ID 형식
SINCE=''                          # 적용 시작점. 예: 'v0.1.0' 또는 커밋 해시. 빈 값이면 전체
TEST_CMD=''                       # 예: 'npm test'  (--verify 에서만 실행)
PLAN_FILE='PLAN.md'
# ────────────────────────────────────────────────────────────────

cd "$(git rev-parse --show-toplevel)"

MODE="${1:---check}"

# ─── 1. 사람 구역에서 태스크 목록 추출 ───────────────────────────
mapfile -t TASKS < <(
  awk '/^## 태스크/{f=1;next} /^## /{f=0} f && /^- /{print}' "$PLAN_FILE" \
  | sed -E 's/^- +//' | grep -E "^$TASK_PATTERN" || true
)

# ─── 2. git 로그 스캔 ────────────────────────────────────────────
RANGE=''
[ -n "$SINCE" ] && RANGE="$SINCE..HEAD"

declare -A STATUS_OF COMMIT_OF
DEVIATIONS=''
UNTAGGED=''

while IFS=$'\x1f' read -r sha subject status dev impact; do
  [ -z "$sha" ] && continue
  tid=$(printf '%s' "$subject" | grep -oE "\($TASK_PATTERN\)" | tr -d '()' || true)

  if [ -z "$tid" ]; then
    UNTAGGED+="- \`$sha\` $subject — T-ID 없음"$'\n'
    continue
  fi

  status="${status:-wip}"
  # done 은 덮어쓰지 않는다 (이후 wip 커밋이 와도 완료 유지)
  [ "${STATUS_OF[$tid]:-}" = "done" ] || STATUS_OF[$tid]="$status"
  COMMIT_OF[$tid]="$sha"

  if [ -n "$dev" ]; then
    DEVIATIONS+="- **[$tid]** $dev"$'\n'
    [ -n "$impact" ] && DEVIATIONS+="  - 영향: $impact _(미해결)_"$'\n'
  fi
done < <(
  git log --no-merges --reverse $RANGE \
    --format="%h%x1f%s%x1f%(trailers:key=Task-Status,valueonly,separator=%x2c)%x1f%(trailers:key=Deviation,valueonly,separator=%x2c)%x1f%(trailers:key=Deviation-Impact,valueonly,separator=%x2c)" \
    2>/dev/null || true
)

# ─── 3. 테스트 (--verify 에서만) ─────────────────────────────────
# --write 는 테스트를 돌리지 않으므로, 직전 --verify 결과를 보존한다.
# (보존하지 않으면 Stop 훅이 발화할 때마다 검증 결과가 지워진다)
TEST_LINE=$(grep -m1 '^> 테스트: ' "$PLAN_FILE" 2>/dev/null | sed 's/^> 테스트: //' || true)
TEST_LINE="${TEST_LINE:-_미검증 (--verify 로 실행)_}"

if [ "$MODE" = "--verify" ] && [ -n "$TEST_CMD" ]; then
  if eval "$TEST_CMD" >/dev/null 2>&1; then
    TEST_LINE="✅ 통과 — $(date '+%Y-%m-%d %H:%M')"
  else
    TEST_LINE="❌ **실패** — $(date '+%Y-%m-%d %H:%M') · 완료 표시를 신뢰하지 마세요"
  fi
fi

# ─── 4. 블록 생성 ────────────────────────────────────────────────
HEAD_SHA=$(git rev-parse --short HEAD)
BLOCK="<!-- BEGIN GENERATED -->
## 상태
> generated at \`$HEAD_SHA\` · $(date '+%Y-%m-%d %H:%M') · 손대지 마세요
> 테스트: $TEST_LINE
"

NEXT=''
for t in "${TASKS[@]}"; do
  tid=$(printf '%s' "$t" | grep -oE "^$TASK_PATTERN")
  name=$(printf '%s' "$t" | sed -E "s/^$TASK_PATTERN +//")
  st="${STATUS_OF[$tid]:-}"
  sha="${COMMIT_OF[$tid]:-}"
  case "$st" in
    done)    BLOCK+="- [x] $tid $name  \`$sha\`"$'\n' ;;
    blocked) BLOCK+="- [!] $tid $name  — **blocked** \`$sha\`"$'\n' ;;
    wip)     BLOCK+="- [→] $tid $name  \`$sha\`"$'\n'; [ -z "$NEXT" ] && NEXT="$tid $name" ;;
    *)       BLOCK+="- [ ] $tid $name"$'\n';           [ -z "$NEXT" ] && NEXT="$tid $name" ;;
  esac
done

BLOCK+=$'\n'"**다음 태스크: ${NEXT:-없음 — 마일스톤 완료 여부 확인 필요}**"$'\n'

if [ -n "$DEVIATIONS" ]; then
  BLOCK+=$'\n'"## Deviations"$'\n'"$DEVIATIONS"
fi
if [ -n "$UNTAGGED" ]; then
  BLOCK+=$'\n'"## ⚠ 미분류 커밋"$'\n'"> PLAN에 반영되지 않은 작업입니다. 방치하면 표류가 시작됩니다."$'\n\n'"$UNTAGGED"
fi
BLOCK+="<!-- END GENERATED -->"

# ─── 5. 출력 ─────────────────────────────────────────────────────
case "$MODE" in
  --check)
    printf '%s\n' "$BLOCK" | sed '/^<!--/d'
    ;;
  --write|--verify)
    tmp=$(mktemp)
    awk -v block="$BLOCK" '
      /<!-- BEGIN GENERATED -->/ { print block; skip=1; next }
      /<!-- END GENERATED -->/   { skip=0; next }
      !skip { print }
    ' "$PLAN_FILE" > "$tmp"
    mv "$tmp" "$PLAN_FILE"
    ;;
  *)
    echo "usage: sync-plan.sh [--check|--write|--verify]" >&2; exit 1 ;;
esac
```

**모드 3가지 — 이 분리가 중요합니다:**

| 모드 | 동작 | 테스트 실행 | 용도 |
|---|---|:---:|---|
| `--check` | stdout 출력만 | ✕ | 세션 시작 시 컨텍스트 주입 |
| `--write` | PLAN.md 갱신 | ✕ | 턴 종료·압축 직전 (**빨라야 함**) |
| `--verify` | PLAN.md 갱신 | ● | 마일스톤 종료·수동 확인 |

> `--write`에서 테스트를 돌리면 매 턴마다 전체 테스트 스위트가 실행되어 사용 불가능해집니다.
> 반드시 분리하세요.

### 4-3. `.gitmessage`

```
# <type>(<T-ID>): <제목>
#
# 본문 — 무엇을 왜 했는지
#
# ─── 아래는 파싱됩니다. 필요한 줄만 남기세요 ───
# Task-Status: wip        (done | wip | blocked)
# Deviation:
# Deviation-Impact:
```

적용:

```bash
git config commit.template .gitmessage
```

### 4-4. `.githooks/commit-msg`

```bash
#!/usr/bin/env bash
# T-ID 없는 커밋을 거부한다. 사람이 커밋하든 에이전트가 커밋하든 동일하게 적용.
set -euo pipefail

MSG_FILE="$1"
FIRST_LINE=$(grep -v '^#' "$MSG_FILE" | grep -v '^$' | head -1)

# merge / revert / fixup 은 통과
case "$FIRST_LINE" in
  Merge*|Revert*|fixup!*|squash!*) exit 0 ;;
esac

if ! printf '%s' "$FIRST_LINE" | grep -qE '^[a-z]+(\([A-Z]+-[0-9]+\)): '; then
  cat >&2 <<'EOF'
✗ 커밋 메시지 규약 위반

  형식: <type>(<T-ID>): <제목>
  예시: feat(T-02): 세션 토큰 발급 구현

  태스크와 무관한 커밋이라면 --no-verify 로 우회할 수 있지만,
  PLAN.md 의 "미분류 커밋" 섹션에 남습니다.
EOF
  exit 1
fi
```

적용:

```bash
chmod +x .githooks/commit-msg
git config core.hooksPath .githooks
```

> **이것이 가장 중요한 장치입니다.** 모델 의존이 0이고, 어떤 에이전트·어떤 API를 쓰든
> 동일하게 작동합니다. CLAUDE.md는 알려주고, 이 훅이 **보장**합니다.

### 4-5. `.claude/settings.json` (Claude Code 전용, 선택)

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "",
        "hooks": [
          { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/sync-plan.sh --check" }
        ]
      }
    ],
    "PreCompact": [
      {
        "matcher": "",
        "hooks": [
          { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/sync-plan.sh --write" }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/scripts/sync-plan.sh --write" }
        ]
      }
    ]
  }
}
```

**설계 노트**

- `SessionStart` 훅은 exit 0 시 stdout이 Claude의 컨텍스트에 평문으로 주입됩니다.
  그래서 모델 호출 없이 `--check` 출력만으로 상태 주입이 됩니다.
  matcher 없이 등록하면 `startup`·`resume`·`compact` 등 모든 시작 경로에서 발화합니다.
- `Stop`은 **작업 완료 시가 아니라 Claude가 응답을 마칠 때마다** 발화합니다.
  잡담 턴에서도 돕니다. 하지만 `--write`가 가볍고 멱등이므로 과발화가 오히려 장점입니다
  — 자주 재생성될수록 표류할 틈이 없습니다.
- `Stop`은 **사용자 인터럽트(Ctrl+C)에는 발화하지 않고**, API 에러 시에는 `StopFailure`가 대신 발화합니다.
  그래서 `SessionStart --check`가 안전망 역할을 합니다.
- 훅 스크립트는 **반드시 exit 0** 하도록 두세요. exit 2는 동작을 차단합니다.
  (참고: exit 1은 아무것도 차단하지 않고 조용히 넘어갑니다 — 가장 흔한 함정)
- `type: "prompt"` / `type: "agent"` 훅은 **쓰지 않습니다.** 모델 의존이 생기고,
  외부 API 게이트웨이 환경에서 조용히 실패할 수 있습니다.

### 4-6. `CLAUDE.md` 추가 섹션

기존 CLAUDE.md 끝에 append (없으면 생성):

```markdown
## 작업 규약

### 진행 방식
- 한 번에 태스크 하나만 처리한다.
- 테스트가 통과하면 커밋한다. 통과 전에는 커밋하지 않는다.
- 태스크를 끝냈으면 커밋 트레일러에 `Task-Status: done` 을 넣는다.

### 커밋 메시지
형식: `<type>(<T-ID>): <제목>`

트레일러 (필요할 때만):
- `Task-Status: done | wip | blocked`
- `Deviation:` — 계획과 다르게 구현했을 때 **반드시** 기록
- `Deviation-Impact:` — 영향받는 문서·미해결 사항

### PLAN.md
- `<!-- BEGIN GENERATED -->` ~ `<!-- END GENERATED -->` 사이는 **절대 손대지 않는다.**
  `scripts/sync-plan.sh` 가 git 에서 재생성한다.
- 사람 구역(마일스톤 / 태스크 / Gate / Revisions)은 사람이 관리한다.
  에이전트가 임의로 태스크를 추가·삭제하지 않는다. 제안만 하고 승인을 받는다.
- 상태가 실제와 다르다고 판단되면 PLAN.md 를 고치지 말고 `sync-plan.sh --verify` 를 실행한다.

### Gate
PLAN.md 의 `## Gate` 에 도달하면 **작업을 멈추고 사람의 확인을 받는다.**
```

---

## 5. 세션 시작 프롬프트

```
PLAN.md 와 git log 를 대조해서 실제 상태를 먼저 확인하고,
불일치가 있으면 sync-plan.sh --verify 를 돌린 뒤 다음 태스크 하나만 진행해줘.
테스트 통과하면 커밋. 계획과 다르게 구현했으면 Deviation: 트레일러 추가.
```

> **"PLAN.md 보고 이어서 진행해줘"라고만 하면 안 됩니다.**
> 그러면 모델이 PLAN.md를 *사실로 믿습니다.* 체크박스가 틀렸어도, 이탈이 반영 안 됐어도
> 그대로 믿고 다음 단계로 갑니다. "신뢰"가 아니라 "검증"으로 시작하게 해야 합니다.

---

## 6. 검증 — 이걸 통과하면 손을 놓아도 됩니다

```bash
# 1. 생성 구역을 통째로 지운다
#    PLAN.md 에서 BEGIN/END GENERATED 사이를 비운다 (마커는 남긴다)

# 2. 재생성
./scripts/sync-plan.sh --verify

# 3. 원래대로 복원되었는지 확인
git diff PLAN.md
```

**차이가 없으면 성공입니다.**

차이가 난다면 그 차이가 곧 **"git에 안 담긴 상태"** 이고, 세션이 끊겼을 때 잃어버릴 정보입니다.
그 정보를 커밋 메시지에 담을 방법을 찾거나, 담을 수 없다면 사람 구역으로 옮기세요.

이 테스트를 통과하는 순간부터 `PLAN.md` **상태 관리는 손에서 놓으셔도 됩니다.**

---

## 7. 환경별 동작 범위

| 계층 | 수단 | Claude Code | Cowork / 일반 채팅 | 외부 API 게이트웨이 |
|---|---|:---:|:---:|:---:|
| 진행상태 원장 | git 커밋 (T-ID) | ● | ● | ● |
| 완료 판정 | 테스트 / 빌드 | ● | ● | ● |
| PLAN 재생성 | `sync-plan.sh` | ● | ● (수동 실행) | ● |
| 규약 강제 | `commit-msg` 훅 | ● | ● | ● |
| 자동 트리거 | `.claude/settings.json` | ● | ✕ | ⚠ 확인 필요 |
| 서술 요약 | agent 훅 (Haiku) | ⚠ | ✕ | ⚠ 확인 필요 |

**위 4개(원장·판정·재생성·규약강제)만 있으면 완결됩니다.**
훅은 편의이고, agent 훅은 사치입니다. 환경이 바뀌면 아래에서부터 잘려나갈 뿐 붕괴하지 않습니다.

훅이 없는 환경에서는 세션 종료 전에 수동으로 한 번 돌리면 됩니다:

```bash
./scripts/sync-plan.sh --verify
```

> **외부 API 게이트웨이(OpenRouter 등) 사용 시 확인할 것**
> 훅이 실제로 발화하는지 반드시 로그로 확인하세요. 훅 에러는 대체로 **조용히** 넘어갑니다
> — 동기화가 안 되고 있는데 모르는 상태가 가장 나쁩니다.
> `claude --debug-file /tmp/claude.log` 로 찍어보고 `tail -f /tmp/claude.log` 로 확인.

---

## 8. 운영 가이드

### 일상 루틴

| 시점 | 할 일 |
|---|---|
| 태스크 시작 | 세션 프롬프트(§5) 그대로 입력 |
| 태스크 종료 | 커밋 (템플릿이 트레일러 안내) — 나머지는 자동 |
| 마일스톤 종료 | `--verify` 실행 + `Deviations` 미해결 항목 검토 |
| 방향 전환 시 | `## Revisions` 에 한 줄 + `## 태스크` 수정 |

### 이탈(Deviation) vs 변경(Revision)

| | 이탈 | 변경 |
|---|---|---|
| 누가 | 에이전트가 구현 중 우회 | 사람이 방향 전환 |
| 기록처 | 커밋 트레일러 | `## Revisions` (손으로) |
| 재생성 | 자동 수집 | 재생성 대상 아님 |

방향을 바꾼 **이유**는 커밋에도 파일에도 안 남습니다. `## Revisions` 한 줄이 유일한 수단이고,
나중에 "이거 왜 빠졌지?"를 세션을 넘어 답할 수 있게 해줍니다.

### 태스크 분해 범위

**현재 + 다음 마일스톤까지만** 태스크로 쪼개세요. 그 뒤는 마일스톤 제목만 둡니다.

프로젝트 전체를 미리 분해하면 방향 전환 때마다 대량 폐기가 발생하고, 그 폐기 작업 자체가
동기화 부담이 됩니다. 3번째 마일스톤의 분해는 어차피 그때 가면 틀려 있습니다.

---

## 9. 안티패턴

1. **완료 판정을 커밋 존재만으로 두기**
   → 커밋됐지만 테스트가 깨진 상태를 완료로 표시하면 설계 전체가 무의미해집니다.
   `Task-Status: done` 은 **테스트 통과 후에만** 씁니다.

2. **생성 구역을 손으로 고치기**
   → 스펙과 실제 코드가 불일치해 나중에 혼란스러워집니다.
   고칠 게 있으면 커밋이나 PRD/TRD 를 고치고 재생성하세요.

3. **`--write` 에서 테스트 돌리기**
   → 매 턴마다 전체 스위트가 돌아 사용 불가능해집니다. `--verify` 와 반드시 분리.

4. **커밋 규약 필드 늘리기**
   → 준수율 하락 → 파생물 부정확 → 안 봄 → 설계 붕괴.
   파싱 필드는 T-ID + Task-Status + Deviation 이 상한입니다.

5. **미분류 커밋을 조용히 무시하기**
   → 반드시 `## ⚠ 미분류 커밋` 으로 가시화하세요. 표류가 시작되는 지점입니다.

6. **agent 훅부터 만들기**
   → 없어도 돌아가는 상태(§7의 필수 4계층)를 먼저 완성하세요.

7. **여러 프로젝트에 동시 적용**
   → 하나에서 다듬은 뒤 이식하세요. 테스트 커맨드·ID 형식이 프로젝트마다 다릅니다.

8. **Gate 를 없애기**
   → 되돌리기 비싼 지점(스키마 확정·외부 연동·아키텍처 분기)에는 반드시 남기세요.
   에이전트에 작업을 맡기되 관여하지 않으면 결국 작동하지 않습니다.

---

## 10. 에이전트 적용 체크리스트

```
[ ] §1 사전 확인 — 사람에게 질문하고 답을 받았다
[ ] PLAN.md 생성 (또는 기존 내용을 사람 구역으로 이관)
[ ] scripts/sync-plan.sh 생성 + 설정값 4개 교체 + chmod +x
[ ] .gitmessage 생성 + git config commit.template
[ ] .githooks/commit-msg 생성 + chmod +x + git config core.hooksPath
[ ] .claude/settings.json 생성 (Claude Code 환경일 때만)
[ ] CLAUDE.md 에 §4-6 섹션 append
[ ] sync-plan.sh --check 수동 실행하여 출력 확인
[ ] §6 검증 절차 수행 — 생성 구역 삭제 후 재생성하여 복원 확인
[ ] 사람에게 결과 보고 + 세션 프롬프트(§5) 안내
```
