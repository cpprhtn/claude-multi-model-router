OpenRouter 비용 최소화만 해서는 안 되고, Claude 구독제 사용량 + OpenRouter 비용 + 전체 토큰을 동시에 줄여야 합니다.
즉 CMR에는 사실상 3개의 비용 축이 있습니다.

축	의미	목표
Claude 사용량	개인 Claude Max 세션/주간 한도	↓
OpenRouter 비용	회사 공용 API 비용	↓
전체 실행 토큰	시스템 자체 효율	↓

지금 실측 결과가 좋은 이유도 이 세 개 중 하나만 좋아진 게 아니라 Claude 쪽이 크게 줄고, OpenRouter 비용은 작고, 전체 토큰도 67.6% 감소했기 때문입니다.

그래서 제가 아까 말한 "캐시를 강화하자"도 조금 수정해야 합니다.

CMR의 우선순위는 이게 맞습니다

1. Claude가 불필요한 일을 하지 않게 한다
2. 전체 raw token을 줄인다
3. OpenRouter cache hit를 높인다
4. 그래도 필요한 경우 싼 모델을 선택한다

즉 캐시는 3순위입니다.

왜냐하면 API cache를 아무리 잘 만들어도 Claude가 앞에서 5만 토큰씩 쓰고 있으면 CMR의 목적에 맞지 않으니까요.

특히 Claude 쪽에서 조심해야 할 패턴

가장 안 좋은 구조가 이런 겁니다.

사용자
 ↓
Claude가 프로젝트 파일을 잔뜩 읽음
 ↓
"이건 OpenRouter에 시켜야겠다"
 ↓
OpenRouter가 파일을 또 읽음
 ↓
결과 전체를 Claude에게 반환
 ↓
Claude가 결과를 다시 분석

이러면 사실상:

Claude 비용 + API 비용 + 중복 context

를 전부 지불합니다.

CMR은 반대로 이렇게 되어야 합니다.

사용자
 ↓
Claude는 작업 성격만 판단
 ↓
"light → cn"
 ↓
cn이 필요한 파일만 직접 읽음
 ↓
수정 + 테스트
 ↓
Claude에는
  성공/실패
  변경 파일
  짧은 diff summary
만 반환

이게 핵심입니다.

그래서 다음 보강 포인트 1순위는 사실 Return Context 최소화

이게 꽤 중요합니다.

OpenRouter worker가 작업하고 나서 이런 걸 Claude에 보내면 안 됩니다.

전체 코드
전체 로그
전체 diff
전체 reasoning
전체 테스트 출력

그 순간 Claude Max 토큰으로 다시 먹습니다.

예를 들어 worker가 30K token을 사용해서 작업했더라도 Claude에 돌아오는 결과는:

status: success

changed:
- src/foo.cpp
- src/foo.h

summary:
- Foo::Init() null handling 추가
- 중복 검사 제거

validation:
- build: pass
- test: 14/14 pass

diff_stat:
+18 -7

이 정도면 충분합니다.

필요할 때만 Claude가 diff를 직접 읽게 합니다.

즉 CMR의 원칙 하나를 추가한다면 저는:

Worker의 Context를 Parent Claude로 역류시키지 않는다.

를 강하게 넣겠습니다.

이것만으로도 Claude 사용량을 상당히 방어할 수 있습니다.

두 번째는 Claude 재검증 금지

이것도 중요합니다.

현재 작업이:

cn 수정
→ Claude에게 "잘됐는지 확인해줘"
→ Claude가 파일 다시 읽음
→ build
→ 분석

이렇게 되면 위임의 의미가 상당히 줄어듭니다.

대신 worker가:

수정
 ↓
build
 ↓
test
 ↓
lint
 ↓
diff sanity check

까지 하고,

Claude에는:

PASS

만 올리는 게 좋습니다.

Claude가 다시 봐야 하는 조건만 명확하게 두는 겁니다.

예:

if build_failed:
    escalate_to_claude

if tests_failed:
    escalate_to_claude

if changed_files > expected_scope:
    escalate_to_claude

if worker_confidence < threshold:
    escalate_to_claude

if user_requested_review:
    escalate_to_claude

else:
    accept_worker_result

이게 훨씬 CMR답습니다.

세 번째는 Claude의 "routing 사고 비용"도 줄여야 합니다

이 부분도 생각해볼 필요가 있습니다.

매번 Claude가:

이 작업은 trivial인가 light인가 mid인가 reason인가...

를 장황하게 판단하면 그것도 Claude 사용량입니다.

지금은 큰 문제가 아닐 수 있지만 CMR이 많이 사용되면 누적됩니다.

그래서 가능한 것은 코드에서 미리 판단하는 게 좋습니다.

예를 들어:

"요약해줘"
"이름 바꿔줘"
"role 추가"
"포맷팅"
"주석 추가"

같은 패턴은 Claude가 reasoning할 필요도 없이 deterministic routing이 가능합니다.

trivial/light rule
        ↓
바로 OpenRouter

판단 불가능
        ↓
Claude에게 맡김

즉:

Rule Router → AI Router

순서입니다.

LLM에게 물어보기 전에 코드로 결정할 수 있으면 코드로 결정하는 겁니다.

더 강하게 가려면 Claude bypass fast path도 가능합니다

CMR의 최종형을 생각해보면 이런 구조도 가능합니다.

                 ┌→ local script
사용자 요청 → Router ─→ OpenRouter cheap worker
                 │
                 └→ Claude Code
                       ↓
                    고난도

현재는 기본적으로:

사용자 → Claude → CMR → worker

죠.

그러면 아무리 trivial이어도 Claude가 한 번은 요청을 봅니다.

Fast Path를 만들면:

/cm "파일명 전체 snake_case로 바꿔"

같은 명령은 Claude Code를 거치지 않고 바로 worker로 갑니다.

그러면:

Claude Max 사용량 = 0

입니다.

다만 모든 작업에 이걸 적용할 필요는 없습니다.

CMR 사용성을 생각하면:

평소: Claude가 orchestrator
명확한 반복/기계 작업: Claude bypass
설계/대화 context 필요: Claude

정도가 가장 좋아 보입니다.

그리고 여기서 Prompt Cache가 들어갑니다

이제 cache의 위치가 명확해집니다.

① Claude에게 보내지 않을 것은 보내지 않는다.
              ↓
② Worker에게 필요한 Context만 보낸다.
              ↓
③ 같은 Worker 작업이면 Prompt Cache 활용
              ↓
④ 결과는 압축해서 Claude에 반환

이 순서입니다.

특히 ③ 때문에 ①이나 ②를 희생하면 안 됩니다.

예를 들어 cache hit를 95% 만들겠다고 100K context를 계속 유지하는 것보다는,

20K context에 cache hit 50%가 CMR 철학에는 더 맞을 가능성이 높습니다.

그러면 CMR의 KPI도 지금보다 명확하게 잡을 수 있습니다

저라면 앞으로 벤치마크에 이 5개를 항상 기록하겠습니다.

KPI	이유
Claude Max tokens/task	개인 구독 사용량
OpenRouter $/task	회사 비용
Raw total tokens/task	시스템 전체 효율
Cached tokens ratio	API 추가 최적화
Parent-return tokens	위임 결과가 Claude context를 얼마나 오염시키는지

마지막 Parent-return tokens를 추가하는 걸 특히 추천합니다.

이게 CMR에서는 꽤 중요한 고유 지표가 될 수 있습니다.

예를 들어:

Worker execution : 35,000 tokens
Return to Claude : 420 tokens

Context return ratio = 1.2%

이런 결과가 나오면 아주 좋습니다.

결국 CMR의 목표는 이렇게 정의하는 게 가장 좋습니다

단순히:

API 비용을 줄이는 Router

가 아닙니다.

오히려:

필요 이상의 고가·대형 AI Context가 생성되는 것을 막는 Router

입니다.

그러면 자연스럽게:

Claude Max usage ↓
OpenRouter cost ↓
Total token ↓
Latency ↓

를 동시에 노릴 수 있습니다.

그리고 이 관점이라면 Hermes와도 상당히 차별화됩니다.

Hermes는 Agent 하나를 얼마나 효율적으로 오래 일하게 만들 것인가가 핵심이고,

CMR은 그 일을 애초에 어느 실행기에 보내야 가장 적은 AI 자원을 쓰는가가 핵심입니다.

그래서 지금 보강한다면 저는 ① Parent Context 역류 방지 → ② 불필요한 Claude 재검증 제거 → ③ Prompt Cache/Sticky 강화 → ④ 선택적 Claude-bypass Fast Path 순서로 손보겠습니다.

특히 ①과 ②가 Claude 구독제 사용량까지 같이 줄이는 데 가장 직접적인 효과가 있을 겁니다.