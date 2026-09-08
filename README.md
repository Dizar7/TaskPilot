<div align="center">

# TaskPilot

### 사내 업무 요청·승인과 문서 기반 AI 지원을 한 화면에서 처리하는 웹 애플리케이션

React · TypeScript · FastAPI · PostgreSQL · pgvector · Gemini

</div>

## 프로젝트 미리보기

### 로그인 후 메인 화면

업무 요청 작성, 최근 요청의 처리 상태, AI 어시스턴트를 한 화면에서 확인할 수 있습니다.

<img src="assets/screenshots/main-screen.png" alt="TaskPilot 로그인 후 메인 화면: 업무 요청 작성, 최근 요청 상태와 AI 어시스턴트" width="100%" />

### AI 요청서 생성 후 제출한 화면

모니터 구매 내용을 입력해 AI로 요청서 초안을 만든 화면입니다. 사용자가 초안을 확인하고 제출한 뒤라 요청 상태는 **승인 대기**로 표시됩니다.

<img src="assets/screenshots/ai-request-screen.png" alt="모니터 구매 요청을 AI로 작성하고 사용자가 제출한 뒤 승인 대기 상태로 표시된 화면" width="100%" />

## 프로젝트 소개

**TaskPilot**은 업무 요청 작성과 승인, 사내 문서 검색, AI 요청서 초안 생성을 연결한 개인 프로젝트입니다. 사용자는 요청의 처리 상태를 확인하고, 등록된 문서를 근거로 질문하거나 자연어로 업무 요청서 초안을 만들 수 있습니다.

AI가 만든 초안은 사용자가 검토한 뒤 직접 제출하고, 승인 담당자가 승인하거나 반려합니다. 이 과정에서 **누가 요청을 조회하고 변경할 수 있는지, 동시에 처리해도 상태와 이력이 일치하는지**를 고려해 구현했습니다.

- **개발 형태:** 1인 개인 프로젝트
- **구현 범위:** React 화면, FastAPI API, DB 모델·마이그레이션, Gemini 연동, Docker 실행 환경, 자동 테스트
- **현재 상태:** 로컬 실행 및 기능 검증 완료. 외부 서비스 배포는 진행하지 않았습니다.

## 개발 목적

업무 요청을 메시지로 전달하면 승인 결과를 따로 확인해야 하고, 관련 규정이 궁금할 때는 문서를 다시 찾아야 하는 상황을 가정했습니다. 요청 작성부터 승인 결과 확인, 규정 검색까지 한 화면에서 이어서 처리할 수 있도록 만들고자 했습니다.

요청에는 상태와 이력을 남기고, 문서 검색 답변에는 출처를 함께 표시했습니다. 요청서를 작성하는 부담은 AI 초안으로 줄이되, 내용을 확인하고 제출하는 결정은 사용자에게 남겨두었습니다.

## 핵심 기능

| 기능 | 구현 내용 |
| --- | --- |
| 인증 | 이메일·비밀번호 회원가입 및 로그인, bcrypt 해시, JWT 인증 |
| 업무 요청 | 구매·휴가·장비·일반 요청 작성, 초안 수정, 제출, 취소 |
| 승인·반려 | 승인 대기 요청 조회, 승인 또는 사유를 포함한 반려, 승인 이력 저장 |
| 문서 관리 | UTF-8 TXT·MD 업로드, 문서 분할, 임베딩 생성, 검색 준비 상태 조회 |
| 문서 기반 AI 답변 | 질문 임베딩과 pgvector 검색으로 근거를 찾고 답변·출처 미리보기 제공 |
| AI 요청서 초안 | 자연어를 요청 종류·제목·본문·금액으로 변환하고 검증 후 `DRAFT` 저장 |
| 감사 로그 | 요청·승인·문서·AI 관련 주요 작업 기록, 관리자 조회 |

### 사용자 역할과 권한

| 작업 | EMPLOYEE · 일반 사용자 | APPROVER · 승인 담당자 | ADMIN · 관리자 |
| --- | :---: | :---: | :---: |
| 업무 요청 작성 | 가능 | 가능 | 가능 |
| 업무 요청 조회 | 본인 요청 | 전체 요청 | 전체 요청 |
| 초안 수정·제출·취소 | 본인 요청만 | 본인 요청만 | 본인 요청만 |
| 승인 대기 조회·승인·반려 | — | 가능 | 가능 |
| 문서·문서 조각 조회, AI 질문·초안 생성 | 가능 | 가능 | 가능 |
| 문서 등록·삭제·분할·임베딩 생성 | — | — | 가능 |
| 감사 로그 조회 | — | — | 가능 |

공개 회원가입은 `EMPLOYEE`로만 생성됩니다. 관리자 계정은 CLI로 별도 생성하며, 현재 승인 담당자 지정용 관리 화면은 없습니다. 수정·제출은 `DRAFT`, 취소는 `DRAFT` 또는 `PENDING` 상태에서만 가능합니다.

## 기술 스택과 사용 목적

| 영역 | 기술 | 사용 목적 |
| --- | --- | --- |
| 화면 | React 18, TypeScript, Vite, Tailwind CSS | 업무 화면과 공통 UI 구성, 타입 검사, 개발·빌드 |
| 서버 상태 | TanStack React Query | API 조회 상태 관리, 변경 후 목록·상세 캐시 갱신 |
| API | Python 3.12+, FastAPI, Pydantic | 비동기 API, 요청·응답 스키마 및 AI 출력 검증 |
| DB 접근 | SQLAlchemy Async, asyncpg, Alembic | 비동기 DB 접근, 트랜잭션, 스키마 변경 관리 |
| 데이터 | PostgreSQL 16, pgvector | 업무 데이터와 문서 벡터 저장, 코사인 거리 검색 |
| AI | Google Gemini API, HTTPX | 텍스트 생성, 단일·배치 임베딩, 외부 API 오류 처리 |
| 실행 환경 | Docker Compose, Redis 7 | API·Web·DB·Redis 로컬 실행 환경 구성 |
| 검증 | pytest, Ruff, ESLint, Node.js test runner | 백엔드 테스트·정적 검사, 프론트 렌더링 테스트 |

문서와 검색용 벡터를 한 DB에서 관리하기 위해 PostgreSQL에 pgvector를 사용했습니다. 덕분에 검색된 조각을 원래 문서의 제목·내용과 함께 조회할 수 있습니다. Gemini 호출 코드는 HTTPX 기반 provider로 분리해, 자동 테스트에서는 실제 API 호출을 테스트용 응답으로 대체할 수 있도록 했습니다.

Redis는 API 시작·종료 시 연결을 관리하고 health check로 연결 상태를 확인하는 데 사용합니다. 캐시나 문서 처리 작업 큐에는 아직 사용하지 않습니다.

## 시스템 구조

```mermaid
flowchart LR
    User[사용자] --> Web[React · React Query]
    Web -->|HTTP / JWT| API[FastAPI]
    API --> Auth[인증 · DB 역할 확인]
    API --> Service[기능별 서비스]
    Service --> Repo[Repository]
    Repo --> DB[(PostgreSQL · pgvector)]
    Service --> Provider[Gemini Provider]
    Provider --> Gemini[Gemini API]
    API -. 연결 상태 점검 .-> Redis[(Redis)]
```

백엔드는 기능별 모듈 안에서 **Router → Service → Repository**로 역할을 나눴습니다. 라우터에서 요청을 받고 인증·권한을 확인한 뒤, 서비스에서 수정이나 승인 등이 가능한지 판단합니다. DB 조회와 저장은 Repository가 담당합니다. 프론트도 화면과 API 호출 코드, 여러 화면에서 쓰는 공통 컴포넌트를 구분했습니다.

### 업무 요청 흐름

```mermaid
flowchart LR
    Manual[직접 작성] --> Draft[DRAFT · 초안]
    AI[자연어 입력] --> Validate[Gemini 생성 · Pydantic 검증]
    Validate --> Draft
    Draft -->|작성자 수정| Draft
    Draft -->|작성자 제출| Pending[PENDING · 승인 대기]
    Pending -->|승인 담당자 / 관리자| Approved[APPROVED · 승인]
    Pending -->|사유 입력 후 반려| Rejected[REJECTED · 반려]
    Draft -->|작성자 취소| Cancelled[CANCELLED · 취소]
    Pending -->|작성자 취소| Cancelled
```

승인·반려 시 요청 행을 잠그고 현재 상태를 확인합니다. 요청 상태 변경, 승인 이력, 감사 로그를 한 트랜잭션으로 저장하며, 중간 작업이 실패하면 전체를 롤백합니다.

### RAG 데이터 흐름

```mermaid
flowchart TD
    Upload[관리자 · TXT / MD 등록] --> Chunk[문서 분할 실행]
    Chunk --> Embed[Gemini Batch Embedding 
    실행]
    Embed --> Store[(문서 조각 · 벡터 저장)]
    Question[사용자 질문] --> QEmbed[Gemini 질문 임베딩]
    QEmbed --> Search[pgvector 코사인 거리 검색]
    Store --> Search
    Search --> Found{관련 문서 조각 존재?}
    Found -->|있음| Generate[검색 근거와 질문으로 Gemini 답변 생성]
    Found -->|없음| Guide[근거를 찾지 못했다는 안내]
    Generate --> Result[답변 · 문서 출처 · 내용 미리보기]
    Result --> History[질문 이력 · 감사 로그 저장]
    Guide --> History
```

- 문서 등록, 분할, 임베딩 생성은 관리자가 각각 실행하는 단계입니다.
- 문서는 최대 2 MiB의 UTF-8 TXT·MD만 허용합니다.
- 문단 경계를 고려해 기본 900자 단위로 분할하고 120자 문맥 중첩을 적용합니다. 토큰 수 기준은 아닙니다.
- 기본 검색 조건은 코사인 거리 `0.35` 이하, 최대 `5`개 조각입니다. 환경변수로 조정할 수 있습니다.
- 근거가 없으면 답변 생성 호출을 생략하고 안내를 반환합니다. 질문 임베딩 호출은 수행합니다.
- 문서 임베딩 상태는 `PENDING`, `COMPLETED`, `FAILED`로 관리합니다.

## 주요 기술적 고민

### 1. 같은 요청을 동시에 승인하거나 취소하면 어떻게 될까?

여러 승인 담당자가 같은 요청을 처리하거나 작성자의 취소와 승인이 겹칠 수 있습니다. 상태를 변경할 때 `SELECT ... FOR UPDATE`로 요청 행을 잠그고, 잠금을 얻은 뒤 상태를 검사하도록 구성했습니다.

승인·반려에서는 요청 상태와 승인 이력, 감사 로그를 함께 커밋합니다. 동시에 두 번 승인해도 결과가 하나만 남는지, 승인과 취소가 서로 덮어쓰지 않는지, 이력 저장에 실패하면 상태 변경도 되돌아가는지를 자동 테스트로 확인했습니다.

현재 이 처리는 승인·반려에 적용되어 있습니다. 일반 요청 생성·수정과 문서 작업은 감사 로그를 따로 저장하기 때문에, 로그 저장에 실패하면 앞선 변경만 남을 수 있습니다. 이 부분은 트랜잭션 범위를 넓혀 개선할 계획입니다.

### 2. AI가 만든 내용을 그대로 저장해도 될까?

Gemini가 반환한 문자열을 JSON으로 파싱한 뒤 기존 업무 요청 스키마를 기반으로 검증합니다. 요청 종류, 제목 길이, 금액 범위·정밀도 등 저장 조건을 통과한 값만 `DRAFT`로 생성합니다.

잘못된 JSON이나 스키마에 맞지 않는 응답은 저장하지 않고 오류를 반환합니다. 다만 형식 검증이 내용의 사실성까지 보장하지는 않으므로, 사용자가 내용을 확인하고 직접 제출하도록 했습니다.

### 3. 답변이 어떤 문서에서 나왔는지 확인할 수 있도록

검색 거리와 결과 개수를 제한하고, 사용한 문서 제목·조각 번호·내용 미리보기를 답변과 함께 제공합니다. 근거가 없는 경우에는 고정된 안내를 반환합니다.

사용자가 답변의 근거를 직접 확인할 수 있도록 한 것이며, 출처가 있다고 해서 답변이 항상 정확한 것은 아닙니다. 앞으로는 평가용 질문과 문서를 준비해 분할 크기와 검색 임계값에 따라 결과가 어떻게 달라지는지 비교하려고 합니다.

### 4. 자동 테스트가 수동으로 확인하던 데이터를 지우지 않도록

하나의 PostgreSQL 컨테이너에서 `taskpilot`과 `taskpilot_test`를 분리했습니다. 테스트는 DB 이름이 정확히 `taskpilot_test`인지 확인한 뒤 실행하며, 각 테스트 전후에 테스트 DB의 애플리케이션 테이블을 초기화합니다.

## 프로젝트 구조

```text
TaskPilot/
├── apps/
│   ├── api/
│   │   ├── app/
│   │   │   ├── core/                 # 설정, JWT, 공통 의존성
│   │   │   ├── db/                   # 엔진, 세션, 모델 기반 클래스
│   │   │   ├── common/               # 역할·요청 상태 등 열거형
│   │   │   ├── modules/
│   │   │   │   ├── auth/             # 인증
│   │   │   │   ├── users/            # 사용자
│   │   │   │   ├── requests/         # 업무 요청
│   │   │   │   ├── approvals/        # 승인·반려
│   │   │   │   ├── documents/        # 문서 관리
│   │   │   │   ├── vector_search/    # 분할·임베딩·벡터 검색
│   │   │   │   ├── ai/               # Provider, 프롬프트, 파서, RAG·초안
│   │   │   │   └── audit_logs/       # 감사 로그
│   │   │   ├── scripts/              # 관리자 계정 생성
│   │   │   ├── tests/                # 백엔드 자동 테스트
│   │   │   └── main.py
│   │   ├── alembic/versions/         # 0001~0007 마이그레이션
│   │   └── pyproject.toml
│   └── web/
│       ├── src/
│       │   ├── app/                 # 화면 구성, Query Provider
│       │   ├── pages/               # 요청·문서·AI 등 화면
│       │   ├── features/            # 기능별 API 호출
│       │   └── shared/              # API 클라이언트, 공통 UI·타입
│       ├── tests/                   # 역할별 렌더링 테스트
│       └── package.json
├── infra/postgres/01-init.sql       # DB·vector 확장 초기화
├── docker-compose.yml
├── .env.example
└── README.md
```

## 로컬 실행 방법

### 1. 준비 및 환경변수 설정

Docker Engine 또는 Docker Desktop과 Docker Compose가 필요합니다. 아래 명령은 Bash 기준이며, 호스트에서 개발·테스트할 경우 Python 3.12+와 Node.js 22를 사용합니다.

```bash
git clone --branch main https://github.com/Dizar7/TaskPilot.git
cd TaskPilot
cp .env.example .env
```

이미 `.env`가 있다면 덮어쓰지 말고 `.env.example`의 항목과 비교합니다. 루트 `.env`에서 다음 값을 설정합니다.

| 변수 | 설정 방법 / 용도 |
| --- | --- |
| `JWT_SECRET_KEY` | 직접 생성한 무작위 문자열. 필수, 최소 32자 |
| `GEMINI_API_KEY` | 본인의 Gemini API 키. 문서 임베딩·질문·AI 초안 사용 시 필요 |
| `GEMINI_MODEL` | 기본 텍스트 모델 `gemini-2.5-flash` |
| `GEMINI_EMBEDDING_MODEL` | 기본 임베딩 모델 `gemini-embedding-001` |
| `RAG_TOP_K` / `RAG_MAX_DISTANCE` | 검색 개수 `5` / 최대 코사인 거리 `0.35` |
| `POSTGRES_PORT` | 예시 파일 기준 호스트 포트 `5434` |
| `DATABASE_URL` / `TEST_DATABASE_URL` | 호스트 실행·테스트용 DB 접속 정보. 예시 파일 참고 |
| `REDIS_URL` | 호스트 실행용 Redis 주소. 예시 파일 참고 |
| `JWT_ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` | 기본 `HS256` / `60`분 |
| `CORS_ORIGINS` | 허용할 프론트 주소. 기본 `http://localhost:5173` |
| `VITE_API_BASE_URL` | 브라우저에서 접근할 API 주소. 기본 `http://localhost:8000/api` |

JWT 키는 로컬에서 `openssl rand -hex 32` 등으로 생성해 입력합니다. 실제 키는 README나 Git에 저장하지 않습니다. `.env.example`의 JWT·Gemini 키 값은 비어 있습니다.

Docker Compose의 API는 컨테이너 내부 DB·Redis 주소를 별도로 설정합니다. 호스트 실행용 URL과 구분해야 합니다. Gemini 키가 없어도 일반 업무 기능은 실행할 수 있지만 AI 기능은 실패하며, 자동 mock 모드로 전환되지 않습니다.

### 2. 서비스 시작 및 DB 마이그레이션

```bash
# 프로젝트 루트에서 실행
docker compose up -d --build

# PostgreSQL이 healthy가 된 뒤 실행
docker compose exec api alembic upgrade head
docker compose exec api alembic current
```

마이그레이션 파일은 `0001`부터 `0007`까지 순서와 변경 목적에 따라 이름을 붙였습니다. 사용자, 업무 요청, 승인, 감사 로그, 문서, 문서 조각, AI 질문 이력을 구성하고, 마지막 [0007_add_user_date_of_birth.py](apps/api/alembic/versions/0007_add_user_date_of_birth.py)에서 사용자 생년월일 컬럼을 추가합니다.

최초 DB 볼륨 생성 시 초기화 SQL이 `taskpilot_test`와 각 DB의 `vector` 확장을 준비합니다. 이 SQL은 기존 볼륨을 재시작할 때 다시 실행되지 않습니다. 테스트 DB에는 아래 테스트 절차의 마이그레이션도 별도로 적용해야 합니다.

| 서비스 | 접속 위치 |
| --- | --- |
| Web | http://localhost:5173 |
| API 문서 | http://localhost:8000/api/docs |
| API 상태 | http://localhost:8000/api/health |
| PostgreSQL | `localhost:5434` — 예시 환경변수 기준 |
| Redis | `localhost:6379` |

```bash
docker compose ps
curl --fail http://localhost:8000/api/health

# 사용 후 중지. DB 볼륨은 유지됩니다.
docker compose stop
```

Compose의 Web은 Vite 개발 서버입니다. 이 설정은 로컬 확인용이며 운영 배포 구성이 아닙니다.

### 3. 관리자 계정 생성

```bash
docker compose exec api python -m app.scripts.create_admin
```

이름·이메일·비밀번호를 대화형으로 입력합니다. 비밀번호는 화면에 표시하지 않습니다. 일반 사용자는 웹 회원가입으로 생성합니다. 관리자 로그인 후 **문서 업로드 → 문서 분할 → 검색 데이터 생성** 순서로 실행하면 문서 기반 질문을 사용할 수 있습니다.

<details>
<summary>호스트에서 API·Web을 직접 실행하는 개발 방식</summary>

전체 Compose 실행 방식과 동시에 사용하면 API·Web 포트가 충돌하므로, 컨테이너의 API·Web을 먼저 중지합니다.

```bash
# 프로젝트 루트
docker compose stop api web
docker compose up -d postgres redis
cp apps/api/.env.example apps/api/.env
cp apps/web/.env.example apps/web/.env
```

기존 환경 파일이 있으면 복사 대신 항목을 비교합니다. `apps/api/.env`에도 JWT 키와 필요한 Gemini 키를 입력합니다. JWT 키는 루트 설정과 동일하게 사용합니다.

```bash
# 백엔드 터미널
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

```bash
# 별도 터미널, 프로젝트 루트 기준
cd apps/web
npm ci
npm run dev
```

</details>

## 테스트와 검증

### 백엔드

DB·Redis 실행과 Python 개발 의존성이 필요합니다. 위 호스트 개발 절차에 따라 `apps/api/.env`와 가상환경을 준비합니다. 테스트 전용 DB의 스키마는 다음과 같이 적용합니다.

```bash
# apps/api, 가상환경 활성화 상태
# 아래 자리표시자를 로컬 DB 설정에 맞게 바꿉니다.
export TEST_DATABASE_URL='postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@localhost:5434/taskpilot_test'
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head

ruff check .
pytest -q
```

`DATABASE_URL` 변경은 위 마이그레이션 명령에만 적용됩니다. pytest는 `TEST_DATABASE_URL`을 읽어 테스트 DB로 연결하며, 해당 DB의 애플리케이션 데이터를 초기화합니다.

### 프론트엔드 및 공통 설정

```bash
# apps/web
npm ci
npm run lint
npm test
npm run build  # TypeScript 검사 + Vite 빌드
npm audit
```

```bash
# 프로젝트 루트
docker compose config --quiet
git diff --check
```

### 확인 결과

아래는 최근 로컬에서 실행한 검증 결과입니다.

| 항목 | 결과 / 범위 |
| --- | --- |
| 백엔드 Ruff | 통과 |
| 백엔드 자동 테스트 | **76개 통과** — 인증, 요청, 승인 경합·롤백, 문서, RAG, AI 출력 검증 등 |
| 프론트 ESLint | 통과 |
| 프론트 자동 테스트 | **17개 통과** — 역할별 화면·버튼, 요청 상태, 렌더링 조건 |
| TypeScript · Vite 빌드 | 통과 |
| Docker Compose 설정 | 통과 |
| 실행 상태 | PostgreSQL·Redis healthy, API 의존성 상태 `ok`, Web HTTP 200 |
| 실행·테스트 DB 마이그레이션 | `0007_add_user_date_of_birth.py`에 해당하는 단계까지 적용 확인 |

자동 테스트에서는 Gemini 응답을 대체하며, 실제 외부 API를 호출하지 않습니다. 프론트 테스트도 브라우저 E2E가 아닌 서버 렌더링 기반 검사입니다. 실제 Gemini 초안·RAG와 관리자·일반 사용자 기능 흐름은 별도의 수동 검증을 완료했습니다.

## 보안 설계와 현재 한계

- 비밀번호는 bcrypt로 해시하고, JWT 서명·만료를 검증합니다.
- 실제 권한은 JWT의 role 값이나 화면 버튼 표시가 아니라, 매 요청에서 조회한 DB 사용자 역할로 확인합니다.
- 공개 회원가입에서 역할 입력을 허용하지 않고 서버가 `EMPLOYEE`로 고정합니다.
- 문서의 확장자·크기·UTF-8 인코딩·빈 내용을 검증합니다. 벡터 검색 값은 SQL에 바인딩합니다.
- 실제 환경 파일은 Git에서 제외하고 `.env.example`만 공유합니다. Gemini 키는 백엔드에서 사용합니다.
- 현재 토큰은 브라우저 `localStorage`에 저장합니다. 운영 배포 전 저장 전략과 인증 보호를 보완할 계획입니다.
- 문서 조회 권한은 로그인 사용자 전체에 열려 있습니다. 부서·문서별 접근 제어는 구현하지 않았습니다.

## 향후 개선 계획

- **배포와 인증:** HTTPS와 운영용 프론트 제공 방식을 준비하고, HttpOnly 쿠키 전환에 필요한 CSRF 대응과 로그인 시도 제한을 검토하려고 합니다.
- **문서 처리:** 문서가 커져도 처리할 수 있도록 임베딩 요청을 여러 배치로 나누고, 백그라운드 처리와 재시도를 추가할 계획입니다. PDF 지원도 고려하고 있습니다.
- **검색 품질:** 평가용 질문으로 분할 크기와 검색 임계값을 비교하고, 벡터 차원 관리와 검색 인덱스가 필요한 범위를 확인하려고 합니다.
- **저장과 검증:** 승인 외 작업도 감사 로그와 함께 저장하도록 정리하고, 브라우저에서 로그인부터 승인·문서 검색까지 확인하는 E2E 테스트를 보강할 계획입니다.
