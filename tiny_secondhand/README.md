# Tiny Second-hand Shopping Platform
[WHS 4] 34반 신민규_5808

Flask와 SQLite를 활용하여 구현한 소규모 중고거래 플랫폼입니다.

사용자는 회원가입 후 상품을 등록하거나 검색할 수 있으며, 다른 사용자와 메시지를 주고받고 상품을 구매할 수 있습니다. 관리자는 사용자, 상품, 거래 및 신고 내역을 관리할 수 있습니다.

---

## 1. 주요 기능

### 사용자 관리

- 회원가입
- 로그인 및 로그아웃
- 아이디 중복 방지
- 비밀번호 해시 저장
- 사용자 목록 조회
- 사용자 프로필 조회
- 마이페이지
- 소개글 수정
- 비밀번호 변경
- 관리자에 의한 사용자 정지 및 정지 해제
- 정지된 사용자 로그인 차단

### 상품 관리

- 상품 등록
- 상품 목록 조회
- 상품 상세 조회
- 상품 수정
- 상품 삭제
- 상품 이미지 업로드
- 내가 등록한 상품 조회
- 상품명 및 설명 검색
- 카테고리 검색
- 판매 상태 필터링
- 관리자의 상품 숨김 및 숨김 해제
- 관리자의 상품 삭제

### 사용자 소통

- 상품 판매자에게 메시지 전송
- 받은 메시지 및 보낸 메시지 조회
- 사용자 간 1대1 채팅
- 전체 사용자 채팅

### 신고 및 차단

- 상품 신고
- 사용자 신고
- 신고 사유 및 상세 내용 입력
- 동일 신고 중복 방지
- 관리자 신고 내역 조회
- 관리자 신고 처리 완료
- 상품 신고 누적 시 자동 숨김
- 사용자 신고 누적 시 자동 정지

### 거래 기능

- 상품 구매
- 구매자 포인트 차감
- 판매자 포인트 증가
- 판매 완료 상태 변경
- 거래 내역 저장
- 관리자의 전체 거래 내역 조회

---

## 2. 개발 환경

- Python 3
- Flask
- Flask-SQLAlchemy
- Flask-Login
- Flask-WTF
- SQLite
- HTML
- CSS
- JavaScript

---

## 3. 프로젝트 구조

```text
tiny_secondhand/
├── instance/
│   └── tiny_market.db
├── static/
│   ├── css/
│   │   └── style.css
│   └── uploads/
├── templates/
│   ├── admin_dashboard.html
│   ├── admin_reports.html
│   ├── base.html
│   ├── create_product.html
│   ├── direct_chat.html
│   ├── edit_product.html
│   ├── global_chat.html
│   ├── index.html
│   ├── login.html
│   ├── messages.html
│   ├── mypage.html
│   ├── product_detail.html
│   ├── register.html
│   ├── report_product.html
│   ├── report_user.html
│   ├── user_profile.html
│   └── users.html
├── models.py
├── requirements.txt
├── run.py
└── README.md
```


## 4. 설치 방법

### 4.1 저장소 복제

```bash
git clone https://github.com/m1ng-gu/secure-coding.git
cd secure-coding/tiny_secondhand
```

### 4.2 패키지 설치
```bash
python3 -m pip install -r requirements.txt
```
시스템 Python의 패키지 설치가 제한된 환경에서는 다음 명령어를 사용할 수 있습니다.
```bash
python3 -m pip install -r requirements.txt --break-system-packages
```
### 4.3 서버 실행
```bash
python3 run.py
```
실행 후 브라우저에서 다음 주소로 접속합니다.

http://127.0.0.1:5000

Flask의 기본 포트인 5000번을 사용합니다.

## 5. 데이터베이스

SQLite 데이터베이스를 사용합니다.

기본 데이터베이스 경로는 다음과 같습니다.

instance/tiny_market.db

서버 최초 실행 시 필요한 테이블이 자동으로 생성됩니다.

주요 테이블은 다음과 같습니다.

- users: 사용자 정보

- products: 상품 정보

- messages: 상품 문의 메시지

- direct_messages: 사용자 간 1대1 메시지

- global_messages: 전체 채팅 메시지

- transactions: 거래 내역

- reports: 상품 및 사용자 신고 내역

## 6. 관리자 계정 설정

처음 실행한 환경에는 관리자 계정이 존재하지 않습니다.

### 6.1 일반 계정 생성

서버를 실행한 뒤 웹페이지의 `회원가입` 메뉴에서 다음 정보로 계정을 생성합니다.

```text
ex) 아이디: admin
    비밀번호: admin1234
```

회원가입 직후에는 일반 사용자 계정으로 생성됩니다.

### 6.2 SQLite 설치 확인

터미널에서 다음 명령어를 실행해 SQLite가 설치되어 있는지 확인합니다.

```bash
sqlite3 --version
```

버전 정보가 출력되면 설치되어 있는 상태입니다.

`sqlite3: command not found`가 출력되면 다음 명령어로 설치합니다.

```bash
sudo apt update
sudo apt install sqlite3
```

설치 후 다시 확인합니다.

```bash
sqlite3 --version
```

### 6.3 관리자 권한 부여

서버가 실행 중이라면 터미널에서 `Ctrl + C`를 눌러 종료합니다.

프로젝트 폴더에서 SQLite 데이터베이스를 실행합니다.

```bash
sqlite3 instance/tiny_market.db
```

SQLite 입력 화면에서 다음 SQL을 실행합니다.

```sql
UPDATE users
SET is_admin = 1
WHERE username = 'admin';
```

관리자 권한이 정상적으로 적용되었는지 확인합니다.

```sql
SELECT id, username, is_admin
FROM users
WHERE username = 'admin';
```

조회 결과에서 `is_admin` 값이 `1`이면 관리자 설정이 완료된 것입니다.

SQLite를 종료합니다.

```sql
.quit
```

서버를 다시 실행합니다.

```bash
python3 run.py
```

이후 다음 정보로 로그인하면 관리자 메뉴를 사용할 수 있습니다.

```text
아이디: admin
비밀번호: admin0000
```

실제 운영 환경에서는 예측하기 어려운 안전한 비밀번호를 사용해야 합니다.

## 7. 주요 보안 적용 사항

- 비밀번호를 평문이 아닌 해시 값으로 저장
- 로그인 사용자만 주요 기능에 접근 가능
- 관리자 권한이 필요한 페이지에 별도 권한 검사 적용
- 상품 수정 및 삭제 시 상품 소유자 확인
- 본인 상품 구매 방지
- 잔액 부족 시 구매 방지
- 판매 완료 상품 중복 구매 방지
- 숨김 상품 일반 사용자 접근 차단
- 정지된 계정 로그인 차단
- 신고 중복 제출 방지
- 업로드 파일 확장자 검사
- 서버에서 상품 가격과 거래 금액 검증
- 거래 실패 시 데이터베이스 롤백

## 8. 자동 신고 처리 기준

서로 다른 사용자에게 일정 횟수 이상 신고되면 자동으로 조치됩니다.

상품 신고 누적: 상품 자동 숨김
사용자 신고 누적: 사용자 계정 자동 정지

관리자는 신고 관리 페이지에서 신고 내역을 확인하고 상품 숨김 해제 또는 사용자 정지 해제를 수행할 수 있습니다.

## 9. 기능 테스트 항목
- 회원가입 및 아이디 중복 검사
- 로그인 및 로그아웃
- 정지 계정 로그인 차단
- 프로필 및 마이페이지 조회
- 소개글 및 비밀번호 변경
- 상품 등록·조회·수정·삭제
- 상품 이미지 업로드
- 검색 및 필터
- 상품 문의 메시지
- 사용자 간 1대1 채팅
- 전체 채팅
- 상품 및 사용자 신고
- 신고 누적 자동 차단
- 관리자 사용자 관리
- 관리자 상품 관리
- 관리자 신고 관리
- 상품 구매 및 포인트 이전
- 사용자 본인의 거래 내역 조회
- 관리자의 전체 거래 내역 조회

## 10. 실행 시 주의사항
- debug=True는 개발 환경에서만 사용해야 합니다.
- 실제 서비스에서는 안전한 SECRET_KEY를 환경변수로 설정해야 합니다.
- 테스트용 관리자 비밀번호는 실제 운영 환경에서 사용하면 안 됩니다.
- 업로드된 상품 사진은 static/uploads/ 폴더에 저장됩니다.
- SQLite는 소규모 개발 및 실습에 적합하며, 대규모 서비스에서는 별도의 데이터베이스 사용이 필요합니다.

## 11. AI 활용

프로젝트 개발 과정에서 AI를 다음 용도로 활용했습니다.

- Flask 프로젝트 구조 설계
- 데이터베이스 모델 작성 보조
-  기능 구현 코드 검토
- 오류 원인 분석
- 보안 취약점 점검
- README 및 보고서 구성 보조

AI가 제안한 내용은 그대로 사용하지 않고, 직접 실행과 테스트를 통해 정상 작동 여부를 확인한 후 프로젝트에 반영했습니다.