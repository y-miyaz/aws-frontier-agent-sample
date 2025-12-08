# 処理詳細仕様：ユーザー詳細取得

## 基本情報

| 項目 | 内容 |
|------|------|
| API | GET /user/{id} |
| 機能名 | ユーザー詳細取得 |
| 概要 | 指定されたIDのユーザー詳細情報を取得する |
| トランザクション | 読み取り専用（@Transactional(readOnly = true)） |

## 処理詳細

| 処理ステップID | 層 (Layer) | クラス名 / メソッド名 | 入力 | 出力 | 詳細な処理内容 |
|------------|------------|---------------------|------|------|--------------|
| STEP-001 | Controller | UserController.getUser(String id) | HTTP Request<br/>パスパラメータ: id | ResponseEntity<UserDetailResponse> | HTTPリクエストを受信し、パスパラメータのidを取得する。UserGetCommandを生成し、アプリケーションサービスの `getUser()` を呼び出す。例外発生時は共通エラーハンドラに委譲する。 |
| STEP-002 | Controller | UserController（変換処理） | String id | UserGetCommand | パスパラメータのid（String）をUserGetCommandに設定する。 |
| STEP-003 | Application | UserApplicationService.getUser(UserGetCommand) | UserGetCommand | UserGetResult | コマンドからuserIdを取得し、String → UserId変換を行う。リポジトリから指定IDのユーザーを取得する。ユーザーが存在しない場合はUserNotFoundExceptionをスローする。存在する場合はUserをUserDataに変換してUserGetResultを返却する。 |
| STEP-004 | Application | UserApplicationService（変換処理） | String userId | UserId | String形式のuserIdをUserId値オブジェクトに変換する。`new UserId(userId)` を実行する。 |
| STEP-005 | Infrastructure | MyBatisUserRepository.findById(UserId) | UserId | Optional<User> | UserIdから文字列を取り出し、UserMapperの `selectById()` を呼び出す。取得したUserRecordをUserエンティティにマッピングする。結果が存在しない場合はOptional.empty()を返す。 |
| STEP-006 | Infrastructure | UserMapper.selectById(String id) | String id | UserRecord | users テーブルに対して `SELECT id, name, type FROM users WHERE id = ?` を実行し、結果行をUserRecordにマッピングする。結果が存在しない場合はnullを返す。 |
| STEP-007 | Infrastructure | MyBatisUserRepository（変換処理） | UserRecord | User | UserRecordをUserエンティティに変換する。UserId、UserName、UserTypeの値オブジェクトを生成する。 |
| STEP-008 | Application | UserApplicationService（存在チェック） | Optional<User> | User | Optionalが空の場合、UserNotFoundExceptionをスローする。存在する場合はUserを取り出す。 |
| STEP-009 | Application | UserApplicationService（変換処理） | User | UserData | UserエンティティをUserDataに変換する。UserId、UserNameから文字列を取り出す。 |
| STEP-010 | Application | UserApplicationService（結果生成） | UserData | UserGetResult | UserDataをUserGetResultに設定して返却する。 |
| STEP-011 | Controller | UserController（変換処理） | UserGetResult | UserDetailResponse | UserGetResultをUserDetailResponseに変換する。UserDataをUserSummaryに変換する。 |
| STEP-012 | Controller | UserController（レスポンス生成） | UserDetailResponse | ResponseEntity<UserDetailResponse> | HTTPステータス200とUserDetailResponseを含むResponseEntityを生成して返却する。 |

## 入出力詳細

### 入力

#### パスパラメータ

| パラメータ名 | 型 | 必須 | 説明 | 例 |
|------------|-----|------|------|-----|
| id | String | ○ | ユーザーID（UUID形式） | 550e8400-e29b-41d4-a716-446655440000 |

### 出力

#### 正常系（200 OK）

```json
{
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "testuser"
  }
}
```

#### エラー系（404 Not Found）

```json
{
  "type": "about:blank",
  "title": "User Not Found",
  "status": 404,
  "detail": "User with id '550e8400-e29b-41d4-a716-446655440000' not found",
  "instance": "/user/550e8400-e29b-41d4-a716-446655440000"
}
```

## データベースアクセス

### SQL

```sql
SELECT id, name, type 
FROM users 
WHERE id = ?
```

### パラメータ

| パラメータ | 型 | 説明 |
|-----------|-----|------|
| ? | VARCHAR | ユーザーID |

### 使用テーブル

| テーブル名 | 操作 | 説明 |
|-----------|------|------|
| users | SELECT | 指定IDのユーザー情報を取得 |

### 使用カラム

| カラム名 | 型 | 説明 |
|---------|-----|------|
| id | VARCHAR | ユーザーID（UUID形式、主キー） |
| name | VARCHAR | ユーザー名 |
| type | INTEGER | ユーザー種別（0: NORMAL, 1: PREMIUM） |

### インデックス

| インデックス名 | カラム | 種類 |
|--------------|--------|------|
| PRIMARY KEY | id | 主キー |

## エラーハンドリング

### 想定されるエラー

| エラー種別 | 条件 | HTTPステータス | 例外クラス |
|-----------|------|---------------|-----------|
| ユーザー未存在 | 指定IDのユーザーが存在しない | 404 | UserNotFoundException |
| データベースアクセス異常 | DB接続エラー、SQL実行エラー | 500 | DataAccessException |

### 例外処理フロー

#### UserNotFoundException

1. `UserApplicationService.getUser()` でOptionalが空の場合にスロー
2. `GlobalExceptionHandler.handleUserNotFoundException()` でキャッチ
3. ProblemDetailを生成（status=404, title="User Not Found"）
4. ResponseEntity<ProblemDetail>を返却

#### DataAccessException

1. MyBatisがDB異常時にスロー
2. `GlobalExceptionHandler.handleDataAccessException()` でキャッチ
3. エラーログを出力（ERROR レベル）
4. ProblemDetailを生成（status=500, title="Internal Server Error"）
5. ResponseEntity<ProblemDetail>を返却（詳細情報は含めない）

## データ変換

### String → UserId

```java
UserId userId = new UserId(command.getUserId());
```

### UserRecord → User

| UserRecord | User |
|------------|------|
| id (String) | UserId (値オブジェクト) |
| name (String) | UserName (値オブジェクト) |
| type (Integer) | UserType (列挙型) |

変換ロジック：
```java
User user = new User(
    new UserId(record.getId()),
    new UserName(record.getName()),
    UserType.fromCode(record.getType())
);
```

### User → UserData

| User | UserData |
|------|----------|
| UserId | id (String) |
| UserName | name (String) |

変換ロジック：
```java
UserData userData = new UserData(
    user.getId().getValue(),
    user.getName().getValue()
);
```

### UserData → UserSummary

| UserData | UserSummary |
|----------|-------------|
| id (String) | id (String) |
| name (String) | name (String) |

変換ロジック：
```java
UserSummary summary = new UserSummary(
    userData.getId(),
    userData.getName()
);
```

## パフォーマンス考慮事項

### インデックス活用

- 主キー（id）による検索のため、インデックスが効率的に使用される
- 1件取得のため、パフォーマンス上の問題は発生しにくい

### キャッシュ検討

- 頻繁にアクセスされるユーザー情報の場合、キャッシュの導入を検討
- Spring Cacheを使用した実装が可能

## ログ出力

### 出力レベルと内容

| レベル | タイミング | 内容 |
|--------|----------|------|
| INFO | メソッド開始時 | "Fetching user: userId={}" |
| INFO | メソッド終了時 | "Fetched user: userId={}, userName={}" |
| WARN | ユーザー未存在時 | "User not found: userId={}" |
| ERROR | 例外発生時 | "Failed to fetch user: userId={}", 例外スタックトレース |

## テスト観点

### 単体テスト

#### UserControllerTest
- 正常系：指定IDのユーザーが取得できること
- 異常系：ユーザーが存在しない場合、404が返却されること

#### UserApplicationServiceTest
- 正常系：リポジトリから取得したUserをUserDataに変換できること
- 異常系：リポジトリがOptional.empty()を返した場合、UserNotFoundExceptionがスローされること
- モック：IUserRepositoryをモック化

#### MyBatisUserRepositoryTest
- 正常系：UserRecordをUserに変換できること
- 異常系：UserRecordがnullの場合、Optional.empty()が返却されること
- モック：UserMapperをモック化

### 統合テスト

- Testcontainersを使用してPostgreSQLを起動
- 実際のデータを登録し、詳細取得APIを呼び出して結果を検証
- 存在しないIDで呼び出し、404が返却されることを検証

## セキュリティ考慮事項

### 認可

- 将来的に、ユーザーは自分自身の情報のみ取得可能とする制限を追加する可能性がある
- Spring Securityの `@PreAuthorize` を使用した実装を検討

### 情報漏洩対策

- ユーザーが存在しない場合も、システム内部の情報を漏らさない
- エラーメッセージは最小限にする

## 備考

- この機能は参照系のため、トランザクション分離レベルは READ COMMITTED で十分
- `@Transactional(readOnly = true)` を付与することで、データベースへの最適化ヒントを提供
- ユーザー種別（type）は現状使用していないが、将来的な拡張のために取得する
